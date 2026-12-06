
import streamlit as st
import textwrap

from emotion import show_emotion
from schedule import show_schedule
from recommendation import show_recommendation
from game import show_game, leave_game
from simulation import show_simulation


# ============================================================
# 一、页面基础设置
# ============================================================

st.set_page_config(
    page_title="星轨嘉年华",
    page_icon="🌟",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 二、统一页面样式
# ============================================================

def load_global_css():

    st.markdown("""
    <style>

    /* ========================================================
       1. 全局颜色
       ======================================================== */

    :root {
        --page-bg: #F7F6F2;
        --sidebar-bg: #EEF0F8;
        --card-bg: #FFFFFF;

        --title-color: #41445E;
        --heading-color: #50536D;
        --text-color: #55576B;
        --muted-color: #686D87;

        --border-color: #E6E5ED;
        --sidebar-border: #E1E4EF;
        --button-border: #D9DDF0;

        --primary-color: #7F8DBB;
        --primary-hover: #6D7BAA;
        --hover-color: #F0F1FA;
        --decoration-color: #929BCB;
    }


    
/* ========================================================
   2. 全站字体
   ======================================================== */

/* 页面默认字体 */
html,
body,
.stApp {
    font-family:
        "YouYuan",
        "幼圆",
        "Comic Sans MS",
        "Microsoft YaHei",
        sans-serif !important;
}

/* 普通文字、标题和表单控件 */
h1, h2, h3, h4, h5, h6,
p, li, label,
button, input, textarea, select {
    font-family:
        "YouYuan",
        "幼圆",
        "Comic Sans MS",
        "Microsoft YaHei",
        sans-serif !important;
}

/* 特别保护 Streamlit 的 Material Symbols 图标字体 */
span[data-testid="stIconMaterial"],
[data-testid="stIconMaterial"],
.material-symbols-rounded,
.material-symbols-outlined,
.material-icons,
.material-icons-round {
    font-family: "Material Symbols Rounded" !important;
    font-weight: normal !important;
    font-style: normal !important;
    font-size: 24px;
    line-height: 1;
    letter-spacing: normal;
    text-transform: none;
    white-space: nowrap;
    direction: ltr;
    font-feature-settings: "liga";
    -webkit-font-feature-settings: "liga";
    -webkit-font-smoothing: antialiased;
}



    /* ========================================================
       3. 页面整体
       ======================================================== */

    .stApp {
        background: var(--page-bg);
        color: var(--text-color);
    }

    .block-container {
        max-width: 1200px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1 {
        color: var(--title-color) !important;
        font-weight: 750 !important;
        letter-spacing: 1px;
    }

    h2, h3 {
        color: var(--heading-color) !important;
        font-weight: 650 !important;
    }

    p, li, label {
        color: var(--text-color);
    }


    /* ========================================================
       4. 侧边栏
       ======================================================== */

    [data-testid="stSidebar"] {
        background: var(--sidebar-bg);
        border-right: 1px solid var(--sidebar-border);
    }

    [data-testid="stSidebar"] h1 {
        color: var(--title-color) !important;
        font-size: 25px;
    }

    [data-testid="stSidebar"] label {
        color: var(--heading-color);
        font-size: 15px;
        font-weight: 550;
    }

    [data-testid="stSidebar"] p {
        color: var(--muted-color);
    }


    /* ========================================================
       5. 普通卡片
       ======================================================== */

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 17px;
        padding: 13px;
    }


    /* ========================================================
       6. 按钮
       ======================================================== */

    .stButton > button {
        border-radius: 12px;
        border: 1px solid var(--button-border);
        background: #FFFFFF;
        color: var(--heading-color) !important;
        font-weight: 600;
        min-height: 42px;
        transition: all 0.2s ease;
    }

    .stButton > button:hover {
        border-color: var(--decoration-color);
        background: var(--hover-color);
        color: var(--title-color) !important;
    }

    .stButton > button[kind="primary"] {
        background: var(--primary-color);
        border-color: var(--primary-color);
        color: #FFFFFF !important;
    }

    .stButton > button[kind="primary"]:hover {
        background: var(--primary-hover);
        border-color: var(--primary-hover);
        color: #FFFFFF !important;
    }


    /* ========================================================
       7. 输入框和下拉框
       ======================================================== */

    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input {
        border-radius: 10px;
        background: #FFFFFF;
        color: var(--text-color);
    }

    [data-baseweb="select"] > div {
        border-radius: 10px;
        background: #FFFFFF;
    }


    /* ========================================================
       8. 提示框、分隔线
       ======================================================== */

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    hr {
        border-color: #E8E7EE;
    }


    /* ========================================================
       9. 首页欢迎区域
       ======================================================== */

    .home-hero {
        position: relative;
        overflow: hidden;

        background: #F7F6F2;
        border: 1px solid #E6E5ED;
        border-radius: 22px;

        padding: 32px;
        margin-bottom: 25px;
    }

    .home-eyebrow {
        color: #777D9A;
        font-size: 15px;
        font-weight: 600;
        letter-spacing: 2px;
        margin-bottom: 8px;
    }

    .home-title {
        color: #41445E;
        font-size: 34px;
        font-weight: 750;
        line-height: 1.5;
        margin-top: 5px;
        margin-bottom: 12px;
    }

    .home-description {
        color: #686D87;
        font-size: 16px;
        line-height: 2;
        max-width: 700px;
    }


    /* ========================================================
       10. 首页装饰元素
       ======================================================== */

    .deco-star {
        position: absolute;
        color: #929BCB;
        font-size: 25px;
        pointer-events: none;
    }

    .deco-star.one {
        top: 20px;
        right: 45px;
    }

    .deco-star.two {
        bottom: 25px;
        right: 100px;
        font-size: 18px;
    }

    .deco-star.three {
        top: 75px;
        right: 175px;
        font-size: 15px;
    }

    .deco-moon {
        position: absolute;
        top: 25px;
        right: 115px;
        font-size: 35px;
        pointer-events: none;
    }

    .deco-cloud {
        position: absolute;
        bottom: 15px;
        right: 25px;
        font-size: 32px;
        opacity: 0.8;
        pointer-events: none;
    }

    .star-mascot {
        display: inline-flex;
        width: 65px;
        height: 65px;

        align-items: center;
        justify-content: center;

        background: #F1EAF8;
        border: 2px solid #D9DDF0;
        border-radius: 50%;

        font-size: 38px;
        margin-left: 10px;
        vertical-align: middle;
    }


    /* ========================================================
       11. 星轨路线
       ======================================================== */

    .star-orbit {
        height: 35px;
        margin: 5px 0 15px;
        border-top: 2px dashed #929BCB;
        border-radius: 50%;
        opacity: 0.65;
    }


    /* ========================================================
       12. 四个小星球装饰
       ======================================================== */

    .planet-decoration {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 15px;
        margin: 15px 0 22px;
    }

    .planet-decoration span {
        display: inline-flex;
        width: 58px;
        height: 58px;

        align-items: center;
        justify-content: center;

        background: #EEF0F8;
        border: 1px solid #D9DDF0;
        border-radius: 50%;

        font-size: 29px;
    }


    /* ========================================================
       13. 项目介绍
       ======================================================== */

    .section-note {
        color: #55576B;
        font-size: 16px;
        line-height: 2;
    }

    .intro-highlight {
        background: #FFFFFF;
        border: 1px solid #E6E5ED;
        border-radius: 16px;
        padding: 20px 22px;
        line-height: 2;
        color: #55576B;
    }


    /* ========================================================
       14. 四大星球功能卡片
       ======================================================== */

    .feature-label {
        color: #777D9A;
        font-size: 13px;
        margin-bottom: 8px;
        font-weight: 700;
        letter-spacing: 1px;
    }

    .feature-description {
        color: #55576B;
        font-size: 15px;
        line-height: 1.9;
        min-height: 75px;
    }


    /* ========================================================
       15. 设计理念
       ======================================================== */

    .idea-number {
        color: #929BCB;
        font-size: 25px;
        font-weight: 750;
        margin-bottom: 7px;
    }

    .idea-title {
        color: #50536D;
        font-size: 18px;
        font-weight: 700;
        margin-bottom: 8px;
    }

    .idea-description {
        color: #686D87;
        font-size: 14px;
        line-height: 1.9;
    }


    /* ========================================================
       16. 星轨寄语
       ======================================================== */

    .message-card {
        background: #F1EAF8;
        border: 1px solid #E0D9ED;
        border-radius: 20px;
        padding: 27px;
        text-align: center;
        line-height: 2;
    }

    .message-title {
        color: #50536D;
        font-size: 21px;
        font-weight: 750;
        margin-bottom: 12px;
    }

    .message-text {
        color: #686D87;
        font-size: 16px;
        line-height: 2.1;
    }


    /* ========================================================
       17. 页脚
       ======================================================== */

    .star-footer {
        text-align: center;
        color: #9697A8;
        font-size: 13px;
        padding: 30px 0 10px 0;
        line-height: 1.8;
    }


    /* ========================================================
       18. 手机端适配
       ======================================================== */

    @media (max-width: 700px) {

        .block-container {
            padding: 1rem 0.8rem 2rem;
        }

        .home-hero {
            padding: 24px 18px;
        }

        .home-title {
            font-size: 25px;
        }

        .home-description {
            font-size: 15px;
        }

        .deco-moon {
            right: 18px;
            top: 12px;
            font-size: 26px;
        }

        .deco-star.one {
            right: 60px;
        }

        .deco-cloud {
            font-size: 24px;
        }

        .star-mascot {
            width: 48px;
            height: 48px;
            font-size: 28px;
        }

        .planet-decoration {
            gap: 9px;
        }

        .planet-decoration span {
            width: 43px;
            height: 43px;
            font-size: 24px;
        }

        .feature-description {
            min-height: auto;
        }

        .message-card {
            padding: 20px 15px;
        }

        h1 {
            font-size: 1.65rem !important;
        }

        h2 {
            font-size: 1.35rem !important;
        }

        .stButton > button {
            min-height: 44px;
            font-size: 15px;
        }
    }

    </style>
    """, unsafe_allow_html=True)


load_global_css()


# ============================================================
# 三、页面跳转
# ============================================================

def go_to_page(target_page):
    st.session_state["page"] = target_page


# ============================================================
# 四、侧边栏
# ============================================================

with st.sidebar:

    st.markdown("# 🌟 星轨嘉年华")

    st.caption("探索兴趣 · 表达心情 · 发现生活")

    st.divider()

    page = st.radio(
        "功能导航",
        [
            "首页",
            "兴趣探索",
            "心情星球",
            "生活星球",
            "智能推荐",
            "用户模拟测试"
        ],
        key="page"
    )

    st.divider()

    st.caption("✨ 按照自己的节奏探索")

    st.caption("每一次尝试都值得被记录。")


# ============================================================
# 五、离开游戏时结束当前局
# ============================================================

previous_page = st.session_state.get("previous_page")

if previous_page == "兴趣探索" and page != "兴趣探索":
    leave_game()

st.session_state["previous_page"] = page


# ============================================================
# 六、首页
# ============================================================

def show_home():

    # --------------------------------------------------------
    # 1. 欢迎区域
    # --------------------------------------------------------

    st.html(
        textwrap.dedent("""
        <div class="home-hero">

            <div class="deco-moon">🌙</div>
            <div class="deco-star one">✦</div>
            <div class="deco-star two">✧</div>
            <div class="deco-star three">✦</div>
            <div class="deco-cloud">☁️</div>

            <div class="home-eyebrow">
                WELCOME TO STARTRACK
            </div>

            <div class="home-title">
                🌟 欢迎来到星轨嘉年华
                <span class="star-mascot">⭐</span>
            </div>

            <div class="home-description">
                这里是一个充满兴趣与想象的探索空间。
                <br>
                你可以发现喜欢的活动，表达自己的心情，
                也可以慢慢探索生活中的各种可能。
                <br>
                不必追赶别人的脚步，
                按照自己的节奏探索就好。
            </div>

        </div>
        """)
    )

    # 星轨装饰
    st.markdown(
        '<div class="star-orbit"></div>',
        unsafe_allow_html=True
    )


    # --------------------------------------------------------
    # 2. 认识星轨嘉年华
    # --------------------------------------------------------

    st.subheader("🌍 认识星轨嘉年华")

    st.html(
        """
        <div class="intro-highlight">

            星轨嘉年华是一款面向自闭症儿童及青少年的
            智能陪伴与生活辅助系统。

            <br><br>

            我们希望通过轻松、有趣、低压力的互动方式，
            打造一个可以探索兴趣、表达心情和安排日常生活的空间。

            <br><br>

            在这里，使用者可以根据自己的兴趣选择活动，
            通过不同的方式表达感受，
            也可以借助图片和分步骤提示了解日常任务。

            <br><br>

            平台不以纠正或改变个体为目标，
            而是尊重每个人的兴趣、表达习惯和生活节奏，
            让每个人都能按照自己的方式参与和探索。

        </div>
        """
    )

    st.write("")


    # --------------------------------------------------------
    # 3. 探索四大星球
    # --------------------------------------------------------

    st.subheader("🪐 探索四大星球")

    st.caption(
        "四个不同的探索空间，带来兴趣、表达与生活中的新体验。"
    )

    # 四个小星球装饰
    st.markdown(
        """
        <div class="planet-decoration">
            <span>🎮</span>
            <span>🎨</span>
            <span>🏡</span>
            <span>✨</span>
        </div>
        """,
        unsafe_allow_html=True
    )


    # 第一行：兴趣探索、心情星球

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.markdown(
                '<div class="feature-label">'
                'PLANET 01 · INTEREST'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown("## 🎮 兴趣探索")

            st.markdown(
                """
                <div class="feature-description">
                    从喜欢的游戏和活动出发，
                    探索魔方、颜色分类、图形配对等互动内容。
                    可以根据自己的兴趣选择游戏，
                    并按照适合自己的难度进行体验。
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            st.button(
                "进入兴趣探索 →",
                key="home_game",
                use_container_width=True,
                on_click=go_to_page,
                args=("兴趣探索",)
            )


    with col2:

        with st.container(border=True):

            st.markdown(
                '<div class="feature-label">'
                'PLANET 02 · EMOTION'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown("## 🎨 心情星球")

            st.markdown(
                """
                <div class="feature-description">
                    通过表情、选择和简单记录等方式，
                    表达当下的心情与感受。
                    不需要复杂的语言，
                    也可以留下属于自己的情绪记录。
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            st.button(
                "进入心情星球 →",
                key="home_emotion",
                use_container_width=True,
                on_click=go_to_page,
                args=("心情星球",)
            )


    # 第二行：生活星球、智能推荐

    col3, col4 = st.columns(2)

    with col3:

        with st.container(border=True):

            st.markdown(
                '<div class="feature-label">'
                'PLANET 03 · DAILY LIFE'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown("## 🏡 生活星球")

            st.markdown(
                """
                <div class="feature-description">
                    围绕卧室、厨房、浴室和学校等生活场景，
                    提供图片辅助和任务分步骤提示，
                    帮助使用者了解日常活动的安排。
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            st.button(
                "进入生活星球 →",
                key="home_schedule",
                use_container_width=True,
                on_click=go_to_page,
                args=("生活星球",)
            )


    with col4:

        with st.container(border=True):

            st.markdown(
                '<div class="feature-label">'
                'PLANET 04 · SMART GUIDE'
                '</div>',
                unsafe_allow_html=True
            )

            st.markdown("## ✨ 智能推荐")

            st.markdown(
                """
                <div class="feature-description">
                    结合使用者的兴趣和活动偏好，
                    推荐可能感兴趣的游戏与活动，
                    帮助发现更多值得尝试的内容。
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            st.button(
                "进入智能推荐 →",
                key="home_recommendation",
                use_container_width=True,
                on_click=go_to_page,
                args=("智能推荐",)
            )


    st.write("")
    st.divider()


    # --------------------------------------------------------
    # 4. 我们希望带来的改变
    # --------------------------------------------------------

    st.subheader("🌱 我们希望带来的改变")

    st.markdown(
        """
        <div class="section-note">
            星轨嘉年华关注的不只是功能本身，
            更希望让使用者在轻松的互动中发现兴趣、
            表达感受，并逐渐找到适合自己的生活方式。
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")


    # 第一行理念

    idea1, idea2 = st.columns(2)

    with idea1:

        with st.container(border=True):

            st.markdown(
                """
                <div class="idea-number">01</div>

                <div class="idea-title">
                    🎮 发现兴趣
                </div>

                <div class="idea-description">
                    从喜欢的事物出发，
                    提供不同类型的互动活动，
                    让兴趣成为探索世界的起点。
                </div>
                """,
                unsafe_allow_html=True
            )


    with idea2:

        with st.container(border=True):

            st.markdown(
                """
                <div class="idea-number">02</div>

                <div class="idea-title">
                    🎨 表达感受
                </div>

                <div class="idea-description">
                    提供多种心情表达方式，
                    尊重不同的表达习惯，
                    让每一种感受都有被看见的机会。
                </div>
                """,
                unsafe_allow_html=True
            )


    # 第二行理念

    idea3, idea4 = st.columns(2)

    with idea3:

        with st.container(border=True):

            st.markdown(
                """
                <div class="idea-number">03</div>

                <div class="idea-title">
                    🏡 融入日常
                </div>

                <div class="idea-description">
                    通过生活场景、图片和分步骤提示，
                    让日常活动更加清晰，
                    帮助使用者了解生活中的小事情。
                </div>
                """,
                unsafe_allow_html=True
            )


    with idea4:

        with st.container(border=True):

            st.markdown(
                """
                <div class="idea-number">04</div>

                <div class="idea-title">
                    ✨ 自主选择
                </div>

                <div class="idea-description">
                    尊重每个人的兴趣和个人节奏，
                    鼓励自主选择喜欢的活动，
                    不以速度和排名评价探索过程。
                </div>
                """,
                unsafe_allow_html=True
            )


    st.write("")
    st.divider()


    # --------------------------------------------------------
    # 5. 星轨寄语
    # --------------------------------------------------------

    st.html(
        """
        <div class="message-card">

            <div class="message-title">
                💌 来自星轨嘉年华的寄语
            </div>

            <div class="message-text">

                每个人都有属于自己的星球，
                也有独特的兴趣、想法和表达方式。

                <br>

                不必急着追赶别人的脚步，
                也不必因为一次尝试没有成功而失去信心。

                <br>

                每一次探索，
                每一个小小的发现，
                都值得被记录和珍藏。

                <br><br>

                <strong>
                    愿你在自己的星球上，
                    找到喜欢的事情，
                    按照自己的节奏闪闪发光。 ⭐
                </strong>

            </div>

        </div>
        """
    )


    # --------------------------------------------------------
    # 页脚
    # --------------------------------------------------------

    st.markdown(
        """
        <div class="star-footer">

            🌟 星轨嘉年华 · 每一次探索都值得被看见

            用兴趣连接生活，用陪伴记录成长

        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# 七、页面路由
# ============================================================

if page == "首页":

    show_home()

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
