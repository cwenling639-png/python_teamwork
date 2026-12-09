
import streamlit as st
import auth_ui
import user_store



# ==================================================
# 1. 虚拟人物资料
# ==================================================

PERSONAS = {
    "小宇": {
        "type": "兴趣导向型",
        "icon": "🧩",
        "description": "喜欢魔方、数字和规律性活动，倾向于优先体验自己感兴趣的内容。",
        "needs": ["清楚的游戏规则", "明确的操作提示", "符合兴趣的活动推荐"],
        "tasks": [
            "进入首页，找到兴趣探索入口",
            "进入魔方游戏，尝试完成一次操作",
            "查看游戏规则和操作提示",
            "进入智能推荐，查看推荐内容",
            "尝试从兴趣探索切换到其他模块"
        ]
    },

    "小安": {
        "type": "图片表达型",
        "icon": "🌈",
        "description": "比较习惯通过图片、表情和简单选项表达自己的想法。",
        "needs": ["图片和表情选择", "简单明了的操作", "可以跳过文字输入"],
        "tasks": [
            "进入心情星球",
            "选择一个心情表情",
            "尝试使用图片或选项表达心情",
            "查看是否可以跳过文字输入",
            "尝试修改或取消已经选择的内容"
        ]
    },

    "小乐": {
        "type": "步骤偏好型",
        "icon": "📅",
        "description": "喜欢明确的操作顺序，希望每一步都有清楚的提示。",
        "needs": ["明确的任务步骤", "清晰的完成反馈", "方便查看和修改任务"],
        "tasks": [
            "进入生活星球",
            "查看日常任务列表",
            "尝试添加一个新任务",
            "尝试完成或修改任务",
            "进入智能推荐，查看活动推荐"
        ]
    }
}


# ==================================================
# 2. 初始化测试记录
# ==================================================

def init_simulation():

    if "simulation_records" not in st.session_state:
        st.session_state["simulation_records"] = {
            name: [] for name in PERSONAS
        }


# ==================================================
# 3. 人物画像展示
# ==================================================

def show_personas():

    st.markdown("## 👥 虚拟用户画像")

    st.write("选择不同的虚拟人物，模拟不同的兴趣偏好和使用需求。")

    cols = st.columns(3)

    for i, (name, info) in enumerate(PERSONAS.items()):

        with cols[i]:

            with st.container(border=True):

                st.markdown(f"### {info['icon']} {name}")

                st.markdown(f"**人物类型：** {info['type']}")

                st.write(info["description"])

                st.markdown("**主要使用需求：**")

                for need in info["needs"]:
                    st.write(f"- {need}")


# ==================================================
# 4. 模拟测试任务
# ==================================================

def show_test_form(person_name):

    info = PERSONAS[person_name]

    st.markdown(f"## 🧪 {person_name}的模拟测试")

    st.info(
        f"人物类型：{info['type']}\n\n"
        f"模拟需求：{info['description']}"
    )

    st.markdown("### 测试任务")

    # 使用表单统一提交，避免填写过程中反复提交
    with st.form(key=f"form_{person_name}"):

        task_results = []

        for i, task in enumerate(info["tasks"]):

            completed = st.checkbox(
                task,
                key=f"task_{person_name}_{i}"
            )

            task_results.append(completed)

        st.markdown("### 测试评分")

        st.caption("根据实际体验情况评分，1分表示体验较困难，5分表示体验较顺畅。")

        usability = st.slider(
            "页面易用性",
            1, 5, 3,
            key=f"usability_{person_name}"
        )

        clarity = st.slider(
            "操作清晰度",
            1, 5, 3,
            key=f"clarity_{person_name}"
        )

        visual = st.slider(
            "视觉友好度",
            1, 5, 3,
            key=f"visual_{person_name}"
        )

        choice = st.slider(
            "自主选择性",
            1, 5, 3,
            key=f"choice_{person_name}"
        )

        st.markdown("### 测试问题记录")

        problems = st.text_area(
            "本次体验发现了哪些问题？",
            placeholder="例如：游戏操作提示不够明显，第一次使用时不容易理解……",
            key=f"problems_{person_name}"
        )

        suggestions = st.text_area(
            "你认为可以怎样改进？",
            placeholder="例如：增加操作说明，提供更明显的提示……",
            key=f"suggestions_{person_name}"
        )

        submitted = st.form_submit_button(
            "提交本次测试记录",
            use_container_width=True
        )

        if submitted:

            record = {
                "人物": person_name,
                "人物类型": info["type"],
                "完成任务": sum(task_results),
                "任务总数": len(task_results),
                "任务详情": {
                    task: result
                    for task, result in zip(info["tasks"], task_results)
                },
                "评分": {
                    "页面易用性": usability,
                    "操作清晰度": clarity,
                    "视觉友好度": visual,
                    "自主选择性": choice
                },
                "发现的问题": problems,
                "改进建议": suggestions
            }

            st.session_state["simulation_records"][person_name].append(record)

            st.success("本次测试记录已保存！")


