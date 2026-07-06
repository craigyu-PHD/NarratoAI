from __future__ import annotations

import traceback

import streamlit as st
import os
from app.config import config
from app.config.defaults import (
    DEFAULT_LLM_GENERATION_CONFIG,
    DEFAULT_LLM_THINKING_LEVELS,
    DEFAULT_OPENAI_COMPATIBLE_BASE_URL,
    DEFAULT_OPENAI_COMPATIBLE_PROVIDER,
    DEFAULT_TEXT_LLM_PROVIDER,
    DEFAULT_TEXT_OPENAI_MODEL_NAME,
    DEFAULT_VISION_LLM_PROVIDER,
    DEFAULT_VISION_OPENAI_MODEL_NAME,
    get_openai_compatible_ui_values,
    normalize_openai_compatible_model_name as normalize_openai_compatible_model_id,
)
from app.utils.openai_base_url_security import (
    openai_compatible_base_url_warning,
    validate_openai_compatible_base_url,
)
from app.utils import utils
from loguru import logger
from app.services.llm.unified_service import UnifiedLLMService

# 需要使用者手動填寫 Base URL 的 OpenAI 相容閘道器及其預設介面
OPENAI_COMPATIBLE_GATEWAY_BASE_URLS = {
    "siliconflow": "https://api.siliconflow.cn/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "moonshot": "https://api.moonshot.cn/v1",
    "gemini(openai)": "",
}


def normalize_ui_language_code(language):
    code = str(language or "").strip().lower().replace("_", "-")
    if code.startswith("zh"):
        return "zh"
    if code.startswith("en"):
        return "en"
    return "zh"


def build_base_url_help(provider: str, model_type: str, tr=lambda key: key) -> tuple[str, bool, str]:
    """
    根據 provider 返回 Base URL 的幫助文案

    Returns:
        help_text: 顯示在輸入框的幫助內容
        requires_base: 是否強制提示必須填寫 Base URL
        placeholder: 推薦的預設值（可為空字串）
    """
    default_help = tr("Custom API endpoint help")
    provider_key = (provider or "").lower()
    example_url = OPENAI_COMPATIBLE_GATEWAY_BASE_URLS.get(provider_key)

    if example_url is not None:
        extra = f"\n{tr('Recommended API endpoint')}: {example_url}" if example_url else ""
        help_text = (
            f"{tr('OpenAI compatible gateway help').format(model_type=model_type)}"
            f"{extra}"
        )
        return help_text, True, example_url

    return default_help, False, ""


def validate_api_key(api_key: str, provider: str) -> tuple[bool, str]:
    """驗證API金鑰格式"""
    if not api_key or not api_key.strip():
        return False, f"{provider} API金鑰不能為空"

    # 基本長度檢查
    if len(api_key.strip()) < 10:
        return False, f"{provider} API金鑰長度過短，請檢查是否正確"

    return True, ""


def validate_base_url(base_url: str, provider: str) -> tuple[bool, str]:
    """驗證Base URL格式"""
    if not base_url or not base_url.strip():
        return True, ""  # base_url可以為空

    base_url = base_url.strip()
    if not (base_url.startswith('http://') or base_url.startswith('https://')):
        return False, f"{provider} Base URL必須以http://或https://開頭"

    try:
        validate_openai_compatible_base_url(base_url)
    except ValueError as exc:
        return False, f"{provider} Base URL格式無效: {exc}"

    return True, ""


def show_base_url_security_warning(base_url: str) -> None:
    warning = openai_compatible_base_url_warning(base_url)
    if warning:
        st.warning(warning)


def validate_model_name(model_name: str, provider: str) -> tuple[bool, str]:
    """驗證模型名稱"""
    if not model_name or not model_name.strip():
        return False, f"{provider} 模型名稱不能為空"

    return True, ""


