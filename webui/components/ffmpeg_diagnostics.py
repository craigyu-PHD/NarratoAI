"""
FFmpeg 診斷和配置元件
為使用者提供 FFmpeg 相容性診斷和配置選項
"""
from __future__ import annotations

import streamlit as st
import platform
from typing import Dict, Any
from loguru import logger

try:
    from app.utils import ffmpeg_utils
    from app.config.ffmpeg_config import FFmpegConfigManager
except ImportError as e:
    logger.error(f"匯入模組失敗: {e}")
    ffmpeg_utils = None
    FFmpegConfigManager = None


def show_ffmpeg_diagnostics():
    """顯示 FFmpeg 診斷資訊"""
    st.subheader("🔧 FFmpeg 相容性診斷")
    
    if ffmpeg_utils is None or FFmpegConfigManager is None:
        st.error("❌ 無法載入 FFmpeg 工具模組")
        return
    
    # 基礎資訊
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**系統資訊**")
        st.write(f"- 作業系統: {platform.system()} {platform.release()}")
        st.write(f"- 架構: {platform.machine()}")
        st.write(f"- Python: {platform.python_version()}")
    
    with col2:
        st.write("**FFmpeg 狀態**")
        
        # 檢查 FFmpeg 安裝
        if ffmpeg_utils.check_ffmpeg_installation():
            st.success("✅ FFmpeg 已安裝")
        else:
            st.error("❌ FFmpeg 未安裝或不在 PATH 中")
            st.info("請安裝 FFmpeg 並確保其在系統 PATH 中")
            return
    
    # 硬體加速資訊
    st.write("**硬體加速檢測**")
    
    try:
        hwaccel_info = ffmpeg_utils.get_ffmpeg_hwaccel_info()
        
        if hwaccel_info.get("available", False):
            st.success(f"✅ {hwaccel_info.get('message', '硬體加速可用')}")
            
            # 顯示詳細資訊
            with st.expander("硬體加速詳情"):
                st.write(f"- 加速型別: {hwaccel_info.get('type', '未知')}")
                st.write(f"- 編碼器: {hwaccel_info.get('encoder', '未知')}")
                st.write(f"- GPU 廠商: {hwaccel_info.get('gpu_vendor', '未知')}")
                st.write(f"- 獨立顯示卡: {'是' if hwaccel_info.get('is_dedicated_gpu', False) else '否'}")
                
                if hwaccel_info.get("tested_methods"):
                    st.write(f"- 測試的方法: {', '.join(hwaccel_info['tested_methods'])}")
        else:
            st.warning(f"⚠️ {hwaccel_info.get('message', '硬體加速不可用')}")
            
    except Exception as e:
        st.error(f"❌ 硬體加速檢測失敗: {str(e)}")
    
    # 配置檔案推薦
    st.write("**推薦配置**")
    
    try:
        recommended_profile = FFmpegConfigManager.get_recommended_profile()
        profile = FFmpegConfigManager.get_profile(recommended_profile)
        
        st.info(f"🎯 推薦配置: **{profile.description}**")
        
        # 顯示配置詳情
        with st.expander("配置詳情"):
            st.write(f"- 配置名稱: {profile.name}")
            st.write(f"- 硬體加速: {'啟用' if profile.hwaccel_enabled else '禁用'}")
            st.write(f"- 編碼器: {profile.encoder}")
            st.write(f"- 質量預設: {profile.quality_preset}")
            st.write(f"- 相容性等級: {profile.compatibility_level}/5")
            
    except Exception as e:
        st.error(f"❌ 配置推薦失敗: {str(e)}")
    
    # 相容性報告
    if st.button("🔍 生成詳細相容性報告"):
        try:
            report = FFmpegConfigManager.get_compatibility_report()
            
            st.write("**詳細相容性報告**")
            st.json(report)
            
            # 顯示建議
            if report.get("suggestions"):
                st.write("**最佳化建議**")
                for suggestion in report["suggestions"]:
                    st.write(f"- {suggestion}")
                    
        except Exception as e:
            st.error(f"❌ 生成報告失敗: {str(e)}")


