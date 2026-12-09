"""星轨嘉年华 · 心情星球。由主程序导入并调用 show_emotion()。"""

import ctypes
import io
import json
import os
import wave
from datetime import datetime, timedelta
from pathlib import Path
from html import escape
from uuid import uuid4
import sqlite3

import emotion_storage as storage
import auth_ui
from emotion_art import WEATHER, weather_svg, scene_svg, image_tag
from threading import Lock
from urllib.error import URLError
from urllib.request import Request, urlopen

import streamlit as st
from ai_service import (
    generate_ai_text,
    generate_emotion_chat_reply,
    generate_emotion_summary
)

_EMOTIONS = {
    "开心": "😊",
    "平静": "😌",
    "无聊": "😐",
    "烦躁": "😣",
    "难过": "😢",
    "担心": "😟",
    "说不清": "🌈",
}
_NEEDS = {
    "想休息": ("🌙", "我想休息一下"),
    "想独处": ("🏡", "我想自己待一会儿"),
    "需要帮助": ("🙋", "我需要一点帮助"),
    "想有人陪": ("🤝", "我想有人陪我一会儿"),
    "想安静一点": ("🔇", "我想让周围安静一点"),
    "想喝水": ("💧", "我想喝一点水"),
    "想再试一次": ("🌱", "我想再试一次"),
    "想换个活动": ("🎨", "我想换一个活动"),
}
_SPEECH_LOCK = Lock()  # eSpeak NG 的语音和回调在同一进程内共享。



def _generate_with_ai(emotion, needs, scenario):
    """调用 DeepSeek，帮助用户表达当前心情和需求。"""

    prompt = f"""
用户选择的心情：{emotion or '暂未选择'}

用户选择的需求：{needs or '暂未选择'}

用户选择的情境：{scenario}

请根据以上内容，帮用户生成一句自然、简短的第一人称表达。

要求：
1. 使用简体中文。
2. 语气温和、自然。
3. 只表达用户已经选择的心情和需求。
4. 不擅自推测用户为什么有这种感受。
5. 不添加诊断、评价或未经请求的建议。
6. 不超过60个汉字。
7. 只输出表达句子，不添加标题。
"""

    result = generate_ai_text(prompt)

    if not result:
        raise ValueError("AI 暂时没有返回内容")

    sentence = " ".join(result.split())

    if len(sentence) > 60:
        raise ValueError("AI 返回内容过长")

    return sentence



def _render_emotion_chat(mood, needs, scenario, expression_state):
    """在心情星球中提供温和的 AI 多轮引导对话。"""

    st.subheader("和 AI 聊聊现在的心情")
    st.caption("不用着急，想说多少都可以，也可以选择下面的小提示。")
    st.caption(
    "聊天内容会发送给 AI 服务生成回复，请不要填写姓名、地址、学校等个人信息。"
)

    if not mood:
        st.info("先选择一种现在的心情，我们再慢慢聊。")
        return

    # 不同心情或需求对应不同的对话
    signature = (mood, tuple(needs or []), scenario)

    chat = st.session_state.get("emotion_chat_state")

    if not isinstance(chat, dict) or chat.get("signature") != signature:
        chat = {
            "signature": signature,
            "messages": [],
            "options": [],
            "error": "",
            "summary": None,
            "opening_attempted": False,
        }
        st.session_state["emotion_chat_state"] = chat

    def request_reply():
        """根据已有聊天内容获取 AI 下一轮回复。"""
        try:
            result = generate_emotion_chat_reply(
                mood,
                needs or [],
                scenario,
                chat["messages"]
            )
            chat["messages"].append({
                "role": "assistant",
                "content": result["reply"]
            })
            chat["options"] = result["options"]
            chat["error"] = ""
        except Exception as e:
            chat["error"] = str(e)

    def send_message(content):
        """发送用户选择或输入的内容。"""
        content = str(content).strip()
        if not content:
            return

        chat["messages"].append({
            "role": "user",
            "content": content
        })
        chat["options"] = []
        chat["summary"] = None
        request_reply()

    # 第一次进入时，AI 主动开启对话
    if not chat["messages"] and not chat["opening_attempted"]:
        chat["opening_attempted"] = True
        request_reply()

    # 展示聊天记录
    for index, item in enumerate(chat["messages"]):
        with st.chat_message(item["role"]):
            st.write(item["content"])

    if chat["error"]:
        st.error(f"AI 对话错误：{chat['error']}")

    if st.button("重新尝试", key="emotion_chat_retry"):
        chat["opening_attempted"] = True
        request_reply()
        st.rerun()

    # 显示 AI 提供的可选回答
    if chat["options"] and not chat["error"]:
        st.caption("也可以选择下面的回答，不一定要自己输入：")

        for index, option in enumerate(chat["options"]):
            if st.button(
                option,
                key=f"emotion_chat_option_{index}_{len(chat['messages'])}",
                use_container_width=True
            ):
                send_message(option)
                st.rerun()

    # 自由输入，不限制用户只能选择选项
    user_input = st.chat_input(
        "也可以自己说说你的感受……",
        key="emotion_chat_input",
        max_chars=500
    )

    if user_input:
        send_message(user_input)
        st.rerun()

    # 结束对话
    if any(
    item.get("role") == "user"
    for item in chat["messages"]
):

        if st.button(
            "先聊到这里，帮我整理一下",
            key="emotion_chat_finish",
            use_container_width=True
        ):
            try:
                with st.spinner("正在帮你整理刚才说的话……"):
                    result = generate_emotion_summary(
                        mood,
                        needs or [],
                        chat["messages"]
                    )

                chat["summary"] = result

                # 写入原来的表达状态，继续使用已有表达卡、语音和保存功能
                expression_state["ai_sentence"] = result["expression"]
                expression_state["ai_encouragement"] = result["encouragement"]
                expression_state["audio"] = b""
                expression_state["saved"] = False
                expression_state["record_id"] = str(uuid4())

                st.rerun()

            except Exception as e:
                st.error(f"整理暂时没有成功：{e}")

    # 显示最终整理结果
    if chat.get("summary"):
        st.divider()
        st.markdown("#### 刚才我们聊到的心情")

        st.info(chat["summary"]["expression"])

        st.success(chat["summary"]["encouragement"])

        st.caption("如果觉得这段话不太符合你的想法，可以继续聊聊，或者重新整理。")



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


