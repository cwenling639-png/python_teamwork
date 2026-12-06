import streamlit as st

from emotion import show_emotion
from game import leave_game, show_game
from recommendation import show_recommendation
from schedule import show_schedule
from simulation import show_simulation
from ui import apply_style, navigation, page_header, show_home

st.set_page_config(page_title="星轨嘉年华", page_icon="🪐", layout="wide", initial_sidebar_state="auto")
apply_style()
page = navigation()
if st.session_state.get("previous_page") == "兴趣探索" and page != "兴趣探索":
    leave_game()
st.session_state["previous_page"] = page

with st.container(key="orbit_content"):
    if page == "首页":
        show_home()
    else:
        page_header(page)
        render = {"兴趣探索": show_game, "心情星球": show_emotion, "生活星球": show_schedule,
                  "智能推荐": show_recommendation, "用户模拟测试": show_simulation}
        if page == "智能推荐":
            with st.container(border=True, key="recommend_panel"):
                render[page]()
        else:
            render[page]()