def validate_openai_compatible_model_name(model_name: str, model_type: str) -> tuple[bool, str]:
    """驗證 OpenAI 相容 模型名稱格式
    
    Args:
        model_name: 模型名稱，應為 provider/model 格式
        model_type: 模型型別（如"視覺分析"、"文案生成"）
        
    Returns:
        (是否有效, 錯誤訊息)
    """
    if not model_name or not model_name.strip():
        return False, f"{model_type} 模型名稱不能為空"
    
    model_name = model_name.strip()
    
    # OpenAI 相容 推薦格式：provider/model（如 gemini/gemini-2.0-flash-lite）
    # 但也支援直接的模型名稱（如 gpt-4o，OpenAI 相容 會自動推斷 provider）
    
    # 檢查是否包含 provider 字首（推薦格式）
    if "/" in model_name:
        parts = model_name.split("/")
        if len(parts) < 2 or not parts[0] or not parts[1]:
            return False, f"{model_type} 模型名稱格式錯誤。推薦格式: provider/model （如 gemini/gemini-2.0-flash-lite）"
        
        # 驗證 provider 名稱（只允許字母、數字、下劃線、連字元）
        provider = parts[0]
        if not provider.replace("-", "").replace("_", "").isalnum():
            return False, f"{model_type} Provider 名稱只能包含字母、數字、下劃線和連字元"
    else:
        # 直接模型名稱也是有效的（OpenAI 相容 會自動推斷）
        # 但給出警告建議使用完整格式
        logger.debug(f"{model_type} 模型名稱未包含 provider 字首，OpenAI 相容 將自動推斷")
    
    # 基本長度檢查
    if len(model_name) < 3:
        return False, f"{model_type} 模型名稱過短"
    
    if len(model_name) > 200:
        return False, f"{model_type} 模型名稱過長"
    
    return True, ""


def normalize_openai_compatible_model_name(model_name: str) -> str:
    """僅剝離誤儲存的 openai/ 字首，保留完整模型名稱。"""
    return normalize_openai_compatible_model_id(
        model_name,
        provider=DEFAULT_OPENAI_COMPATIBLE_PROVIDER,
    )


def show_config_validation_errors(errors: list):
    """顯示配置驗證錯誤"""
    if errors:
        for error in errors:
            st.error(error)


def update_app_config_if_changed(key: str, value) -> bool:
    """Update app config only when the value really changed."""
    if config.app.get(key) == value:
        return False

    config.app[key] = value
    return True


def render_openai_compatible_protocol_field(tr, label_key: str, key: str) -> None:
    """Render the fixed OpenAI-compatible protocol as a non-selectable field."""
    st.text_input(
        tr(label_key),
        value=tr("OpenAI compatible protocol"),
        help=tr("OpenAI compatible protocol help"),
        disabled=True,
        key=key,
    )


def get_generation_config_value(model_prefix: str, param_name: str):
    """Read a per-model generation parameter with a shared default."""
    config_key = f"{model_prefix}_openai_{param_name}"
    if config_key in config.app:
        return config.app.get(config_key)

    if model_prefix == "text" and param_name == "temperature":
        return st.session_state.get("temperature", DEFAULT_LLM_GENERATION_CONFIG[param_name])

    return DEFAULT_LLM_GENERATION_CONFIG[param_name]


def render_llm_generation_settings(tr, model_prefix: str) -> dict:
    """Render generation parameters directly below a model's Base URL."""
    st.markdown(f"**{tr('Generation Settings')}**")

    row1 = st.columns(2)
    with row1[0]:
        temperature = st.slider(
            tr("Sampling Temperature"),
            min_value=0.0,
            max_value=2.0,
            value=float(get_generation_config_value(model_prefix, "temperature")),
            step=0.05,
            help=tr("Sampling Temperature Help"),
            key=f"{model_prefix}_openai_temperature_input",
        )
    with row1[1]:
        top_p = st.slider(
            tr("Top P"),
            min_value=0.0,
            max_value=1.0,
            value=float(get_generation_config_value(model_prefix, "top_p")),
            step=0.05,
            help=tr("Top P Help"),
            key=f"{model_prefix}_openai_top_p_input",
        )

    row2 = st.columns(2)
    with row2[0]:
        max_tokens = st.number_input(
            tr("Max Output Tokens"),
            min_value=0,
            max_value=200000,
            value=int(get_generation_config_value(model_prefix, "max_tokens")),
            step=256,
            help=tr("Max Output Tokens Help"),
            key=f"{model_prefix}_openai_max_tokens_input",
        )
    with row2[1]:
        current_thinking_level = str(get_generation_config_value(model_prefix, "thinking_level") or "auto")
        if current_thinking_level not in DEFAULT_LLM_THINKING_LEVELS:
            current_thinking_level = "auto"

        thinking_level = st.selectbox(
            tr("Thinking Level"),
            options=DEFAULT_LLM_THINKING_LEVELS,
            index=DEFAULT_LLM_THINKING_LEVELS.index(current_thinking_level),
            format_func=lambda level: tr(f"Thinking Level {level.title()}"),
            help=tr("Thinking Level Help"),
            key=f"{model_prefix}_openai_thinking_level_input",
        )

    params = {
        "temperature": round(float(temperature), 2),
        "top_p": round(float(top_p), 2),
        "max_tokens": int(max_tokens),
        "thinking_level": thinking_level,
    }

    if model_prefix == "text":
        st.session_state["temperature"] = params["temperature"]

    return params


