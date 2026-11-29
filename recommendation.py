

import streamlit as st


# 1. 游戏推荐数据
GAME_DATA = [
    {
        "name": "魔方探索",
        "tags": ["魔方", "空间", "逻辑"],
        "difficulty": "简单",
        "description": "通过观察颜色和转动魔方，探索不同的组合方式。",
        "reason": "适合对魔方和空间组合感兴趣的用户。"
    },
    {
        "name": "颜色分类",
        "tags": ["颜色", "分类"],
        "difficulty": "简单",
        "description": "将不同颜色的物品放入对应的区域。",
        "reason": "可以按照颜色进行分类和匹配。"
    },
    {
        "name": "图形配对",
        "tags": ["图形", "观察", "逻辑"],
        "difficulty": "简单",
        "description": "观察不同形状，找到相同或对应的图形。",
        "reason": "适合喜欢观察图形和寻找规律的用户。"
    },
    {
        "name": "记忆翻牌",
        "tags": ["记忆", "观察"],
        "difficulty": "中等",
        "description": "翻开卡片，寻找两张相同的图案。",
        "reason": "可以体验图案记忆和配对游戏。"
    },
    {
        "name": "节奏小星星",
        "tags": ["音乐", "节奏"],
        "difficulty": "简单",
        "description": "跟随简单的节奏提示，进行轻松的互动。",
        "reason": "适合对声音和节奏互动感兴趣的用户。"
    },
    {
        "name": "星星找不同",
        "tags": ["观察", "图形"],
        "difficulty": "中等",
        "description": "观察两幅图片，找出其中的不同之处。",
        "reason": "适合喜欢观察和探索细节的用户。"
    }
]


# 2. 根据兴趣计算推荐结果
def get_recommendations(interests, played_games=None):

    if played_games is None:
        played_games = []

    results = []

    for game in GAME_DATA:

        # 计算兴趣标签匹配数量
        score = len(set(interests) & set(game["tags"]))

        # 优先推荐尚未玩过的游戏
        if game["name"] not in played_games:
            score += 1

        if score > 0:
            results.append((score, game))

    # 按匹配分数从高到低排序
    results.sort(key=lambda x: x[0], reverse=True)

    return [game for score, game in results]


# 3. 展示推荐页面
def show_recommendation():

    st.title("🌟 智能兴趣推荐")
    st.write("根据你的兴趣，发现更多有趣的小游戏吧！")

    st.divider()

    # 读取其他模块传递过来的兴趣数据
    saved_interests = st.session_state.get("user_interests", [])

    # 用户可以自主选择感兴趣的内容
    all_interests = [
        "魔方", "空间", "逻辑",
        "颜色", "分类",
        "图形", "观察",
        "记忆", "音乐", "节奏"
    ]

    st.subheader("🎨 选择你的兴趣")

    interests = st.multiselect(
        "你喜欢哪些内容？",
        options=all_interests,
        default=[
            item for item in saved_interests
            if item in all_interests
        ]
    )

    st.divider()

    # 读取游戏参与记录
    played_games = st.session_state.get("played_games", [])

    # 点击按钮生成推荐
    if st.button("为我推荐小游戏", type="primary"):

        if not interests:
            st.warning("请先选择至少一项感兴趣的内容。")

        else:
            recommendations = get_recommendations(
                interests,
                played_games
            )

            st.session_state["user_interests"] = interests
            st.session_state["recommendation_results"] = recommendations

    # 展示推荐结果
    results = st.session_state.get(
        "recommendation_results", []
    )

    if results:

        st.subheader("✨ 为你推荐")

        for index, game in enumerate(results, 1):

            with st.container(border=True):

                st.markdown(
                    f"### {index}. {game['name']}"
                )

                st.write(game["description"])

                st.caption(
                    f"推荐理由：{game['reason']}"
                )

                st.caption(
                    f"难度：{game['difficulty']}"
                )

                if st.button(
                    "我想玩这个",
                    key=f"play_{index}"
                ):
                    st.session_state["selected_game"] = game["name"]

                    st.success(
                        f"已选择：{game['name']}！"
                    )

    else:
        st.info("选择你感兴趣的内容，点击按钮查看推荐吧！")