def show_ffmpeg_settings():
    """顯示 FFmpeg 設定選項"""
    st.subheader("⚙️ FFmpeg 設定")
    
    if FFmpegConfigManager is None:
        st.error("❌ 無法載入配置管理器")
        return
    
    # 配置檔案選擇
    profiles = FFmpegConfigManager.list_profiles()
    
    # 獲取當前推薦配置
    try:
        recommended_profile = FFmpegConfigManager.get_recommended_profile()
    except Exception:
        recommended_profile = "universal_software"
    
    # 配置檔案選擇器
    selected_profile = st.selectbox(
        "選擇 FFmpeg 配置檔案",
        options=list(profiles.keys()),
        index=list(profiles.keys()).index(recommended_profile) if recommended_profile in profiles else 0,
        format_func=lambda x: f"{profiles[x]} {'(推薦)' if x == recommended_profile else ''}",
        help="不同的配置檔案針對不同的硬體和相容性需求進行了最佳化"
    )
    
    # 顯示選中配置的詳情
    if selected_profile:
        profile = FFmpegConfigManager.get_profile(selected_profile)
        
        st.write("**配置詳情**")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"- 硬體加速: {'✅ 啟用' if profile.hwaccel_enabled else '❌ 禁用'}")
            st.write(f"- 編碼器: {profile.encoder}")
            st.write(f"- 質量預設: {profile.quality_preset}")
        
        with col2:
            st.write(f"- 畫素格式: {profile.pixel_format}")
            st.write(f"- 相容性等級: {profile.compatibility_level}/5")
            if profile.additional_args:
                st.write(f"- 額外引數: {' '.join(profile.additional_args)}")
    
    # 高階設定
    with st.expander("🔧 高階設定"):
        st.write("**強制設定選項**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🚫 強制禁用硬體加速"):
                try:
                    ffmpeg_utils.force_software_encoding()
                    st.success("✅ 已強制禁用硬體加速")
                    st.info("這將使用純軟體編碼，相容性最高但效能較低")
                except Exception as e:
                    st.error(f"❌ 操作失敗: {str(e)}")
        
        with col2:
            if st.button("🔄 重置硬體加速檢測"):
                try:
                    ffmpeg_utils.reset_hwaccel_detection()
                    st.success("✅ 已重置硬體加速檢測")
                    st.info("下次使用時將重新檢測硬體加速能力")
                except Exception as e:
                    st.error(f"❌ 操作失敗: {str(e)}")
    
    # 測試按鈕
    st.write("**測試功能**")
    
    if st.button("🧪 測試 FFmpeg 相容性"):
        with st.spinner("正在測試 FFmpeg 相容性..."):
            try:
                # 這裡可以呼叫測試指令碼
                st.info("請在終端執行 `python test_video_extraction.py <video_path>` 進行完整測試")
                
                # 簡單的相容性測試
                if ffmpeg_utils and ffmpeg_utils.check_ffmpeg_installation():
                    hwaccel_info = ffmpeg_utils.get_ffmpeg_hwaccel_info()
                    if hwaccel_info.get("available"):
                        st.success("✅ 基礎相容性測試透過")
                    else:
                        st.warning("⚠️ 硬體加速不可用，但軟體編碼應該可以工作")
                else:
                    st.error("❌ FFmpeg 不可用")
                    
            except Exception as e:
                st.error(f"❌ 測試失敗: {str(e)}")


def show_troubleshooting_guide():
    """顯示故障排除指南"""
    st.subheader("🆘 故障排除指南")
    
    # 常見問題
    st.write("**常見問題及解決方案**")
    
    with st.expander("❌ 關鍵幀提取失敗 - 濾鏡鏈錯誤"):
        st.write("""
        **問題描述**: 出現 "Impossible to convert between the formats" 錯誤
        
        **解決方案**:
        1. 在設定中選擇 "相容性配置" 或 "Windows NVIDIA 最佳化配置"
        2. 點選 "強制禁用硬體加速" 按鈕
        3. 重新嘗試關鍵幀提取
        4. 如果仍然失敗，請更新顯示卡驅動程式
        """)
    
    with st.expander("⚠️ 硬體加速不可用"):
        st.write("""
        **可能原因**:
        - 顯示卡驅動程式過舊
        - FFmpeg 版本不支援當前硬體
        - 系統缺少必要的執行庫
        
        **解決方案**:
        1. 更新顯示卡驅動程式到最新版本
        2. 對於 NVIDIA 使用者，安裝 CUDA 工具包
        3. 對於 AMD 使用者，安裝 AMD Media SDK
        4. 使用軟體編碼作為備用方案
        """)
    
    with st.expander("🐌 處理速度很慢"):
        st.write("""
        **最佳化建議**:
        1. 啟用硬體加速（如果可用）
        2. 選擇 "高效能配置"
        3. 降低影片質量設定
        4. 增加關鍵幀提取間隔
        5. 關閉其他佔用 GPU 的程式
        """)
    
    with st.expander("📁 檔案許可權問題"):
        st.write("""
        **解決方案**:
        1. 確保對輸出目錄有寫入許可權
        2. 以管理員身份執行程式（Windows）
        3. 檢查磁碟空間是否充足
        4. 避免使用包含特殊字元的檔案路徑
        """)
    
    # 聯絡支援
    st.write("**需要更多幫助？**")
    st.info("""
    如果上述解決方案都無法解決您的問題，請：
    1. 執行 `python test_video_extraction.py` 生成詳細的測試報告
    2. 記錄具體的錯誤資訊和系統環境
    3. 聯絡技術支援並提供相關資訊
    """)


def render_ffmpeg_diagnostics_page():
    """渲染 FFmpeg 診斷頁面"""
    st.title("🔧 FFmpeg 診斷與配置")
    
    # 選項卡
    tab1, tab2, tab3 = st.tabs(["🔍 診斷資訊", "⚙️ 配置設定", "🆘 故障排除"])
    
    with tab1:
        show_ffmpeg_diagnostics()
    
    with tab2:
        show_ffmpeg_settings()
    
    with tab3:
        show_troubleshooting_guide()


if __name__ == "__main__":
    render_ffmpeg_diagnostics_page()