def save_llm_generation_settings(model_prefix: str, params: dict) -> bool:
    """Persist per-model generation parameters in app config."""
    changed = False
    for param_name, value in params.items():
        config_key = f"{model_prefix}_openai_{param_name}"
        changed |= update_app_config_if_changed(config_key, value)
        st.session_state[config_key] = value

    return changed


def render_basic_settings(tr):
    """渲染基礎設定面板"""
    with st.expander(tr("Basic Settings"), expanded=False):
        config_panels = st.columns(3)
        left_config_panel = config_panels[0]
        middle_config_panel = config_panels[1]
        right_config_panel = config_panels[2]

        with left_config_panel:
            render_language_settings(tr)
            render_proxy_settings(tr)
            render_tavily_search_settings(tr)

        with middle_config_panel:
            render_vision_llm_settings(tr)  # 視覺分析模型設定

        with right_config_panel:
            render_text_llm_settings(tr)  # 文案生成模型設定


def render_generation_settings(tr):
    """渲染通用生成引數。"""
    st.divider()
    st.subheader(tr("Generation Settings"))
    if 'temperature' not in st.session_state:
        st.session_state['temperature'] = DEFAULT_LLM_GENERATION_CONFIG["temperature"]
    st.slider(tr("Sampling Temperature"), 0.0, 2.0, key="temperature")


def render_language_settings(tr):
    st.subheader(tr("Language"))

    """渲染語言設定"""
    system_locale = normalize_ui_language_code(utils.get_system_locale())
    i18n_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "i18n")
    locales = utils.load_locales(i18n_dir)
    current_language = normalize_ui_language_code(st.session_state.get('ui_language', system_locale))

    display_languages = []
    selected_index = 0
    for i, code in enumerate(locales.keys()):
        display_languages.append(f"{code} - {locales[code].get('Language')}")
        if normalize_ui_language_code(code) == current_language:
            selected_index = i

    selected_language = st.selectbox(
        tr("Language"),
        options=display_languages,
        index=selected_index
    )

    if selected_language:
        code = selected_language.split(" - ")[0].strip()
        normalized_code = normalize_ui_language_code(code)
        st.session_state['ui_language'] = normalized_code
        config.ui['language'] = normalized_code


def render_proxy_settings(tr):
    """渲染代理設定"""
    # 獲取當前代理狀態
    proxy_enabled = config.proxy.get("enabled", False)
    proxy_url_http = config.proxy.get("http")
    proxy_url_https = config.proxy.get("https")

    # 新增代理開關
    proxy_enabled = st.checkbox(tr("Enable Proxy"), value=proxy_enabled)
    
    # 儲存代理開關狀態
    config.proxy["enabled"] = proxy_enabled

    # 只有在代理啟用時才顯示代理設定輸入框
    if proxy_enabled:
        HTTP_PROXY = st.text_input(tr("HTTP_PROXY"), value=proxy_url_http)
        HTTPS_PROXY = st.text_input(tr("HTTPs_PROXY"), value=proxy_url_https)

        if HTTP_PROXY and HTTPS_PROXY:
            config.proxy["http"] = HTTP_PROXY
            config.proxy["https"] = HTTPS_PROXY
            os.environ["HTTP_PROXY"] = HTTP_PROXY
            os.environ["HTTPS_PROXY"] = HTTPS_PROXY
            # logger.debug(f"代理已啟用: {HTTP_PROXY}")
    else:
        # 當代理被禁用時，清除環境變數和配置
        os.environ.pop("HTTP_PROXY", None)
        os.environ.pop("HTTPS_PROXY", None)
        config.proxy["http"] = ""
        config.proxy["https"] = ""

    # 剪映草稿地址設定
    st.subheader(tr("Jianying Draft Settings"))
    jianying_draft_path = st.text_input(
        tr("Jianying Draft Folder Path"),
        value=config.ui.get("jianying_draft_path", ""),
        help=tr("Jianying Draft Folder Path Help")
    )
    config.ui["jianying_draft_path"] = jianying_draft_path


