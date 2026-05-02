"""Streamlit UI for Pixelle-Podcast."""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure project root on path when run via `streamlit run web/app.py`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from pixelle_podcast.config import SETTINGS
from pixelle_podcast.core import run_pipeline


st.set_page_config(page_title="Pixelle-Podcast", page_icon="🎙️", layout="centered")

st.title("Pixelle-Podcast")
st.caption("输入主题，AI 生成双人播客 MP3")

with st.form("podcast_form"):
    topic = st.text_input("主题", placeholder="例如：为什么猫总是凌晨三点跑酷")

    col1, col2 = st.columns(2)
    with col1:
        host_a_name = st.text_input("主播 A 名字", value="阿哲")
        voice_a = st.text_input("主播 A 声音 (edge-tts)", value=SETTINGS.host_a_voice)
    with col2:
        host_b_name = st.text_input("主播 B 名字", value="小鱼")
        voice_b = st.text_input("主播 B 声音 (edge-tts)", value=SETTINGS.host_b_voice)

    col3, col4 = st.columns(2)
    with col3:
        minutes = st.slider("目标时长（分钟）", 1.0, 15.0, 5.0, 0.5)
    with col4:
        language = st.selectbox("语言", ["zh", "en"], index=0)

    use_bgm = st.checkbox(
        f"自动混入背景音乐（从 {SETTINGS.bgm_dir} 随机挑一首）",
        value=True,
    )

    submitted = st.form_submit_button("生成", type="primary", use_container_width=True)


if submitted:
    if not topic.strip():
        st.error("主题不能为空")
        st.stop()
    if not SETTINGS.openai_api_key:
        st.error("没有检测到 LLM API key。请在 .env 设置 OPENAI_API_KEY 或 OPENROUTER_API_KEY。")
        st.stop()

    progress = st.empty()
    log_area = st.empty()
    logs: list[str] = []

    def on_progress(msg: str) -> None:
        logs.append(msg)
        progress.info(msg)
        log_area.code("\n".join(logs))

    try:
        with st.spinner("正在生成，时间取决于对话长度..."):
            result = run_pipeline(
                topic=topic,
                host_a_name=host_a_name,
                host_b_name=host_b_name,
                target_duration_minutes=minutes,
                language=language,
                voice_a=voice_a,
                voice_b=voice_b,
                use_bgm=use_bgm,
                progress_cb=on_progress,
            )
    except Exception as e:
        st.exception(e)
        st.stop()

    st.success(f"完成！标题：{result['title']}")

    mp3_path: Path = result["mp3"]
    st.audio(str(mp3_path))

    with open(mp3_path, "rb") as f:
        st.download_button(
            "下载 final.mp3",
            data=f.read(),
            file_name=f"{result['title']}.mp3",
            mime="audio/mpeg",
            use_container_width=True,
        )

    with st.expander("脚本预览 (script.txt)"):
        st.text(Path(result["script_txt"]).read_text(encoding="utf-8"))

    with st.expander("结构化脚本 (script.json)"):
        st.json(json.loads(Path(result["script_json"]).read_text(encoding="utf-8")))

    st.caption(f"输出目录: {result['out_dir']}")