SCENARIOS = {
    '直接说说现在': ('从现在的感受开始就好。', '不用选情境，也可以只说需要。'),
    '玩游戏时': ('正在玩一个喜欢的游戏。', '完成了、卡住了，或想再试一次，你现在是什么感受？'),
    '周围有声音': ('周围传来了说话声或音乐声。', '你喜欢这个声音，还是希望安静一点？'),
    '和别人相处': ('有人想和你一起玩。', '你想一起玩、自己待一会儿，还是需要帮助？'),
    '计划有变化': ('原本安排的活动发生了变化。', '你现在有什么感受？希望别人怎样帮助你？'),
}


def build_expression(emotion, needs, note=''):
    parts = []
    if emotion:
        parts.append('我现在还说不清自己的感受' if emotion == '说不清' else f'我现在觉得{emotion}')
    parts.extend(_NEEDS[n][1] for n in needs if n in _NEEDS)
    sentence = '，'.join(parts) + ('。' if parts else '')
    return sentence + note.strip()


def _pick_weather(name):
    st.session_state['emotion_weather_choice'] = name



def _new_expression():
    for key in [
        'emotion_weather_choice',
        'emotion_needs',
        'emotion_note',
        'emotion_intensity',
        'emotion_chat_state'
    ]:
        st.session_state.pop(key, None)

    st.session_state['emotion_scenario'] = '直接说说现在'
    st.session_state.pop('emotion_expression_state', None)