def render_tavily_search_settings(tr):
    """Render Tavily API key settings used by short drama web search."""
    st.subheader(tr("Tavily Search Settings"))
    st.markdown(
        f"{tr('API Key URL')}: "
        "[https://app.tavily.com](https://app.tavily.com)"
    )

    tavily_api_key = st.text_input(
        tr("Tavily API Key"),
        value=config.app.get("tavily_api_key", ""),
        type="password",
        help=tr("Tavily API Key Help"),
        key="tavily_api_key_input",
    )

    if update_app_config_if_changed("tavily_api_key", str(tavily_api_key or "").strip()):
        try:
            config.save_config()
            st.session_state["tavily_api_key"] = str(tavily_api_key or "").strip()
            st.success(tr("Tavily config saved"))
        except Exception as e:
            st.error(f"{tr('Failed to save config')}: {str(e)}")
            logger.error(f"儲存 Tavily 配置失敗: {str(e)}")


def test_vision_model_connection(api_key, base_url, model_name, provider, tr):
    """測試視覺模型連線

    Args:
        api_key: API金鑰
        base_url: 基礎URL
        model_name: 模型名稱
        provider: 提供商名稱

    Returns:
        bool: 連線是否成功
        str: 測試結果訊息
    """
    import requests
    logger.debug(f"大模型連通性測試: {base_url} 模型: {model_name} apikey: {api_key}")
    if provider.lower() == 'gemini':
        # 原生Gemini API測試
        try:
            # 構建請求資料
            request_data = {
                "contents": [{
                    "parts": [{"text": "直接回復我文字'當前網路可用'"}]
                }]
            }

            # 構建請求URL
            api_base_url = base_url
            url = f"{api_base_url}/models/{model_name}:generateContent"
            # 傳送請求
            response = requests.post(
                url,
                json=request_data,
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json"
                    },
                timeout=10
            )

            if response.status_code == 200:
                return True, tr("原生Gemini模型連線成功")
            else:
                return False, f"{tr('原生Gemini模型連線失敗')}: HTTP {response.status_code}"
        except Exception as e:
            return False, f"{tr('原生Gemini模型連線失敗')}: {str(e)}"
    elif provider.lower() == 'gemini(openai)':
        # OpenAI相容的Gemini代理測試
        try:
            base_url = validate_openai_compatible_base_url(base_url)
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }

            test_url = f"{base_url.rstrip('/')}/chat/completions"
            test_data = {
                "model": model_name,
                "messages": [
                    {"role": "user", "content": "直接回復我文字'當前網路可用'"}
                ],
                "stream": False
            }

            response = requests.post(test_url, headers=headers, json=test_data, timeout=10)
            if response.status_code == 200:
                return True, tr("OpenAI相容Gemini代理連線成功")
            else:
                return False, f"{tr('OpenAI相容Gemini代理連線失敗')}: HTTP {response.status_code}"
        except Exception as e:
            return False, f"{tr('OpenAI相容Gemini代理連線失敗')}: {str(e)}"
    else:
        from openai import OpenAI
        try:
            base_url = validate_openai_compatible_base_url(base_url)
            client = OpenAI(
                api_key=api_key,
                base_url=base_url,
            )

            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": [{"type": "text", "text": "You are a helpful assistant."}],
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": "https://help-static-aliyun-doc.aliyuncs.com/file-manage-files/zh-CN/20241022/emyrja/dog_and_girl.jpeg"
                                },
                            },
                            {"type": "text", "text": "回覆我網路可用即可"},
                        ],
                    },
                ],
            )
            if response and response.choices:
                return True, tr("QwenVL model is available")
            else:
                return False, tr("QwenVL model returned invalid response")

        except Exception as e:
            # logger.debug(api_key)
            # logger.debug(base_url)
            # logger.debug(model_name)
            return False, f"{tr('QwenVL model is not available')}: {str(e)}"