# ==================================================
# 5. 测试报告
# ==================================================

def show_report():

    st.markdown("## 📊 模拟测试报告")

    records = st.session_state["simulation_records"]

    total_records = sum(
        len(person_records)
        for person_records in records.values()
    )

    if total_records == 0:

        st.info("目前还没有测试记录，请先完成人物模拟测试。")
        return

    st.metric("累计测试次数", total_records)

    st.markdown("### 各人物测试情况")

    all_scores = []

    for person_name, person_records in records.items():

        if not person_records:
            st.warning(f"{person_name}：尚未提交测试记录")
            continue

        latest = person_records[-1]

        st.markdown(f"#### {PERSONAS[person_name]['icon']} {person_name}")

        st.write(
            f"已完成任务：{latest['完成任务']} / {latest['任务总数']}"
        )

        score_values = latest["评分"].values()
        average = sum(score_values) / len(latest["评分"])

        st.progress(average / 5)
        st.write(f"平均体验评分：{average:.1f} / 5")

        all_scores.append(average)

        with st.expander("查看详细测试结果"):

            st.markdown("**任务完成情况**")

            for task, completed in latest["任务详情"].items():

                if completed:
                    st.write(f"✅ {task}")
                else:
                    st.write(f"⬜ {task}")

            st.markdown("**各项评分**")

            for item, score in latest["评分"].items():
                st.write(f"{item}：{score} / 5")

            st.markdown("**发现的问题**")
            st.write(latest["发现的问题"] or "暂未填写")

            st.markdown("**改进建议**")
            st.write(latest["改进建议"] or "暂未填写")

    if all_scores:

        st.divider()

        st.markdown("### 整体测试概况")

        overall_average = sum(all_scores) / len(all_scores)

        st.metric(
            "已提交人物的平均体验评分",
            f"{overall_average:.1f} / 5"
        )

        st.caption(
            "评分根据每个人物最近一次提交的记录计算，"
            "仅反映本次虚拟模拟体验，不代表真实用户评价。"
        )


# ==================================================
# 6. 模拟测试中心主页面
# ==================================================

def show_simulation():

    init_simulation()

    st.title("🧪 用户模拟测试中心")

    st.write(
        "通过不同虚拟用户画像，模拟不同使用需求下的系统体验，"
        "发现问题并为项目优化提供参考。"
    )

    st.divider()

    tab1, tab2, tab3 = st.tabs(
        ["👥 人物画像", "📝 开始测试", "📊 测试报告"]
    )

    with tab1:

        show_personas()

    with tab2:

        st.markdown("## 选择模拟人物")

        person_name = st.selectbox(
            "请选择本次模拟测试的人物",
            list(PERSONAS.keys())
        )

        show_test_form(person_name)

    with tab3:

        show_report()