def _history(notebook):
    st.subheader('留给自己的心情足迹')
    st.caption(f'当前记录本：{notebook}。保存在这台电脑，刷新后仍可查看。本机使用者可以打开同名记录本；不同名字分开记录，不是账户登录。')
    today = datetime.now(storage.LOCAL_TZ).date()
    dates, moods = st.columns([2, 1])
    chosen = dates.date_input('查看日期范围', value=(today - timedelta(days=6), today), key='emotion_history_dates')
    chosen_mood = moods.selectbox('筛选心情', ['全部心情'] + list(_EMOTIONS), key='emotion_history_mood')
    if len(chosen) != 2:
        st.info('再选一个结束日期，就能查看这一段时间。')
        return
    try:
        records = storage.list_records(notebook, chosen[0], chosen[1], None if chosen_mood == '全部心情' else chosen_mood,
                user_id=auth_ui.current_user_id())
    except (OSError, sqlite3.Error):
        st.error('暂时读不到记录本。表达功能仍然可以使用，请稍后再试。')
        return
    if not records:
        st.info('这段时间还没有符合条件的记录。可以调整日期，或回到“表达此刻”记下一个感受。')
        return
    st.caption(f'当前筛选显示 {len(records)} 条，最多显示最近200条。每一种天气都值得被听见。')
    st.download_button('下载当前筛选记录 CSV', storage.export_csv(records), '心情足迹.csv', 'text/csv', key='emotion_export')
    for row in records[:8]:
        with st.container(border=True):
            icon = WEATHER.get(row['emotion'], ('', '💬'))[1]
            st.markdown(f"**{icon} {row['emotion'] or '表达需要'}**　{row['created_at'][:16].replace('T', ' ')}")
            st.write(row['sentence'])
            st.caption(f"情境：{row['scenario']}　感受强度：{row['intensity'] or '未选择'}　天气：{row['weather'] or '未选择'}")
    if len(records) > 8:
        with st.expander('查看更早的筛选记录'):
            st.dataframe([{'时间': r['created_at'], '心情': r['emotion'], '情境': r['scenario'], '需要': r['needs'], '表达': r['sentence']} for r in records[8:]], hide_index=True, width='stretch')
    with st.expander('管理记录'):
        labels = {r['id']: f"{r['created_at'][:19].replace('T', ' ')}　{r['emotion'] or '表达需要'}　{r['sentence'][:24]}" for r in records}
        selected = st.selectbox('选择一条记录', list(labels), format_func=labels.get, key='emotion_delete_id')
        confirmed = st.checkbox('确认删除所选这一条记录', key=f'emotion_delete_confirm_{selected}')
        if st.button('删除这条记录', disabled=not confirmed, key='emotion_delete_button'):
            try:
                storage.delete_record(selected, notebook)
                current = st.session_state.get('emotion_expression_state', {})
                if current.get('record_id') == selected:
                    current.update(saved=False, record_id=str(uuid4()))
                st.session_state['emotion_history_notice'] = '已删除所选记录。'
                st.rerun()
            except (OSError, sqlite3.Error):
                st.error('删除没有成功，记录仍保留。请稍后重试。')


def _go_to_game():
    """心情记录后跳到兴趣探索：page 是侧边栏 radio 的 widget key，
    只能在 on_click 回调里赋值（回调先于控件创建执行）。"""
    st.session_state["emotion_cross_module_guidance"] = False
    st.session_state["page"] = "兴趣探索"