def test_openai_compatible_vision_model(api_key: str, base_url: str, model_name: str, tr) -> tuple[bool, str]:
    """測試 OpenAI 相容視覺模型連線。"""
    try:
        import base64
        import io
        from openai import OpenAI
        from PIL import Image

        logger.debug(
            f"OpenAI 相容視覺模型連通性測試: model={model_name}, base_url={base_url}"
        )

        base_url = validate_openai_compatible_base_url(base_url)
        client = OpenAI(
            api_key=api_key,
            base_url=base_url or None,
            timeout=10.0,
            max_retries=1,
        )

        # 建立測試圖片（64x64 白色畫素）
        test_image = Image.new("RGB", (64, 64), color="white")
        img_buffer = io.BytesIO()
        test_image.save(img_buffer, format="JPEG")
        base64_image = base64.b64encode(img_buffer.getvalue()).decode("utf-8")

        response = client.chat.completions.create(
            model=normalize_openai_compatible_model_name(model_name),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "請直接回復'連線成功'"},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                        },
                    ],
                }
            ],
            temperature=0.1,
            max_tokens=50,
        )

        if response and response.choices and len(response.choices) > 0:
            return True, f"OpenAI 相容視覺模型連線成功 ({model_name})"
        return False, "OpenAI 相容視覺模型返回空響應"
    except Exception as e:
        error_msg = str(e)
        logger.error(f"OpenAI 相容視覺模型測試失敗: {error_msg}")
        if "authentication" in error_msg.lower() or "api_key" in error_msg.lower():
            return False, "認證失敗，請檢查 API 金鑰是否正確"
        if "not found" in error_msg.lower() or "404" in error_msg:
            return False, "模型不存在，請檢查模型名稱是否正確"
        if "rate limit" in error_msg.lower():
            return False, "超出速率限制，請稍後重試"
        return False, f"連線失敗: {error_msg}"


def test_openai_compatible_text_model(api_key: str, base_url: str, model_name: str, tr) -> tuple[bool, str]:
    """測試 OpenAI 相容文字模型連線。"""
    try:
        from openai import OpenAI

        logger.debug(
            f"OpenAI 相容文字模型連通性測試: model={model_name}, base_url={base_url}"
        )

        base_url = validate_openai_compatible_base_url(base_url)
        client = OpenAI(
            api_key=api_key,
            base_url=base_url or None,
            timeout=10.0,
            max_retries=1,
        )

        response = client.chat.completions.create(
            model=normalize_openai_compatible_model_name(model_name),
            messages=[{"role": "user", "content": "請直接回復'連線成功'"}],
            temperature=0.1,
            max_tokens=20,
        )

        if response and response.choices and len(response.choices) > 0:
            return True, f"OpenAI 相容文字模型連線成功 ({model_name})"
        return False, "OpenAI 相容文字模型返回空響應"
    except Exception as e:
        error_msg = str(e)
        logger.error(f"OpenAI 相容文字模型測試失敗: {error_msg}")
        if "authentication" in error_msg.lower() or "api_key" in error_msg.lower():
            return False, "認證失敗，請檢查 API 金鑰是否正確"
        if "not found" in error_msg.lower() or "404" in error_msg:
            return False, "模型不存在，請檢查模型名稱是否正確"
        if "rate limit" in error_msg.lower():
            return False, "超出速率限制，請稍後重試"
        return False, f"連線失敗: {error_msg}"

