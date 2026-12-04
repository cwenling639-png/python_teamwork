
import streamlit as st
from game_storage import GAME_NAMES

# 游戏名称与游戏模块中的内部编号保持一致
GAME_DATA = [
    {
        "id": "cube",
        "name": "魔方探索",
        "tags": ["魔方", "空间", "逻辑"],
        "difficulty": "简单",
        "description": "通过观察颜色和转动魔方，探索不同的组合方式。",
        "reason": "适合对魔方和空间组合感兴趣的用户。"
    },
    {
        "id": "color",
        "name": "颜色分类",
        "tags": ["颜色", "分类"],
        "difficulty": "简单",
        "description": "将不同颜色的物品放入对应的区域。",
        "reason": "可以按照颜色进行分类和匹配。"
    },
    {
        "id": "shape",
        "name": "图形配对",
        "tags": ["图形", "观察", "逻辑"],
        "difficulty": "简单",
        "description": "观察不同形状，找到相同或对应的图形。",
        "reason": "适合喜欢观察图形和寻找规律的用户。"
    },
    {
        "id": "memory",
        "name": "记忆翻牌",
        "tags": ["记忆", "观察"],
        "difficulty": "中等",
        "description": "翻开卡片，寻找两张相同的图案。",
        "reason": "可以体验图案记忆和配对游戏。"
    },
    {
        "id": "tidy",
        "name": "物品归位",
        "tags": ["分类", "观察", "生活"],
        "difficulty": "简单",
        "description": "把不同物品放回对应的位置。",
        "reason": "适合喜欢整理和分类互动的用户。"
    }
]




# 根据兴趣计算推荐结果
def get_recommendations(interests, played_games=None):
    if played_games is None:
        played_games = []

    results = []

    for game in GAME_DATA:

        # 只推荐游戏记录系统中存在的游戏
        if game["id"] not in GAME_NAMES:
            continue

        score = len(set(interests) & set(game["tags"]))

        if game["name"] not in played_games:
            score += 1

        if score > 0:
            results.append((score, game))

    results.sort(key=lambda x: x[0], reverse=True)

    return [game for score, game in results]


def open_game(game_id):
    st.session_state["selected_game"] = game_id
    st.session_state["page"] = "兴趣探索"

# 展示推荐页面
def show_recommendation():

    st.title("🌟 智能兴趣推荐")
    st.write("根据你的兴趣，发现更多有趣的小游戏吧！")
    st.divider()

    all_interests = [
        "魔方", "空间", "逻辑",
        "颜色", "分类",
        "图形", "观察",
        "记忆", "生活"
    ]

    # 初始化页面状态
    if "interests_confirmed" not in st.session_state:
        st.session_state["interests_confirmed"] = False

    if "recommendation_results" not in st.session_state:
        st.session_state["recommendation_results"] = []

    # 尚未确认兴趣时，显示选择区域
    if not st.session_state["interests_confirmed"]:

        st.subheader("🎨 选择你的兴趣")

        interests = st.multiselect(
            "你喜欢哪些内容？",
            options=all_interests,
            default=[
                item for item in st.session_state.get("user_interests", [])
                if item in all_interests
            ],
            key="interest_picker"
        )

        if st.button("确定", type="primary", key="confirm_interests"):

            if not interests:
                st.warning("请至少选择一项感兴趣的内容。")
            else:
                st.session_state["user_interests"] = interests
                st.session_state["interests_confirmed"] = True
                st.session_state["recommendation_results"] = []
                st.rerun()

    # 确认后，收起选择区域
    else:

        selected = st.session_state.get("user_interests", [])

        st.success("已选择的兴趣：" + "、".join(selected))

        if st.button("修改兴趣", key="edit_interests"):
            st.session_state["interests_confirmed"] = False
            st.session_state["recommendation_results"] = []
            st.rerun()

        st.divider()

        if st.button("为我推荐小游戏", type="primary"):

            played_games = st.session_state.get("played_games", [])

            results = get_recommendations(
                selected,
                played_games
            )

            st.session_state["recommendation_results"] = results
            st.rerun()

    
    # 展示推荐结果
    results = st.session_state.get("recommendation_results", [])

    if results:
        st.subheader("✨ 为你推荐")

        for index, game in enumerate(results, 1):

            with st.container(border=True):

                st.markdown(f"### {index}. {game['name']}")
                st.write(game["description"])
                st.caption(f"推荐理由：{game['reason']}")
                st.caption(f"难度：{game['difficulty']}")

                if st.button(
                    "我想玩这个",
                    key=f"play_{game['id']}",
                    on_click=open_game,
                    args=(game["id"],)
                ):
                    pass
