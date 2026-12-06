"""公共页面框架。导航与跳转使用原生控件，插画为本地静态资源。"""
from base64 import b64encode
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
# 名称、图标、简介、入口按钮。顺序同时用于导航和首页。
STATIONS = {
    "兴趣探索": ("cube", "转一转魔方，玩一局配对或记忆游戏。", "去玩小游戏"),
    "心情星球": ("weather", "选一种天气，说说此刻的心情和需要。", "表达心情"),
    "生活星球": ("house", "从熟悉的生活场景出发，一步一步完成日常任务。", "看看生活任务"),
    "智能推荐": ("compass", "选出喜欢的事物，找一款适合今天的小游戏。", "选择兴趣"),
    "用户模拟测试": ("notes", "用虚拟人物体验任务，记录感受并查看测试报告。", "进入模拟测试"),
}
# 同一组线描图标用于侧栏与入口卡，离线也能显示。
SHAPES = {
    "home": '<path d="m3 11 9-8 9 8m-16-1v10h14V10m-10 10v-6h6v6"/>',
    "cube": '<path d="m12 2 9 5v10l-9 5-9-5V7zm0 10 9-5m-9 5L3 7m9 5v10M7.5 4.5l9 5"/>',
    "weather": '<circle cx="15" cy="8" r="4"/><path d="M15 1v1m6 1-1 1m2 4h1M5 20a4 4 0 0 1-1-7.9 5.8 5.8 0 0 1 11-1.2A4.6 4.6 0 1 1 17 20z"/>',
    "house": '<path d="M2 11 12 3l10 8M5 10v11h14V10m-9 11v-7h4v7"/><path d="M16 4V2h3v5"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><path d="m16 8-3 6-5 2 3-6z"/>',
    "notes": '<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1" fill="#eff3ef"/><path d="m8 11 1 1 2-3m2 2h3m-8 5 1 1 2-3m2 2h3"/>',
    "orbit": '<circle cx="12" cy="12" r="6"/><ellipse cx="12" cy="12" rx="11" ry="3.6" transform="rotate(-29 12 12)"/><circle cx="20" cy="4" r="1"/>',
}


def icon(name):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" '
            f'stroke-linecap="round" aria-hidden="true">{SHAPES[name]}</svg>')


def icon_uri(name, color):
    svg = icon(name).replace("currentColor", color)
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def icon_image(name):
    colors = {"orbit": "#fff7d7", "weather": "#855c26", "house": "#4a6977"}
    return f'<img alt="" src="{icon_uri(name, colors.get(name, "#356c56"))}">'


def apply_style():
    css = (ROOT / "ui.css").read_text(encoding="utf-8-sig")
    art = b64encode((ROOT / "assets/observatory.svg").read_bytes()).decode()
    css = css.replace("HERO_ART", f"data:image/svg+xml;base64,{art}")
    for index, name in enumerate(["home", *(s[0] for s in STATIONS.values())], 1):
        data = icon_uri(name, "#386252")
        css += (f'.st-key-orbit_nav [role="radiogroup"] label:has(input[value="{index - 1}"])'
                f'::before{{background-image:url("{data}")}}')
    st.html(f"<style>{css}</style>")


def navigation():
    with st.sidebar:
        st.html(f'<div class="orbit-brand"><i>{icon_image("orbit")}</i><div><strong>星轨嘉年华</strong><small>STARTRACK</small></div></div>')
        with st.container(key="orbit_nav"):
            return st.radio("探索导航", ["首页", *STATIONS], key="page")


def go(page):
    st.session_state["page"] = page


def page_header(page):
    glyph, description, _ = STATIONS[page]
    st.html(f'<header class="station-head"><span class="station-mark">{icon_image(glyph)}</span>'
            f'<div><h1>{page}</h1><p>{description}</p></div></header>')


def show_home():
    with st.container(key="orbit_hero"):
        st.html('<div class="hero-copy"><h1>今天，想探索什么？</h1>'
                '<p>在星轨嘉年华，孩子和家人可以一起玩游戏、<br>表达心情，安排每天的小事。</p></div>')
        st.button("开始兴趣探索　→", type="primary", on_click=go, args=("兴趣探索",))
    st.subheader("选择你的星球", anchor=False)
    pages = list(STATIONS)
    for group in (pages[:3], pages[3:]):
        for column, page in zip(st.columns(len(group)), group):
            glyph, description, action = STATIONS[page]
            with column.container(key=f"station_{glyph}", border=True):
                st.html(f'<div class="entry {glyph}"><i>{icon_image(glyph)}</i><h3>{page}</h3><p>{description}</p></div>')
                st.button(action + "　→", on_click=go, args=(page,), key=f"open_{glyph}")