def render_vision_llm_settings(tr):
    """渲染視覺分析模型設定（OpenAI 相容 統一配置）"""
    st.subheader(tr("Vision Model Settings"))

    # 固定使用 OpenAI 相容 提供商
    config.app["vision_llm_provider"] = DEFAULT_VISION_LLM_PROVIDER

    # 獲取已儲存的配置
    full_vision_model_name = config.app.get("vision_openai_model_name") or DEFAULT_VISION_OPENAI_MODEL_NAME
    vision_api_key = config.app.get("vision_openai_api_key", "")
    vision_base_url = config.app.get("vision_openai_base_url", DEFAULT_OPENAI_COMPATIBLE_BASE_URL)
    
    # 固定 provider 為 openai，模型輸入框保留完整模型名稱
    _current_provider, current_model = get_openai_compatible_ui_values(
        full_vision_model_name,
        DEFAULT_VISION_OPENAI_MODEL_NAME,
        provider=DEFAULT_VISION_LLM_PROVIDER,
    )
    selected_provider = DEFAULT_VISION_LLM_PROVIDER

    # 渲染配置輸入框
    col1, col2 = st.columns([1, 2])
    with col1:
        render_openai_compatible_protocol_field(
            tr,
            "Vision Model Provider",
            key="vision_openai_protocol_display",
        )
    
    with col2:
        model_name_input = st.text_input(
            tr("Vision Model Name"),
            value=current_model,
            help=(
                tr("Model Name Input Help")
                + "\n\n"
                + "• Qwen/Qwen3.5-122B-A10B\n"
                + "• gemini/gemini-2.0-flash-lite\n"
                + "• gpt-4o\n"
                + "• Qwen/Qwen2.5-VL-32B-Instruct (SiliconFlow)\n\n"
                + tr("OpenAI compatible providers help")
            ),
            key="vision_model_input"
        )

    # 組合完整的模型名稱
    st_vision_model_name = normalize_openai_compatible_model_name(model_name_input)

    st_vision_api_key = st.text_input(
        tr("Vision API Key"),
        value=vision_api_key,
        type="password",
        help=(
            tr("Provider API Key Help")
            + "\n\n"
            + "• Gemini: https://makersuite.google.com/app/apikey\n"
            + "• OpenAI: https://platform.openai.com/api-keys\n"
            + "• Qwen: https://bailian.console.aliyun.com/\n"
            + "• SiliconFlow: https://cloud.siliconflow.cn/account/ak"
        )
    )

    vision_base_help, vision_base_required, vision_placeholder = build_base_url_help(
        selected_provider, tr("Vision model"), tr
    )
    st_vision_base_url = st.text_input(
        tr("Vision Base URL"),
        value=vision_base_url,
        help=vision_base_help,
        placeholder=vision_placeholder or None
    )
    if vision_base_required and not st_vision_base_url:
        info_example = vision_placeholder or "https://your-openai-compatible-endpoint/v1"
        st.info(tr("Please fill OpenAI compatible gateway").format(example=info_example))
    show_base_url_security_warning(st_vision_base_url)

    vision_generation_params = render_llm_generation_settings(tr, "vision")

    # 新增測試連線按鈕
    if st.button(tr("Test Connection"), key="test_vision_connection"):
        test_errors = []
        if not st_vision_api_key:
            test_errors.append(tr("Please enter API key"))
        if not model_name_input:
            test_errors.append(tr("Please enter model name"))

        if test_errors:
            for error in test_errors:
                st.error(error)
        else:
            with st.spinner(tr("Testing connection...")):
                try:
                    success, message = test_openai_compatible_vision_model(
                        api_key=st_vision_api_key,
                        base_url=st_vision_base_url,
                        model_name=st_vision_model_name,
                        tr=tr
                    )

                    if success:
                        st.success(message)
                    else:
                        st.error(message)
                except Exception as e:
                    st.error(f"{tr('Connection test error')}: {str(e)}")
                    logger.error(f"OpenAI 相容 視覺分析模型連線測試失敗: {str(e)}")

    # 驗證和儲存配置
    validation_errors = []
    config_changed = False

    # 驗證模型名稱
    if st_vision_model_name:
        # 這裡的驗證邏輯可能需要微調，因為我們現在是自動組合的
        is_valid, error_msg = validate_openai_compatible_model_name(st_vision_model_name, "視覺分析")
        if is_valid:
            config_changed |= update_app_config_if_changed(
                "vision_openai_model_name",
                st_vision_model_name
            )
            st.session_state["vision_openai_model_name"] = st_vision_model_name
        else:
            validation_errors.append(error_msg)

    # 驗證 API 金鑰
    if st_vision_api_key:
        is_valid, error_msg = validate_api_key(st_vision_api_key, "視覺分析")
        if is_valid:
            config_changed |= update_app_config_if_changed(
                "vision_openai_api_key",
                st_vision_api_key
            )
            st.session_state["vision_openai_api_key"] = st_vision_api_key
        else:
            validation_errors.append(error_msg)

    # 驗證 Base URL（可選）
    if st_vision_base_url:
        is_valid, error_msg = validate_base_url(st_vision_base_url, "視覺分析")
        if is_valid:
            config_changed |= update_app_config_if_changed(
                "vision_openai_base_url",
                st_vision_base_url
            )
            st.session_state["vision_openai_base_url"] = st_vision_base_url
        else:
            validation_errors.append(error_msg)

    config_changed |= save_llm_generation_settings("vision", vision_generation_params)

    # 顯示驗證錯誤
    show_config_validation_errors(validation_errors)

    # 儲存配置
    if config_changed and not validation_errors:
        try:
            config.save_config()
            # 清除快取，確保下次使用新配置
            UnifiedLLMService.clear_cache()
            if st_vision_api_key or st_vision_base_url or st_vision_model_name:
                st.success(tr("Vision model config saved"))
        except Exception as e:
            st.error(f"{tr('Failed to save config')}: {str(e)}")
            logger.error(f"儲存視覺分析配置失敗: {str(e)}")


