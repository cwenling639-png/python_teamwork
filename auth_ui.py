"""星轨嘉年华 · 登录 / 注册窗口与当前用户会话。"""

import json

import streamlit as st

import user_store

DATA_STATE_KEYS = (
    "_sch_items", "_sch_habits", "_sch_changes", "_sch_scene_activities",
    "_sch_habits_inited", "_sch_next_id", "_sch_habit_next_id", "_sch_selected_scene",
    "user_interests", "interests_confirmed", "recommendation_results",
    "ai_recommendation_reasons", "simulation_records",
    "shenyan_games_state", "played_games",
    "emotion_expression_state", "emotion_chat_state", "emotion_notebook",
)

AVATARS = ("🌟", "🌙", "🧩", "🎨", "🚀", "🐻", "🌱", "🎵")


def init_session():
    """恢复上次保持登录的账号；没有人登录时使用本机游客。"""
    if "current_user" not in st.session_state:
        restored = user_store.restore()
        st.session_state["current_user"] = restored or user_store.ensure_guest()


def current_user():
    init_session()
    return st.session_state["current_user"]


def current_user_id():
    return current_user()["id"]


def _clear_module_state():
    for key in DATA_STATE_KEYS:
        st.session_state.pop(key, None)


def _activate(user, remember=True):
    st.session_state["current_user"] = user
    if remember:
        user_store.remember(user["id"])
    else:
        user_store.forget()
    _clear_module_state()
    # 让偏好设置跟着账号走，而不是留在上一个账号的页面状态里。
    user_store.save_state(user["id"], "interests", user.get("interests", []))
    user_store.save_state(user["id"], "profile", {
        "nickname": user["nickname"], "gender": user["gender"], "age": user["age"],
        "interests": user.get("interests", []), "self_intro": user["self_intro"],
        "avatar": user["avatar"],
    })


def logout():
    user_store.forget()
    _clear_module_state()
    st.session_state["current_user"] = user_store.ensure_guest()


def _interest_options(user):
    extra = [item for item in user.get("interests", []) if item not in user_store.DEFAULT_INTERESTS]
    return list(user_store.DEFAULT_INTERESTS) + extra


@st.dialog("🔐 登录 / 注册")
def show_auth_dialog():
    user = current_user()
    tab_login, tab_register = st.tabs(["登录", "注册新账号"])

    with tab_login:
        if user["is_guest"]:
            st.caption("登录后，你的兴趣、心情、日程和测试记录都会保存在这个账号下。")
        else:
            st.caption(f"当前已登录：{user['avatar']} {user['nickname']}（{user['username']}）")
        with st.form("auth_login_form", clear_on_submit=False):
            username = st.text_input("账号", placeholder="注册时填写的账号")
            password = st.text_input("密码", type="password")
            remember = st.checkbox("保持登录状态（下次打开自动登录）", value=True)
            submitted = st.form_submit_button("登录", type="primary", use_container_width=True)
        if submitted:
            try:
                signed_in = user_store.login(username, password)
                _activate(signed_in, remember)
                st.success(f"欢迎回来，{signed_in['nickname']}！")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    with tab_register:
        st.caption("填写基本信息后即可注册，所有填写内容都会保存到数据库。")
        with st.form("auth_register_form", clear_on_submit=False):
            col1, col2 = st.columns(2)
            new_username = col1.text_input("账号 *", max_chars=20, placeholder="3-20 个字符，用于登录")
            new_password = col2.text_input("密码 *", type="password", placeholder="至少 6 个字符")
            confirm_password = st.text_input("确认密码 *", type="password")
            col3, col4 = st.columns([2, 1])
            nickname = col3.text_input("昵称 *", max_chars=30, placeholder="想让我们怎么称呼你")
            gender = col4.selectbox("性别", user_store.GENDERS, index=3)
            age = st.number_input("年龄", min_value=3, max_value=120, value=10, step=1)
            avatar = st.selectbox("头像", AVATARS, index=0)
            interests = st.multiselect(
                "喜好（可多选）", user_store.DEFAULT_INTERESTS,
                placeholder="选一个或几个你喜欢的",
            )
            other_interests = st.text_input("其他喜好（用逗号隔开，可不填）")
            self_intro = st.text_area("自我介绍（可不填）", max_chars=300,
                                      placeholder="介绍一下自己，比如喜欢做什么、希望得到什么帮助")
            submitted = st.form_submit_button("注册并登录", type="primary", use_container_width=True)
        if submitted:
            if new_password != confirm_password:
                st.error("两次填写的密码不一样。")
            else:
                extra = [item.strip() for item in other_interests.split("，") + other_interests.split(",")]
                all_interests = list(dict.fromkeys(list(interests) + [item for item in extra if item]))
                try:
                    created = user_store.register(
                        new_username, new_password, nickname, gender, age,
                        all_interests, self_intro, avatar,
                    )
                    _activate(created, remember=True)
                    st.success(f"注册成功，欢迎 {created['nickname']}！")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


