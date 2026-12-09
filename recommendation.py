
import streamlit as st
from game_storage import GAME_NAMES
from ai_service import generate_ai_text
import auth_ui
import user_store


# ============================================================
# 一、游戏推荐数据
# ============================================================

GAME_DATA = [
    {
        "id": "cube",
        "name": "魔方探索",
        "icon": "🧊",
        "tags": ["魔方", "空间", "逻辑"],
        "difficulty": "简单",
        "description": "通过观察颜色和转动魔方，探索不同的组合方式。",
        "reason": "可以观察不同颜色和空间组合，探索魔方的变化。"
    },
    {
        "id": "color",
        "name": "颜色分类",
        "icon": "🎨",
        "tags": ["颜色", "分类"],
        "difficulty": "简单",
        "description": "将不同颜色的物品放入对应的区域。",
        "reason": "可以按照颜色进行观察、辨认和分类。"
    },
    {
        "id": "shape",
        "name": "图形配对",
        "icon": "🔷",
        "tags": ["图形", "观察", "逻辑"],
        "difficulty": "简单",
        "description": "观察不同形状，找到相同或对应的图形。",
        "reason": "可以尝试观察图形、比较形状和寻找规律。"
    },
    {
        "id": "memory",
        "name": "记忆翻牌",
        "icon": "🌙",
        "tags": ["记忆", "观察"],
        "difficulty": "中等",
        "description": "翻开卡片，寻找两张相同的图案。",
        "reason": "可以体验图案观察和配对活动。"
    },
    {
        "id": "tidy",
        "name": "物品归位",
        "icon": "🧺",
        "tags": ["分类", "观察", "生活"],
        "difficulty": "简单",
        "description": "把不同物品放回对应的位置。",
        "reason": "可以通过物品分类，体验简单的整理活动。"
    }
]


# ============================================================
# 二、兴趣选项
# ============================================================

ALL_INTERESTS = [
    "魔方", "空间", "逻辑",
    "颜色", "分类",
    "图形", "观察",
    "记忆", "生活"
]


# ============================================================
# 三、推荐算法
# ============================================================

def get_recommendations(interests, played_games=None):

    if played_games is None:
        played_games = []

    played_games = set(played_games)
    results = []

    for game in GAME_DATA:

        # 只考虑游戏记录系统中登记的游戏
        if game["id"] not in GAME_NAMES:
            continue

        # 计算实际匹配的兴趣
        matched_tags = [
            tag for tag in game["tags"]
            if tag in interests
        ]

        # 匹配兴趣数量
        score = len(matched_tags)

        # 是否已经体验过
        is_played = game["name"] in played_games

        result = game.copy()
        result["matched_tags"] = matched_tags
        result["score"] = score
        result["is_played"] = is_played

        results.append(result)

    # 兴趣匹配数量优先，其次优先展示尚未体验的游戏
    results.sort(
        key=lambda item: (
            -item["score"],
            item["is_played"]
        )
    )

    return results


# ============================================================
# 四、游戏跳转
# ============================================================

def open_game(game_id):

    st.session_state["selected_game"] = game_id
    st.session_state["page"] = "兴趣探索"


# ============================================================
# 五、AI 推荐说明
# ============================================================

def generate_game_reason(game):

    interests = st.session_state.get(
        "user_interests", []
    )

    prompt = f"""
用户选择的兴趣：{ "、".join(interests) }

推荐的活动：{game["name"]}

活动介绍：{game["description"]}

活动标签：{ "、".join(game["tags"]) }

匹配的兴趣：{ "、".join(game["matched_tags"]) }

原有推荐理由：{game["reason"]}

请根据以上信息，为这个活动生成一段个性化推荐说明。

要求：
1. 使用自然、友好的中文。
2. 说明这个活动与用户兴趣的联系。
3. 语言简洁，控制在50至80字。
4. 不要夸大活动效果。
5. 不要给用户施加压力，强调可以自由选择。
"""

    return generate_ai_text(prompt)



# ============================================================
# 五、推荐卡片
# ============================================================

def show_game_card(game, index, category):

    with st.container(border=True):

        # 游戏标题
        col1, col2 = st.columns([5, 1])

        with col1:
            st.markdown(
                f"### {game['icon']} {game['name']}"
            )

        with col2:
            if game["is_played"]:
                st.caption("体验过")

        # 游戏介绍
        st.write(game["description"])

        # 匹配标签
        if game["matched_tags"]:

            st.markdown("**匹配兴趣：**")

            st.write(
                " · ".join(game["matched_tags"])
            )

            st.caption(
                "推荐理由：与你选择的"
                + "、".join(game["matched_tags"])
                + "兴趣相符。"
            )

        else:

            st.caption(
                "推荐理由：" + game["reason"]
            )

        # 难度
        st.caption(
            f"难度：{game['difficulty']}"
        )


        # AI 推荐说明
        if st.button(
            "✨ AI 生成推荐说明",
            key=f"ai_reason_{category}_{game['id']}",
            use_container_width=True
        ):

            with st.spinner("AI 正在为你生成推荐说明……"):

                try:
                    result = generate_game_reason(game)

                    if result:
                        st.session_state.setdefault(
                            "ai_recommendation_reasons", {}
                        )[game["id"]] = result
                    else:
                        st.warning(
                            "暂时无法生成 AI 推荐说明，"
                            "你仍然可以参考原来的推荐理由。"
                        )

                except Exception:
                    st.warning(
                        "AI 服务暂时不可用，请稍后再试。"
                    )

        # 展示已经生成的 AI 推荐说明
        ai_reasons = st.session_state.get(
            "ai_recommendation_reasons", {}
        )

        if game["id"] in ai_reasons:

            st.info(
                "✨ AI 推荐说明\n\n"
                + ai_reasons[game["id"]]
            )



        # 游戏入口
        button_text = (
            "再次体验"
            if game["is_played"]
            else "我想玩这个"
        )

        st.button(
            button_text,
            key=f"play_{category}_{game['id']}",
            use_container_width=True,
            on_click=open_game,
            args=(game["id"],)
        )