def test_text_model_connection(api_key, base_url, model_name, provider, tr):
    """測試文字模型連線
    
    Args:
        api_key: API金鑰
        base_url: 基礎URL
        model_name: 模型名稱
        provider: 提供商名稱
    
    Returns:
        bool: 連線是否成功
        str: 測試結果訊息
    """
    import requests
    logger.debug(f"大模型連通性測試: {base_url} 模型: {model_name} apikey: {api_key}")

    try:
        # 構建統一的測試請求（遵循OpenAI格式）
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # 特殊處理Gemini
        if provider.lower() == 'gemini':
            # 原生Gemini API測試
            try:
                # 構建請求資料
                request_data = {
                    "contents": [{
                        "parts": [{"text": "直接回復我文字'當前網路可用'"}]
                    }]
                }

                # 構建請求URL
                api_base_url = base_url
                url = f"{api_base_url}/models/{model_name}:generateContent"

                # 傳送請求
                response = requests.post(
                    url,
                    json=request_data,
                    headers={
                        "x-goog-api-key": api_key,
                        "Content-Type": "application/json"
                    },
                    timeout=10
                )

                if response.status_code == 200:
                    return True, tr("原生Gemini模型連線成功")
                else:
                    return False, f"{tr('原生Gemini模型連線失敗')}: HTTP {response.status_code}"
            except Exception as e:
                return False, f"{tr('原生Gemini模型連線失敗')}: {str(e)}"

        elif provider.lower() == 'gemini(openai)':
            # OpenAI相容的Gemini代理測試
            test_url = f"{base_url.rstrip('/')}/chat/completions"
            test_data = {
                "model": model_name,
                "messages": [
                    {"role": "user", "content": "直接回復我文字'當前網路可用'"}
                ],
                "stream": False
            }

            response = requests.post(test_url, headers=headers, json=test_data, timeout=10)
            if response.status_code == 200:
                return True, tr("OpenAI相容Gemini代理連線成功")
            else:
                return False, f"{tr('OpenAI相容Gemini代理連線失敗')}: HTTP {response.status_code}"
        else:
            test_url = f"{base_url.rstrip('/')}/chat/completions"

            # 構建測試訊息
            test_data = {
                "model": model_name,
                "messages": [
                    {"role": "user", "content": "直接回復我文字'當前網路可用'"}
                ],
                "stream": False
            }

            # 傳送測試請求
            response = requests.post(
                test_url,
                headers=headers,
                json=test_data,
            )
            # logger.debug(model_name)
            # logger.debug(api_key)
            # logger.debug(test_url)
            if response.status_code == 200:
                return True, tr("Text model is available")
            else:
                return False, f"{tr('Text model is not available')}: HTTP {response.status_code}"
            
    except Exception as e:
        logger.error(traceback.format_exc())
        return False, f"{tr('Connection failed')}: {str(e)}"