def render_profile_form(user):
    with st.form("auth_profile_form", clear_on_submit=False):
        col1, col2 = st.columns([2, 1])
        nickname = col1.text_input("昵称", value=user["nickname"], max_chars=30)
        gender = col2.selectbox("性别", user_store.GENDERS,
                                index=user_store.GENDERS.index(user["gender"])
                                if user["gender"] in user_store.GENDERS else 3)
        col3, col4 = st.columns([1, 2])
        age_value = col3.number_input("年龄", min_value=3, max_value=120,
                                      value=user["age"] or 10, step=1)
        avatar_options = list(AVATARS)
        if user["avatar"] not in avatar_options:
            avatar_options.insert(0, user["avatar"])
        avatar = col4.selectbox("头像", avatar_options,
                                index=avatar_options.index(user["avatar"]))
        interests = st.multiselect("喜好", _interest_options(user), default=user.get("interests", []))
        other = st.text_input("补充其他喜好（用逗号隔开）")
        self_intro = st.text_area("自我介绍", value=user["self_intro"], max_chars=300)
        if st.form_submit_button("💾 保存资料", use_container_width=True):
            extra = [item.strip() for item in other.split("，") + other.split(",")]
            all_interests = list(dict.fromkeys(list(interests) + [item for item in extra if item]))
            try:
                updated = user_store.update_profile(
                    user["id"], nickname, gender, age_value,
                    all_interests, self_intro, avatar,
                )
                st.session_state["current_user"] = updated
                user_store.save_state(updated["id"], "interests", all_interests)
                user_store.save_state(updated["id"], "profile", {
                    "nickname": nickname, "gender": gender, "age": age_value,
                    "interests": all_interests, "self_intro": self_intro, "avatar": avatar,
                })
                st.success("个人资料已保存。")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def render_user_panel():
    """侧边栏登录入口与资料卡片。"""
    user = current_user()
    with st.container(border=True):
        col1, col2 = st.columns([1, 3])
        col1.markdown(f"### {user['avatar']}")
        col2.markdown(f"**{user['nickname']}**")
        if user["is_guest"]:
            col2.caption("游客 · 数据保存在这台电脑")
        else:
            col2.caption(f"账号：{user['username']}")
            with st.expander("👤 查看 / 修改个人资料"):
                st.write(f"- 性别：{user['gender']}")
                st.write(f"- 年龄：{user['age'] or '未填写'}")
                st.write(f"- 喜好：{'、'.join(user.get('interests', [])) or '未填写'}")
                st.write(f"- 自我介绍：{user['self_intro'] or '未填写'}")
                render_profile_form(user)
        if st.button("🔐 登录 / 注册", key="auth_open_dialog", use_container_width=True):
            show_auth_dialog()
        if not user["is_guest"] and st.button("退出登录（切换游客）", key="auth_logout",
                                              use_container_width=True):
            logout()
            st.rerun()


def render_login_hint():
    """首页温和提示：登录后所有填写内容都能跟随账号保存。"""
    user = current_user()
    if not user["is_guest"]:
        return
    with st.container(border=True):
        st.markdown("#### 🌟 保存属于你的探索记录")
        st.caption("注册一个账号，兴趣、心情、日程和测试记录都会保存在你的名下，下次打开还能继续。")
        if st.button("🔐 登录 / 注册", key="auth_open_dialog_home", type="primary"):
            show_auth_dialog()