# ============================================================
# 六、智能推荐主页面
# ============================================================

def _go_to_emotion_page():
    """跳转心情星球：page 是侧边栏 radio 的 widget key，只能在 on_click 回调里改。"""

    st.session_state["page"] = "心情星球"


def _go_to_schedule_page():
    """跳转生活星球：同上。"""

    st.session_state["page"] = "生活星球"


def show_recommendation():

    st.title("🌟 智能兴趣推荐")

    st.write(
        "根据你选择的兴趣，发现喜欢的活动，"
        "也可以尝试新的玩法。"
    )

    st.divider()

    # 初始化页面状态
    if "interests_confirmed" not in st.session_state:
        st.session_state["interests_confirmed"] = False

    if "recommendation_results" not in st.session_state:
        st.session_state["recommendation_results"] = []

    # ========================================================
    # 1. 兴趣选择
    # ========================================================

    if not st.session_state["interests_confirmed"]:

        st.subheader("🎨 选择你的兴趣")

        st.write(
            "选择你感兴趣的内容，可以选择一项或多项。"
        )

        interests = st.multiselect(
            "你喜欢哪些内容？",
            options=ALL_INTERESTS,
            default=[
                item
                for item in st.session_state.get(
                    "user_interests", []
                )
                if item in ALL_INTERESTS
            ],
            key="interest_picker",
            placeholder="请选择感兴趣的内容"
        )

        st.caption(
            "没有固定的选择标准，可以按照自己的喜好自由选择。"
        )

        if st.button(
            "确认兴趣",
            type="primary",
            use_container_width=True,
            key="confirm_interests"
        ):

            if not interests:

                st.warning("请至少选择一项感兴趣的内容。")

            else:

                st.session_state["user_interests"] = interests
                st.session_state["interests_confirmed"] = True
                st.session_state["recommendation_results"] = []
                st.session_state["ai_recommendation_reasons"] = {}

                st.rerun()

    # ========================================================
    # 2. 已确认兴趣
    # ========================================================

    else:

        selected = st.session_state.get(
            "user_interests", []
        )

        st.subheader("💫 我的兴趣")

        st.write("、".join(selected))

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "修改兴趣",
                use_container_width=True,
                key="edit_interests"
            ):

                st.session_state["interests_confirmed"] = False
                st.session_state["recommendation_results"] = []
                st.session_state["interests_confirmed"] = False
                st.session_state["ai_recommendation_reasons"] = {}

                st.rerun()

        with col2:

            if st.button(
                "为我推荐",
                type="primary",
                use_container_width=True,
                key="generate_recommendations"
            ):

                played_games = st.session_state.get(
                    "played_games", []
                )

                results = get_recommendations(
                    selected,
                    played_games
                )

                st.session_state[
                    "recommendation_results"
                ] = results

                st.rerun()

    # ========================================================
    # 3. 展示推荐结果
    # ========================================================

    results = st.session_state.get(
        "recommendation_results", []
    )

    if results:

        matched_games = [
            game for game in results
            if game["score"] > 0
        ]

        explore_games = [
            game for game in results
            if game["score"] == 0
        ]

        st.divider()

        # 符合兴趣的游戏
        st.subheader("✨ 符合兴趣")

        st.caption(
            "这些活动与你主动选择的兴趣有直接联系。"
        )

        if matched_games:

            for index, game in enumerate(matched_games, 1):

                show_game_card(
                    game,
                    index,
                    "matched"
                )

        else:

            st.info(
                "暂时没有找到直接匹配的活动，"
                "可以看看下面的拓展尝试。"
            )

        # 拓展尝试
        st.divider()

        st.subheader("🌱 拓展尝试")

        st.caption(
            "也可以尝试一些不同类型的活动，"
            "看看有没有新的兴趣。"
        )

        if explore_games:

            # 优先展示还没有体验过的游戏
            for index, game in enumerate(
                explore_games[:3], 1
            ):

                show_game_card(
                    game,
                    index,
                    "explore"
                )

        else:

            st.info(
                "目前所有可推荐的活动都与你选择的兴趣有关。"
            )

        # 页面底部提示
        st.divider()

        st.caption(
            "推荐结果仅供探索参考，你可以自由选择喜欢的活动，"
            "也可以随时修改兴趣。"
        )

        # ========================================================
        # 4. 其他星球入口
        # ========================================================

        st.divider()

        with st.container(border=True):

            st.markdown("### 还可以去其他星球看看")

            st.write(
                "除了探索喜欢的游戏，"
                "也可以记录此刻的心情，或者安排自己的生活。"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.button(
                    "🎨 去心情星球",
                    use_container_width=True,
                    key="recommendation_to_emotion",
                    on_click=_go_to_emotion_page
                )

            with col2:

                st.button(
                    "🏡 去生活星球",
                    use_container_width=True,
                    key="recommendation_to_schedule",
                    on_click=_go_to_schedule_page
                )
