"""星轨嘉年华 · 心情星球。由主程序导入并调用 show_emotion()。"""

import ctypes
import io
import json
import os
import wave
from datetime import datetime
from pathlib import Path
from threading import Lock
from urllib.error import URLError
from urllib.request import Request, urlopen

import streamlit as st


_EMOTIONS = {
    "开心": "😊",
    "平静": "😌",
    "无聊": "😐",
    "烦躁": "😣",
    "难过": "😢",
    "担心": "😟",
}
_NEEDS = {
    "想休息": ("🌙", "我想休息一下"),
    "想独处": ("🏡", "我想自己待一会儿"),
    "需要帮助": ("🙋", "我需要一点帮助"),
    "想有人陪": ("🤝", "我想有人陪我一会儿"),
}
_STATE_KEY = "emotion_page_data"
_SPEECH_LOCK = Lock()  # eSpeak NG 的语音和回调在同一进程内共享。


def _generate_with_ai(emotion, need, base_url, model, api_key):
    """用所选卡片调用 OpenAI 兼容的 Chat Completions 接口。"""
    messages = [
        {
            "role": "system",
            "content": (
                "把用户所选的情绪和需求写成一句简短、自然的第一人称简体中文。"
                "只表达已经选中的信息，语气平实，避免添加原因、诊断或建议。"
                "只输出句子，最多60个字。"
            ),
        },
        {"role": "user", "content": f"情绪：{emotion or '未选择'}；需求：{need or '未选择'}"},
    ]
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps({"model": model, "messages": messages}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urlopen(request, timeout=8) as response:
        body = json.load(response)
    sentence = body["choices"][0]["message"]["content"]
    if not isinstance(sentence, str) or not 1 <= len(sentence.strip()) <= 60:
        raise ValueError("Invalid expression returned by the AI service")
    return " ".join(sentence.split())


def _synthesize_mandarin(sentence):
    """用本地 eSpeak NG 生成可供 Streamlit 播放的 WAV。"""
    from espeakng_loader import get_data_path, get_library_path

    # speak_lib.h 中定义的合成模式、位置类型、编码与初始化选项。
    audio_output_synchronous = 2
    position_character = 1
    chars_utf8 = 1
    initialize_dont_exit = 0x8000
    callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
    samples = bytearray()

    @callback_type
    def collect_samples(buffer, count, _events):
        if buffer and count > 0:
            samples.extend(ctypes.string_at(buffer, count * ctypes.sizeof(ctypes.c_short)))
        return 0

    with _SPEECH_LOCK:
        engine = ctypes.CDLL(get_library_path())
        data_directory = os.fsencode(Path(get_data_path()).parent)
        sample_rate = engine.espeak_Initialize(
            audio_output_synchronous, 0, data_directory, initialize_dont_exit
        )
        if sample_rate <= 0:
            raise RuntimeError("Unable to initialize the speech engine")
        try:
            engine.espeak_SetSynthCallback(collect_samples)
            if engine.espeak_SetVoiceByName(b"cmn") != 0:
                raise RuntimeError("Mandarin voice is unavailable")
            phrase = sentence.encode("utf-8")
            result = engine.espeak_Synth(
                phrase, ctypes.c_size_t(len(phrase) + 1), 0, position_character, 0,
                chars_utf8, None, None,
            )
            if result != 0 or not samples:
                raise RuntimeError("Speech synthesis failed")
        finally:
            engine.espeak_Terminate()

    audio = io.BytesIO()
    with wave.open(audio, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)
    return audio.getvalue()


def show_emotion():
    """渲染心情星球，支持选卡、文字表达、普通话朗读和本次记录。"""
    state = st.session_state.setdefault(
        _STATE_KEY, {"selection": (None, None), "ai_sentence": "", "audio": b"", "history": []}
    )
    st.header("🌙 心情星球")
    st.write("选一张或两张卡片，说说你现在的感受和需要。")

    emotion = st.pills(
        "我现在的心情", list(_EMOTIONS),
        format_func=lambda name: f"{_EMOTIONS[name]} {name}", key="emotion_card",
    )
    need = st.pills(
        "我现在的需要", list(_NEEDS),
        format_func=lambda name: f"{_NEEDS[name][0]} {name}", key="emotion_need_card",
    )
    selection = (emotion, need)
    if state["selection"] != selection:
        state.update(selection=selection, ai_sentence="", audio=b"")

    if emotion or need:
        parts = []
        if emotion:
            parts.append(f"我现在觉得{emotion}")
        if need:
            parts.append(_NEEDS[need][1])
        sentence = "，".join(parts) + "。"
        st.subheader("我想说")

        base_url = os.getenv("EMOTION_AI_BASE_URL", "").strip()
        model = os.getenv("EMOTION_AI_MODEL", "").strip()
        if base_url and model:
            st.caption("点击 AI 改写时，所选卡片会发送给配置的 AI 服务。")
            if st.button("AI 改写", key="emotion_ai_button"):
                try:
                    with st.spinner("正在改写…"):
                        state["ai_sentence"] = _generate_with_ai(
                            emotion, need, base_url, model, os.getenv("EMOTION_AI_API_KEY", "").strip()
                        )
                    state["audio"] = b""
                except (URLError, OSError, ValueError, KeyError, IndexError, TypeError):
                    st.info("AI 暂时无法改写，你仍可以使用当前这句话。")

        sentence = state["ai_sentence"] or sentence
        st.text(sentence)

        speech_column, save_column = st.columns(2)
        play_requested = speech_column.button("🔊 朗读这句话", key="emotion_speech_button")
        if play_requested:
            try:
                state["audio"] = _synthesize_mandarin(sentence)
            except ImportError:
                st.info("安装 espeakng-loader 后即可使用普通话朗读。")
            except (RuntimeError, OSError):
                st.info("语音暂时无法播放，你仍可以阅读这句话。")
        if save_column.button("保存这次心情", key="emotion_save_button"):
            state["history"].append({
                "时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "情绪": emotion or "—",
                "需求": need or "—",
            })
            st.success("已记下这次心情。")
        if state["audio"]:
            st.audio(state["audio"], format="audio/wav", autoplay=play_requested)

    with st.expander("情绪历史"):
        st.caption("这里只显示本次打开页面后主动保存的记录。")
        if state["history"]:
            st.dataframe(list(reversed(state["history"])), hide_index=True)
        else:
            st.write("你保存的心情会出现在这里。")
