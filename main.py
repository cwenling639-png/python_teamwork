
import streamlit as st

from emotion import show_emotion
from schedule import show_schedule
from recommendation import show_recommendation
from game import show_game, leave_game
from simulation import show_simulation

st.set_page_config(
    page_title="星轨嘉年华",
    page_icon="🌟",
    layout="wide"
)

st.title("🌟 星轨嘉年华")
st.subheader("智能陪伴与生活辅助系统")
st.write("欢迎来到星轨嘉年华，探索兴趣、表达心情、安排日常生活。")

page = st.sidebar.radio(
    "功能导航",
    ["首页", "兴趣探索", "心情星球", "生活星球", "智能推荐", "用户模拟测试"],
    key="page"
)

# 离开兴趣探索页面时，结束当前游戏
previous_page = st.session_state.get("previous_page")

if previous_page == "兴趣探索" and page != "兴趣探索":
    leave_game()

st.session_state["previous_page"] = page

if page == "首页":
    st.write("选择左侧导航栏，进入你想体验的功能。")

elif page == "兴趣探索":
    show_game()

elif page == "心情星球":
    show_emotion()

elif page == "生活星球":
    show_schedule()

elif page == "智能推荐":
    show_recommendation()

elif page == "用户模拟测试":
    show_simulation()