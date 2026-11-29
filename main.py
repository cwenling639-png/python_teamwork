
import streamlit as st

from emotion import show_emotion
from schedule import show_schedule
from recommendation import show_recommendation
from game import show_game, leave_game

st.set_page_config(
    page_title="星轨嘉年华",
    page_icon="🌟",
    layout="wide"
)

# 系统首页
st.title("🌟 星轨嘉年华")
st.subheader("智能陪伴与生活辅助系统")
st.write("欢迎来到星轨嘉年华，探索兴趣、表达心情、安排日常生活。")

# 左侧导航栏
page = st.sidebar.radio(
    "功能导航",
    ["首页", "兴趣探索", "心情星球", "生活星球", "智能推荐"]
)

if page != "兴趣探索":
    leave_game()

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