def show_emotion():
    """情境选择、心情天气、需求表达和本机持久记录。"""
    st.html('<style>' + (Path(__file__).with_name('emotion_style.css')).read_text(encoding='utf-8') + '</style>')
    with st.container(key='emotion_shell'):
        mood = st.session_state.get('emotion_weather_choice')
        weather, _, background = WEATHER.get(mood, ('等你来发现', '', '#edf2e9'))
        st.html(f'<section class="emotion-hero" style="background:{background}"><div><div class="emotion-eyebrow">MY LITTLE WEATHER</div><h2>心情也有自己的天气</h2><p>晴天、雨天，都可以。<br>这里没有正确答案，我们慢慢说。</p><span class="weather-label">{escape(weather)}{(" · " + escape(mood)) if mood else ""}</span></div><div class="weather-art">{image_tag(weather_svg(mood), weather)}</div></section>')
        st.caption('天气是一种表达方式。每个人的感受都不同，你可以选“说不清”。')
        notebook = st.text_input('我的记录本', value='我的记录本', max_chars=40, key='emotion_notebook', help='同一个名字的记录保存在一起。切换名字可查看另一个记录本。').strip()
        tabs = st.tabs(['表达此刻', '心情足迹'])
        with tabs[0]:
            with st.expander('01　选一个情境聊一聊（也可以跳过）', expanded=True):
                scenario = st.radio('刚才在做什么？', list(SCENARIOS), key='emotion_scenario', horizontal=True)
                art, prompt = st.columns([1, 2])
                with art:
                    st.html(f'<div class="scene-art">{image_tag(scene_svg(scenario), scenario)}</div>')
                with prompt:
                    st.markdown('**' + SCENARIOS[scenario][0] + '**')
                    st.write(SCENARIOS[scenario][1])
                    st.caption('情境不会替你选择情绪。按自己的感受选就好。')
            st.subheader('02　我的心情像什么天气？')
            with st.container(key='emotion_cards'):
                for names in [list(WEATHER)[:4], list(WEATHER)[4:]]:
                    columns = st.columns(4)
                    for col, name in zip(columns, names):
                        with col:
                            st.html(f'<div class="weather-choice-art">{image_tag(weather_svg(name), WEATHER[name][0])}</div>')
                            st.button(f'{WEATHER[name][0]} · {name}', key=f'emotion_choose_{name}', width='stretch',
                                      type='primary' if mood == name else 'secondary', on_click=_pick_weather, args=(name,))
            intensity = st.selectbox('这个感受有多强？（可不选）', ['轻轻的', '有一点', '很强烈'], index=None,
                                     placeholder='也可以先不选', key='emotion_intensity')
            st.subheader('03　现在，我需要……')
            needs = st.pills('可以选不止一个，也可以不选', list(_NEEDS), format_func=lambda n: f'{_NEEDS[n][0]} {n}',
                             selection_mode='multi', key='emotion_needs')
            needs = needs or []
            note = st.text_input('还有想说的话吗？（可不填）', max_chars=120, placeholder='可以用自己的话表达', key='emotion_note')
            sentence = build_expression(mood, needs, note)
            signature = (notebook, mood, tuple(needs), note, intensity, scenario)
            state = st.session_state.setdefault('emotion_expression_state', {})
            if state.get('signature') != signature:
                state.clear()
                state.update(signature=signature, record_id=str(uuid4()), audio=b'', ai_sentence='', saved=False)

            
             # 根据用户选择的心情，开启 AI 多轮引导对话。
            _render_emotion_chat(
                mood,
                needs,
                scenario,
                state
            )

            
            if sentence:
                if (mood or needs) and not note:
                    st.caption(
                        '点击 AI 心情表达，DeepSeek 会根据你选择的心情和需求，'
                        '帮你整理成一句话。'
                    )

                    if st.button(
                        '✨ AI 心情表达',
                        key='emotion_ai_button',
                        width='stretch'
                    ):
                        with st.spinner('AI 正在整理你的表达……'):
                            try:
                                state['ai_sentence'] = _generate_with_ai(
                                    mood,
                                    '、'.join(needs),
                                    scenario
                                )

                                state['audio'] = b''
                                state.update(
                                    saved=False,
                                    record_id=str(uuid4())
                                )

                            except Exception:
                                st.info(
                                    'AI 暂时无法回应，'
                                    '你仍然可以使用当前这句话。'
                                )

                sentence = state['ai_sentence'] or sentence
                st.html(f'<div class="expression-card"><span>我想说</span><p>{escape(sentence)}</p></div>')
                speak, save, reset = st.columns(3)
                play = speak.button('🔊 朗读这句话', key='emotion_speech_button', width='stretch')
                if play:
                    try:
                        state['audio'] = _synthesize_mandarin(sentence)
                    except (ImportError, RuntimeError, OSError):
                        st.info('这台设备暂时不能朗读。可以把上面这句话给身边的人看。')
                if state['audio']:
                    st.audio(state['audio'], format='audio/wav', autoplay=play)
                if save.button('已保存' if state['saved'] else '保存这次心情', key='emotion_save_button',
                               type='primary', disabled=state['saved'] or not notebook, width='stretch'):
                    try:
                        storage.save_record(dict(id=state['record_id'], notebook=notebook, created_at=storage.timestamp(),
                            emotion=mood or '', weather=WEATHER.get(mood, ('',))[0], intensity=intensity or '',
                            scenario=scenario, needs='、'.join(needs), note=note, sentence=sentence),user_id=auth_ui.current_user_id())
                        state['saved'] = True
                        # 保存成功后，开启跨模块引导
                        st.session_state["emotion_cross_module_guidance"] = True
                        st.rerun()
                    except (OSError, sqlite3.Error, ValueError):
                        st.error('这次还没有保存成功。你说的话仍在这里，可以再试一次。')
                reset.button('记录新的心情', key='emotion_new_button', on_click=_new_expression, width='stretch')
                if state['saved']:
                    st.success('已记在本机记录本里。刷新后，也能在“心情足迹”找到。')
                    # ========================================================
                    # 心情记录完成后的跨模块引导
                    # ========================================================
                    if st.session_state.get("emotion_cross_module_guidance", False):
                        with st.container(border=True):
                            st.markdown("### 要不要去其他星球看看？")
                            st.write(
                                "心情已经记录下来啦。"
                                "如果还想放松一下，可以去兴趣探索，"
                                "玩一玩喜欢的小游戏。"
                            )
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button(
                                    "留在心情星球",
                                    use_container_width=True,
                                    key="emotion_stay_here"
                                ):
                                    st.session_state["emotion_cross_module_guidance"] = False
                                    st.rerun()
                            with col2:
                                st.button(
                                    "去兴趣探索看看",
                                    type="primary",
                                    use_container_width=True,
                                    key="emotion_to_game",
                                    on_click=_go_to_game
                                )
            else:
                st.info('选一个感受、一个需要，或者写一句话，表达卡就会出现在这里。')

                
            if not notebook:
                st.caption('给记录本起个名字后，就可以保存。')
        with tabs[1]:
            notice = st.session_state.pop('emotion_history_notice', None)
            if notice:
                st.success(notice)
            if notebook:
                _history(notebook)
            else:
                st.info('先填写记录本名字，再查看历史。')