def render_text_llm_settings(tr):
    """渲染文案生成模型設定（OpenAI 相容 統一配置）"""
    st.subheader(tr("Text Generation Model Settings"))

    # 固定使用 OpenAI 相容 提供商
    config.app["text_llm_provider"] = DEFAULT_TEXT_LLM_PROVIDER

    # 獲取已儲存的配置
    full_text_model_name = config.app.get("text_openai_model_name") or DEFAULT_TEXT_OPENAI_MODEL_NAME
    text_api_key = config.app.get("text_openai_api_key", "")
    text_base_url = config.app.get("text_openai_base_url", DEFAULT_OPENAI_COMPATIBLE_BASE_URL)

    # 固定 provider 為 openai，模型輸入框保留完整模型名稱
    _current_provider, current_model = get_openai_compatible_ui_values(
        full_text_model_name,
        DEFAULT_TEXT_OPENAI_MODEL_NAME,
        provider=DEFAULT_TEXT_LLM_PROVIDER,
    )
    selected_provider = DEFAULT_TEXT_LLM_PROVIDER

    # 渲染配置輸入框
    col1, col2 = st.columns([1, 2])
    with col1:
        render_openai_compatible_protocol_field(
            tr,
            "Text Model Provider",
            key="text_openai_protocol_display",
        )
    
    with col2:
        model_name_input = st.text_input(
            tr("Text Model Name"),
            value=current_model,
            help=(
                tr("Model Name Input Help")
                + "\n\n"
                + "• Pro/zai-org/GLM-5\n"
                + "• deepseek/deepseek-chat\n"
                + "• gpt-4o\n"
                + "• deepseek-ai/DeepSeek-R1 (SiliconFlow)\n\n"
                + tr("OpenAI compatible providers help")
            ),
            key="text_model_input"
        )

    # 組合完整的模型名稱
    st_text_model_name = normalize_openai_compatible_model_name(model_name_input)

    st_text_api_key = st.text_input(
        tr("Text API Key"),
        value=text_api_key,
        type="password",
        help=(
            tr("Provider API Key Help")
            + "\n\n"
            + "• DeepSeek: https://platform.deepseek.com/api_keys\n"
            + "• Gemini: https://makersuite.google.com/app/apikey\n"
            + "• OpenAI: https://platform.openai.com/api-keys\n"
            + "• Qwen: https://bailian.console.aliyun.com/\n"
            + "• SiliconFlow: https://cloud.siliconflow.cn/account/ak\n"
            + "• Moonshot: https://platform.moonshot.cn/console/api-keys"
        )
    )

    text_base_help, text_base_required, text_placeholder = build_base_url_help(
        selected_provider, tr("Text model"), tr
    )
    st_text_base_url = st.text_input(
        tr("Text Base URL"),
        value=text_base_url,
        help=text_base_help,
        placeholder=text_placeholder or None
    )
    if text_base_required and not st_text_base_url:
        info_example = text_placeholder or "https://your-openai-compatible-endpoint/v1"
        st.info(tr("Please fill OpenAI compatible gateway").format(example=info_example))
    show_base_url_security_warning(st_text_base_url)

    text_generation_params = render_llm_generation_settings(tr, "text")

    # 新增測試連線按鈕
    if st.button(tr("Test Connection"), key="test_text_connection"):
        test_errors = []
        if not st_text_api_key:
            test_errors.append(tr("Please enter API key"))
        if not model_name_input:
            test_errors.append(tr("Please enter model name"))

        if test_errors:
            for error in test_errors:
                st.error(error)
        else:
            with st.spinner(tr("Testing connection...")):
                try:
                    success, message = test_openai_compatible_text_model(
                        api_key=st_text_api_key,
                        base_url=st_text_base_url,
                        model_name=st_text_model_name,
                        tr=tr
                    )

                    if success:
                        st.success(message)
                    else:
                        st.error(message)
                except Exception as e:
                    st.error(f"{tr('Connection test error')}: {str(e)}")
                    logger.error(f"OpenAI 相容 文案生成模型連線測試失敗: {str(e)}")

    # 驗證和儲存配置
    text_validation_errors = []
    text_config_changed = False

    # 驗證模型名稱
    if st_text_model_name:
        is_valid, error_msg = validate_openai_compatible_model_name(st_text_model_name, "文案生成")
        if is_valid:
            text_config_changed |= update_app_config_if_changed(
                "text_openai_model_name",
                st_text_model_name
            )
            st.session_state["text_openai_model_name"] = st_text_model_name
        else:
            text_validation_errors.append(error_msg)

    # 驗證 API 金鑰
    if st_text_api_key:
        is_valid, error_msg = validate_api_key(st_text_api_key, "文案生成")
        if is_valid:
            text_config_changed |= update_app_config_if_changed(
                "text_openai_api_key",
                st_text_api_key
            )
            st.session_state["text_openai_api_key"] = st_text_api_key
        else:
            text_validation_errors.append(error_msg)

    # 驗證 Base URL（可選）
    if st_text_base_url:
        is_valid, error_msg = validate_base_url(st_text_base_url, "文案生成")
        if is_valid:
            text_config_changed |= update_app_config_if_changed(
                "text_openai_base_url",
                st_text_base_url
            )
            st.session_state["text_openai_base_url"] = st_text_base_url
        else:
            text_validation_errors.append(error_msg)

    text_config_changed |= save_llm_generation_settings("text", text_generation_params)

    # 顯示驗證錯誤
    show_config_validation_errors(text_validation_errors)

    # 儲存配置
    if text_config_changed and not text_validation_errors:
        try:
            config.save_config()
            # 清除快取，確保下次使用新配置
            UnifiedLLMService.clear_cache()
            if st_text_api_key or st_text_base_url or st_text_model_name:
                st.success(tr("Text model config saved"))
        except Exception as e:
            st.error(f"{tr('Failed to save config')}: {str(e)}")
            logger.error(f"儲存文案生成配置失敗: {str(e)}")

    # # Cloudflare 特殊配置
    # if text_provider == 'cloudflare':
    #     st_account_id = st.text_input(
    #         tr("Account ID"),
    #         value=config.app.get(f"text_{text_provider}_account_id", "")
    #     )
    #     if st_account_id:
    #         config.app[f"text_{text_provider}_account_id"] = st_account_id
