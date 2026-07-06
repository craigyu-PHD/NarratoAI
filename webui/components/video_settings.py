from __future__ import annotations

import streamlit as st
from app.models.schema import VideoClipParams, VideoAspect, AudioVolumeDefaults
from app.config import config


SOCIAL_PLATFORM_PRESETS = [
    {
        "key": "custom",
        "label": "自訂",
        "aspect": VideoAspect.portrait.value,
        "quality": "1080p",
        "note": "手動調整影片比例與畫質",
    },
    {
        "key": "youtube_shorts",
        "label": "YouTube Shorts（9:16 / 1080p）",
        "aspect": VideoAspect.portrait.value,
        "quality": "1080p",
        "note": "官方建議直式 9:16，適合短影音。",
    },
    {
        "key": "instagram_reels",
        "label": "Instagram Reels（9:16 / 1080p）",
        "aspect": VideoAspect.portrait.value,
        "quality": "1080p",
        "note": "Reels 最適合 9:16 全螢幕直式影片。",
    },
    {
        "key": "facebook_reels",
        "label": "Facebook Reels（9:16 / 1080p）",
        "aspect": VideoAspect.portrait.value,
        "quality": "1080p",
        "note": "Facebook Reels 與 Stories 都以 9:16 為主。",
    },
    {
        "key": "threads",
        "label": "Threads（9:16 / 1080p）",
        "aspect": VideoAspect.portrait.value,
        "quality": "1080p",
        "note": "以直式影片為主；若做圖文貼文可再手動改成 4:5。",
    },
]


def render_video_panel(tr):
    """渲染影片配置面板"""
    with st.container(border=True):
        st.write(tr("Video Settings"))
        params = VideoClipParams()
        render_video_config(tr, params)


def render_video_config(tr, params):
    """渲染影片配置"""
    preset_options = [preset["key"] for preset in SOCIAL_PLATFORM_PRESETS]
    preset_labels = {preset["key"]: preset["label"] for preset in SOCIAL_PLATFORM_PRESETS}
    preset_map = {preset["key"]: preset for preset in SOCIAL_PLATFORM_PRESETS}

    saved_preset = config.ui.get("video_platform_preset", st.session_state.get("video_platform_preset", "custom"))
    if saved_preset not in preset_options:
        saved_preset = "custom"

    platform_preset = st.selectbox(
        tr("Social Platform Preset"),
        options=preset_options,
        format_func=lambda key: preset_labels.get(key, key),
        index=preset_options.index(saved_preset),
        key="video_platform_preset",
        help=tr("Social Platform Preset Help"),
    )

    preset = preset_map.get(platform_preset, preset_map["custom"])

    # 影片比例
    video_aspect_ratios = [
        (tr("Portrait"), VideoAspect.portrait.value),
        (tr("Landscape"), VideoAspect.landscape.value),
        (tr("Square"), VideoAspect.square.value),
    ]
    aspect_default = preset["aspect"] if platform_preset != "custom" else st.session_state.get(
        "video_aspect",
        VideoAspect.portrait.value,
    )
    selected_aspect_index = 0
    for idx, (_, value) in enumerate(video_aspect_ratios):
        if value == aspect_default:
            selected_aspect_index = idx
            break
    selected_index = st.selectbox(
        tr("Video Ratio"),
        options=range(len(video_aspect_ratios)),
        format_func=lambda x: video_aspect_ratios[x][0],
        index=selected_aspect_index,
        disabled=platform_preset != "custom",
    )
    params.video_aspect = VideoAspect(video_aspect_ratios[selected_index][1])
    st.session_state['video_aspect'] = params.video_aspect.value

    # 影片畫質
    video_qualities = [
        ("4K（2160p）", "2160p"),
        ("2K（1440p）", "1440p"),
        ("全高清（1080p）", "1080p"),
        ("高清（720p）", "720p"),
        ("標清（480p）", "480p"),
    ]
    quality_default = preset["quality"] if platform_preset != "custom" else st.session_state.get(
        "video_quality",
        "1080p",
    )
    quality_default_index = 2
    for idx, (_, value) in enumerate(video_qualities):
        if value == quality_default:
            quality_default_index = idx
            break
    quality_index = st.selectbox(
        tr("Video Quality"),
        options=range(len(video_qualities)),
        format_func=lambda x: video_qualities[x][0],
        index=quality_default_index,
        disabled=platform_preset != "custom",
    )
    st.session_state['video_quality'] = video_qualities[quality_index][1]
    if platform_preset != "custom":
        st.caption(preset["note"])

    # 原聲音量 - 使用統一的預設值
    params.original_volume = st.slider(
        tr("Original Volume"),
        min_value=AudioVolumeDefaults.MIN_VOLUME,
        max_value=AudioVolumeDefaults.MAX_VOLUME,
        value=AudioVolumeDefaults.ORIGINAL_VOLUME,
        step=0.01,
        help=tr("Adjust the volume of the original audio")
    )
    st.session_state['original_volume'] = params.original_volume


def get_video_params():
    """獲取影片引數"""
    return {
        'video_platform_preset': st.session_state.get('video_platform_preset', 'custom'),
        'video_aspect': st.session_state.get('video_aspect', VideoAspect.portrait.value),
        'video_quality': st.session_state.get('video_quality', '1080p'),
        'original_volume': st.session_state.get('original_volume', AudioVolumeDefaults.ORIGINAL_VOLUME)
    }
