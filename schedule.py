from pathlib import Path
from copy import deepcopy

import base64
import html
import json
from datetime import date, timedelta

import streamlit as st
import streamlit.components.v1 as components

import auth_ui
import user_store


# ============================================================
# 一、常量与场景配置
# ============================================================

ICON_CHOICES = [
    "⭐", "📚", "🎨", "⚽", "🍎", "🪥", "🧼", "🎒",
    "🌙", "🎵", "🧩", "🚀", "🐻", "🌱", "🛏️", "🍼",
]

# 四个生活场景
SCENES = {
    "卧室": {
        "icon": "🛏️",
        "description": "整理物品，开启一天的生活",
        "color": "#EDF2FF",
        "border": "#C9D8FF",
        "examples": ["整理床铺", "收拾书包", "整理衣物"],
        "image": "bedroom.jpg",
    },
    "浴室": {
        "icon": "🪥",
        "description": "学习个人卫生与日常洗漱",
        "color": "#EAF7EF",
        "border": "#C5E8D0",
        "examples": ["刷牙", "洗脸", "洗手"],
        "image": "bathroom.jpg",
    },
    "厨房": {
        "icon": "🍎",
        "description": "认识厨房物品，体验简单生活活动",
        "color": "#FFF3E3",
        "border": "#F6DDBA",
        "examples": ["准备水果", "整理餐具", "收拾桌面"],
        "image": "kitchen.jpg",
    },
    "校园": {
        "icon": "🎒",
        "description": "整理学习用品，安排校园生活",
        "color": "#F2ECFF",
        "border": "#DCCBFA",
        "examples": ["整理课本", "准备文具", "收拾书包"],
        "image": "school.jpg",
    },
}

# 每个场景的初始活动模板
DEFAULT_SCENE_ACTIVITIES = {
    "卧室": [
        {
            "id": "bedroom_1",
            "title": "整理床铺",
            "icon": "🛏️",
            "steps": [
                "拿开床上的物品",
                "把被子铺平",
                "整理好枕头",
                "检查床铺是否整齐",
            ],
        },
        {
            "id": "bedroom_2",
            "title": "收拾书桌",
            "icon": "📚",
            "steps": [
                "看看桌面上有哪些物品",
                "把书本放在一起",
                "将文具放回文具盒",
                "把桌面整理干净",
            ],
        },
        {
            "id": "bedroom_3",
            "title": "整理衣物",
            "icon": "👕",
            "steps": [
                "找到需要整理的衣物",
                "将干净衣物叠好",
                "把衣物放进衣柜",
            ],
        },
    ],
    "浴室": [
        {
            "id": "bathroom_1",
            "title": "刷牙",
            "icon": "🪥",
            "steps": [
                "拿出牙刷和牙膏",
                "挤适量牙膏",
                "认真刷牙",
                "漱口并清洗牙刷",
                "把牙刷放回原位",
            ],
        },
        {
            "id": "bathroom_2",
            "title": "洗脸",
            "icon": "🧼",
            "steps": [
                "准备好毛巾",
                "打开水龙头",
                "用清水洗脸",
                "用毛巾擦干脸",
                "整理好洗漱用品",
            ],
        },
        {
            "id": "bathroom_3",
            "title": "洗手",
            "icon": "💧",
            "steps": [
                "打开水龙头",
                "打湿双手",
                "使用洗手液",
                "搓洗双手",
                "冲洗干净并擦干",
            ],
        },
    ],
    "厨房": [
        {
            "id": "kitchen_1",
            "title": "清洗水果",
            "icon": "🍎",
            "steps": [
                "准备需要清洗的水果",
                "将水果放入水盆",
                "用清水清洗水果",
                "把水果放在干净的盘子里",
            ],
        },
        {
            "id": "kitchen_2",
            "title": "整理餐具",
            "icon": "🍽️",
            "steps": [
                "收集用过的餐具",
                "将餐具分类摆放",
                "把餐具放到指定位置",
            ],
        },
        {
            "id": "kitchen_3",
            "title": "收拾桌面",
            "icon": "🧽",
            "steps": [
                "收起桌面上的食物",
                "把物品放回原位",
                "用抹布擦拭桌面",
            ],
        },
    ],
    "校园": [
        {
            "id": "school_1",
            "title": "整理课本",
            "icon": "📖",
            "steps": [
                "查看当天的课程安排",
                "找到需要的课本",
                "按照课程顺序放好课本",
            ],
        },
        {
            "id": "school_2",
            "title": "准备文具",
            "icon": "✏️",
            "steps": [
                "准备铅笔和橡皮",
                "检查尺子等学习用品",
                "将文具放进文具盒",
            ],
        },
        {
            "id": "school_3",
            "title": "收拾书包",
            "icon": "🎒",
            "steps": [
                "查看第二天的课程",
                "找到需要带的课本",
                "放入文具盒和其他用品",
                "检查书包是否收拾完整",
            ],
        },
    ],
}

# 兼容旧任务：原来没有场景的任务归入“其他”
ALL_SCENES = list(SCENES.keys()) + ["其他"]

DEFAULT_HABITS = [
    ("🪥", "刷牙"),
    ("🧼", "洗漱"),
    ("🎒", "整理书包"),
]

STATUS_TEXT = {
    "todo": "⬜ 待完成",
    "done": "✅ 已完成",
}


# ============================================================
# 二、页面样式
# ============================================================

_CSS = """
<style>
.planet-grid {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin: 8px 0 16px;
}

.planet-card {
    display: flex;
    align-items: center;
    gap: 14px;
    background: linear-gradient(135deg,#fdf7ff,#eef4ff);
    border: 1px solid #e2d8ff;
    border-radius: 16px;
    padding: 12px 16px;
    box-shadow: 0 3px 10px rgba(110,80,190,.08);
}

.planet-card.done {
    background: linear-gradient(135deg,#f3fff7,#eafaf0);
    border-color: #bfe6cd;
    opacity: .85;
}

.planet-icon {
    font-size: 32px;
    line-height: 1;
    min-width: 42px;
    text-align: center;
}

.planet-title {
    font-weight: 700;
    font-size: 17px;
    color: #3b2f63;
}

.planet-sub {
    font-size: 13px;
    color: #7a7196;
    margin-top: 4px;
}

.planet-status {
    margin-left: auto;
    font-size: 13px;
    font-weight: 600;
    color: #5f3fb0;
    white-space: nowrap;
}

.planet-card.done .planet-status {
    color: #2e8b57;
}

.scene-card {
    border-radius: 18px;
    padding: 18px 14px;
    text-align: center;
    min-height: 170px;
    border: 1px solid;
    margin-bottom: 8px;
}

.scene-icon {
    font-size: 42px;
    margin-bottom: 8px;
}

.scene-name {
    font-size: 21px;
    font-weight: 700;
    color: #443568;
    margin-bottom: 6px;
}

.scene-description {
    font-size: 13px;
    color: #766b91;
    min-height: 38px;
}

.habit-card {
    text-align: center;
    background: linear-gradient(160deg,#fffaf2,#fff2e2);
    border: 1px solid #ffe0b8;
    border-radius: 18px;
    padding: 16px 8px;
}

.habit-card.done {
    background: linear-gradient(160deg,#f3fff7,#eafaf0);
    border-color: #bfe6cd;
}

.habit-icon {
    font-size: 38px;
}

.icon-img {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    object-fit: cover;
    vertical-align: middle;
}

.icon-img.habit {
    width: 46px;
    height: 46px;
}
</style>
"""


# ============================================================
# 三、数据层
# ============================================================

def _persist_schedule():
    """把当前账号的日程、习惯、变化和自定义活动全部写回数据库。"""
    user_store.save_state(auth_ui.current_user_id(), "schedule", {
        "items": st.session_state.get("_sch_items", {}),
        "habits": st.session_state.get("_sch_habits", {}),
        "changes": st.session_state.get("_sch_changes", {}),
        "scene_activities": st.session_state.get("_sch_scene_activities", {}),
        "next_id": st.session_state.get("_sch_next_id", 1),
        "habit_next_id": st.session_state.get("_sch_habit_next_id", 1),
        "selected_scene": st.session_state.get("_sch_selected_scene", "全部"),
    })


def _ensure_state():
    """初始化页面数据；已登录用户直接读取自己保存过的内容。"""

    st.session_state.setdefault("_sch_items", {})
    st.session_state.setdefault("_sch_habits", {})
    st.session_state.setdefault("_sch_changes", {})

    st.session_state.setdefault("_sch_next_id", 1)
    st.session_state.setdefault("_sch_habit_next_id", 1)

    st.session_state.setdefault("_sch_selected_scene", "全部")

    if "_sch_scene_activities" not in st.session_state:
        st.session_state["_sch_scene_activities"] = deepcopy(
            DEFAULT_SCENE_ACTIVITIES
        )

    saved = user_store.load_state(auth_ui.current_user_id(), "schedule", {})
    if isinstance(saved, dict) and saved:
        st.session_state["_sch_items"] = saved.get("items", {})
        st.session_state["_sch_habits"] = saved.get("habits", {})
        st.session_state["_sch_changes"] = saved.get("changes", {})
        st.session_state["_sch_scene_activities"] = (
            saved.get("scene_activities") or deepcopy(DEFAULT_SCENE_ACTIVITIES)
        )
        st.session_state["_sch_next_id"] = saved.get("next_id", 1)
        st.session_state["_sch_habit_next_id"] = saved.get("habit_next_id", 1)
        st.session_state["_sch_selected_scene"] = saved.get("selected_scene", "全部")

    st.session_state["_sch_habits_inited"] = set(st.session_state["_sch_habits"].keys())


def _load_items(day):
    """读取某一天的任务，并兼容旧版数据。"""

    items = st.session_state["_sch_items"].get(day, [])

    for item in items:
        # 旧任务没有 scene 字段时，默认归入其他
        item.setdefault("scene", "其他")

    return sorted(items, key=lambda x: x["order"])


def _add_item(day, title, icon, scene, start_time, note):
    """添加一项生活任务。"""

    items = st.session_state["_sch_items"].setdefault(day, [])

    items.append({
        "id": st.session_state["_sch_next_id"],
        "title": title,
        "icon": icon,
        "scene": scene,
        "time": start_time,
        "note": note,
        "order": len(items),
        "status": "todo",
    })

    st.session_state["_sch_next_id"] += 1
    _persist_schedule()


def _update_item(day, item_id, **fields):
    """修改任务信息。"""

    for item in st.session_state["_sch_items"].get(day, []):
        if item["id"] == item_id:
            item.update(fields)
            _persist_schedule()
            return


def _delete_item(day, item_id):
    """删除任务。"""

    items = st.session_state["_sch_items"].get(day, [])

    st.session_state["_sch_items"][day] = [
        item for item in items
        if item["id"] != item_id
    ]
    _persist_schedule()


def _move_item(day, item_id, delta):
    """调整任务顺序。"""

    items = _load_items(day)

    idx = next(
        (i for i, item in enumerate(items) if item["id"] == item_id),
        -1
    )

    new_idx = idx + delta

    if idx < 0 or new_idx < 0 or new_idx >= len(items):
        return

    items[idx]["order"], items[new_idx]["order"] = (
        items[new_idx]["order"],
        items[idx]["order"],
    )
    _persist_schedule()


def _load_habits(day):
    """读取当天习惯，第一次访问时添加默认习惯。"""

    habits = st.session_state["_sch_habits"].setdefault(day, [])
    inited = st.session_state["_sch_habits_inited"]

    if day not in inited:
        for icon, name in DEFAULT_HABITS:
            habits.append({
                "id": st.session_state["_sch_habit_next_id"],
                "name": name,
                "icon": icon,
                "done": False,
            })

            st.session_state["_sch_habit_next_id"] += 1

        inited.add(day)
        _persist_schedule()

    return habits


def _add_habit(day, name, icon):
    habits = st.session_state["_sch_habits"].setdefault(day, [])

    habits.append({
        "id": st.session_state["_sch_habit_next_id"],
        "name": name,
        "icon": icon,
        "done": False,
    })

    st.session_state["_sch_habit_next_id"] += 1
    _persist_schedule()


def _update_habit(day, habit_id, **fields):
    for habit in st.session_state["_sch_habits"].get(day, []):
        if habit["id"] == habit_id:
            habit.update(fields)
            _persist_schedule()
            return


def _delete_habit(day, habit_id):
    habits = st.session_state["_sch_habits"].get(day, [])

    st.session_state["_sch_habits"][day] = [
        habit for habit in habits
        if habit["id"] != habit_id
    ]
    _persist_schedule()


def _load_changes(day):
    return st.session_state["_sch_changes"].setdefault(day, [])


# ============================================================
# 四、小工具
# ============================================================

def _rerun():
    """兼容不同版本的 Streamlit。"""

    try:
        st.rerun()
    except AttributeError:
        st.experimental_rerun()


def _is_image_icon(icon):
    return isinstance(icon, str) and icon.startswith("data:image/")


def _icon_html(icon, css_class="planet-icon", default="⭐"):
    """显示 Emoji 或上传的图片。"""

    value = icon or default

    if _is_image_icon(value):
        return (
            f'<img class="{css_class} icon-img" '
            f'src="{value}" alt="图标">'
        )

    return (
        f'<div class="{css_class}">'
        f'{html.escape(value)}'
        f'</div>'
    )


def _card_html(item):
    """生成任务图卡。"""

    done = item["status"] == "done"
    cls = "planet-card done" if done else "planet-card"

    scene = item.get("scene", "其他")
    scene_icon = SCENES.get(scene, {}).get("icon", "⭐")

    sub = item.get("time") or "随时"

    if item.get("note"):
        sub += " · " + item["note"]

    return (
        f'<div class="{cls}">'
        + _icon_html(item["icon"], "planet-icon")
        + '<div>'
        + f'<div class="planet-title">{html.escape(item["title"])}</div>'
        + f'<div class="planet-sub">'
        + f'{scene_icon} {html.escape(scene)} · {html.escape(sub)}'
        + '</div>'
        + '</div>'
        + f'<div class="planet-status">'
        + f'{STATUS_TEXT.get(item["status"], "")}'
        + '</div>'
        + '</div>'
    )


def _show_cards(items):
    """统一显示任务图卡。"""

    st.markdown(
        '<div class="planet-grid">',
        unsafe_allow_html=True
    )

    for item in items:
        st.markdown(
            _card_html(item),
            unsafe_allow_html=True
        )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )


def _speak_button(text, label="🔊 语音"):
    """使用浏览器自带语音功能朗读文字。"""

    safe_text = json.dumps(text, ensure_ascii=False)

    btn_html = f"""
    <div>
      <button onclick="speakNow()" style="
        border:none;
        background:#efe8ff;
        color:#5f3fb0;
        border-radius:10px;
        padding:6px 12px;
        cursor:pointer;
        font-size:13px;
        font-weight:600;">
        {html.escape(label)}
      </button>
    </div>

    <script>
      function speakNow() {{
        if (!('speechSynthesis' in window)) {{
          alert('当前浏览器不支持语音朗读');
          return;
        }}

        window.speechSynthesis.cancel();

        var u = new SpeechSynthesisUtterance({safe_text});
        u.lang = 'zh-CN';
        u.rate = 0.9;

        window.speechSynthesis.speak(u);
      }}
    </script>
    """

    components.html(btn_html, height=42)


def _icon_picker(label, key, current=None):
    """支持预设 Emoji、自定义文字和图片上传。"""

    current = current or "⭐"

    idx = (
        ICON_CHOICES.index(current)
        if current in ICON_CHOICES
        else 0
    )

    preset = st.selectbox(
        f"{label}（预设）",
        ICON_CHOICES,
        index=idx,
        key=f"{key}_sel",
    )

    custom_default = (
        current
        if (
            not _is_image_icon(current)
            and current not in ICON_CHOICES
        )
        else ""
    )

    with st.expander("🎨 自定义图标（可选）", expanded=False):

        custom = st.text_input(
            "输入 Emoji 或短文字（最多8个字）",
            value=custom_default,
            max_chars=8,
            key=f"{key}_txt",
        )

        uploaded = st.file_uploader(
            "上传图片（PNG/JPG/GIF/WEBP，建议小于1MB）",
            type=["png", "jpg", "jpeg", "gif", "webp"],
            key=f"{key}_file",
        )

    if uploaded is not None:

        if uploaded.size > 1024 * 1024:
            st.warning("图片超过1MB，请换一张小一点的图片")

        else:
            mime = uploaded.type or "image/png"

            b64 = base64.b64encode(
                uploaded.getvalue()
            ).decode("ascii")

            return f"data:{mime};base64,{b64}"

    if custom and custom.strip():
        return custom.strip()

    if _is_image_icon(current):
        return current

    return preset

def _scene_image_path(scene):
    """获取场景图片路径。"""

    filename = SCENES[scene]["image"]
    return Path(__file__).parent / "assets" / filename


# ============================================================
# 五、第一阶段新增：生活场景地图
# ============================================================

def _select_scene(scene):
    """进入指定场景或返回场景地图。"""

    st.session_state["_sch_selected_scene"] = scene
    _persist_schedule()



def show_scene_map():
    """展示紧凑型生活场景地图。"""

    st.subheader("🗺️ 生活场景地图")
    st.caption("选择一个场景，看看有哪些日常活动可以探索。")

    activities = st.session_state["_sch_scene_activities"]

    # 两列布局，每行展示两个场景
    cols = st.columns(2)

    for index, (scene, info) in enumerate(SCENES.items()):

        scene_activities = activities.get(scene, [])

        with cols[index % 2]:

            image_path = _scene_image_path(scene)

            # 场景图片：保持原来的固定宽度
            if image_path.exists():
                st.image(
                    str(image_path),
                    width=200
                )
            else:
                st.markdown(
                    f"<div style='width:200px;font-size:64px;"
                    f"text-align:center;background:{info['color']};"
                    f"padding:25px 0;border-radius:16px'>"
                    f"{info['icon']}</div>",
                    unsafe_allow_html=True,
                )

            # 场景名称
            st.markdown(
                f"<div style='font-size:21px;font-weight:700;"
                f"color:#443568;margin-top:2px;margin-bottom:2px'>"
                f"{scene}</div>",
                unsafe_allow_html=True,
            )

            # 场景介绍
            st.markdown(
                f"<div style='font-size:13px;color:#766b91;"
                f"margin:2px 0 4px;min-height:20px'>"
                f"{info['description']}</div>",
                unsafe_allow_html=True,
            )

            st.caption(f"预设活动：{len(scene_activities)} 项")

            # 进入场景：按钮宽度与图片一致
            st.button(
                f"进入{scene} →",
                key=f"scene_card_{scene}",
                use_container_width=False,
                on_click=_select_scene,
                args=(scene,),
            )




def show_scene_detail(scene):
    """展示场景详情、预设活动和活动管理。"""

    info = SCENES[scene]

    st.button(
        "← 返回生活场景地图",
        key="back_to_scene_map",
        on_click=_select_scene,
        args=("全部",),
    )

    st.markdown("---")

    # ==================================================
    # 一、场景图片与基本信息
    # ==================================================

    # 左侧放小图片，右侧放场景名称和介绍
    image_path = _scene_image_path(scene)

    col1, col2 = st.columns([1, 4])

    with col1:
        if image_path.exists():
            st.image(
                str(image_path),
                width=110
            )
        else:
            st.markdown(
                f"<div style='width:110px;height:80px;"
                f"display:flex;align-items:center;justify-content:center;"
                f"background:{info['color']};border-radius:12px;"
                f"font-size:40px'>{info['icon']}</div>",
                unsafe_allow_html=True,
            )

    with col2:
        st.markdown(
            f"<div style='font-size:25px;font-weight:800;"
            f"color:#443568;margin-top:8px'>"
            f"{info['icon']} {scene}</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<div style='font-size:15px;color:#766b91;"
            f"margin-top:5px'>{info['description']}</div>",
            unsafe_allow_html=True,
        )

    # ==================================================
    # 二、获取当前场景的活动
    # ==================================================

    activities = st.session_state["_sch_scene_activities"]
    scene_activities = activities.setdefault(scene, [])

    st.markdown("---")
    st.subheader("✨ 可以探索的活动")

    st.caption(
        f"这里有 {len(scene_activities)} 项活动。"
        "你可以选择喜欢的活动，也可以删除或添加活动。"
    )

    if not scene_activities:
        st.info("目前还没有活动，可以在下方添加自己喜欢的活动。")

    # ==================================================
    # 三、展示每项活动
    # ==================================================

    for activity in scene_activities:

        with st.expander(
            f"{activity['icon']}　{activity['title']}",
            expanded=False,
        ):

            st.markdown("**活动步骤**")

            for index, step in enumerate(activity["steps"], start=1):

                st.markdown(
                    f"""
                    <div style="
                        background:#F5F2FF;
                        border-radius:12px;
                        padding:12px;
                        margin:7px 0;
                        font-size:16px;
                        color:#493D69;
                    ">
                        <b>第 {index} 步</b><br>
                        {html.escape(step)}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # 语音提示
            if st.button(
                "🔊 朗读活动步骤",
                key=f"speak_scene_{scene}_{activity['id']}",
            ):
                text = "。".join(activity["steps"])
                _speak_button(text, "🔊 点击朗读")

            st.divider()

            # 编辑活动
            with st.form(
                f"edit_scene_activity_{scene}_{activity['id']}"
            ):

                new_title = st.text_input(
                    "活动名称",
                    value=activity["title"],
                )

                new_icon = st.text_input(
                    "活动图标",
                    value=activity["icon"],
                    max_chars=8,
                )

                new_steps = st.text_area(
                    "活动步骤（每行填写一个步骤）",
                    value="\n".join(activity["steps"]),
                    height=150,
                )

                if st.form_submit_button("💾 保存修改"):

                    step_list = [
                        step.strip()
                        for step in new_steps.splitlines()
                        if step.strip()
                    ]

                    if not new_title.strip():
                        st.warning("活动名称不能为空")

                    elif not step_list:
                        st.warning("至少需要填写一个活动步骤")

                    else:
                        activity["title"] = new_title.strip()
                        activity["icon"] = new_icon.strip() or "⭐"
                        activity["steps"] = step_list
                        _persist_schedule()

                        st.success("活动修改成功")
                        _rerun()

            # 删除活动
            if st.button(
                "🗑️ 删除这项活动",
                key=f"delete_scene_activity_{scene}_{activity['id']}",
            ):

                activities[scene] = [
                    item for item in activities[scene]
                    if item["id"] != activity["id"]
                ]
                _persist_schedule()

                st.success("活动已删除")
                _rerun()

    # ==================================================
    # 四、添加自定义活动
    # ==================================================

    st.markdown("---")
    st.subheader("➕ 添加自己的活动")

    with st.form(
        f"add_scene_activity_{scene}",
        clear_on_submit=True,
    ):

        new_title = st.text_input(
            "活动名称",
            placeholder="例如：整理玩具",
        )

        new_icon = st.text_input(
            "活动图标",
            value="⭐",
            max_chars=8,
        )

        new_steps = st.text_area(
            "活动步骤（每行填写一个步骤）",
            placeholder="例如：\n找到需要整理的玩具\n将玩具分类\n把玩具放回收纳盒",
            height=130,
        )

        if st.form_submit_button("➕ 添加活动"):

            step_list = [
                step.strip()
                for step in new_steps.splitlines()
                if step.strip()
            ]

            if not new_title.strip():
                st.warning("请填写活动名称")

            elif not step_list:
                st.warning("请至少填写一个活动步骤")

            else:
                activities[scene].append({
                    "id": f"{scene}_custom_{st.session_state['_sch_next_id']}",
                    "title": new_title.strip(),
                    "icon": new_icon.strip() or "⭐",
                    "steps": step_list,
                })

                st.session_state["_sch_next_id"] += 1
                _persist_schedule()

                st.success("自定义活动添加成功")
                _rerun()


# ============================================================
# 六、今日日程
# ============================================================

def show_today():

    st.subheader("📅 今日日程")

    day = st.date_input(
        "选择日期",
        value=date.today(),
        key="_sch_today_day",
    ).isoformat()

    items = _load_items(day)

    if not items:
        st.info(
            "这一天还没有安排，去「日程管理」添加第一条吧 ✨"
        )
        return

    done = sum(
        1 for item in items
        if item["status"] == "done"
    )

    st.progress(done / len(items))
    st.caption(f"完成进度：{done}/{len(items)}")

    all_text = "今天的安排是：" + "。".join(
        f"{item['title']}，"
        f"{item.get('time') or '时间待定'}，"
        f"{item.get('note') or ''}"
        for item in items
    )

    _speak_button(
        all_text,
        label="🔊 朗读全部日程"
    )

    for item in items:

        st.markdown(
            _card_html(item),
            unsafe_allow_html=True
        )

        c1, c2 = st.columns(2)

        with c1:

            label = (
                "↩️ 撤销完成"
                if item["status"] == "done"
                else "✅ 标记完成"
            )

            if st.button(
                label,
                key=f"done_{item['id']}_{day}"
            ):

                new_status = (
                    "todo"
                    if item["status"] == "done"
                    else "done"
                )

                _update_item(
                    day,
                    item["id"],
                    status=new_status
                )

                _rerun()

        with c2:

            _speak_button(
                item["title"] + "。" + (
                    item.get("note") or ""
                )
            )


# ============================================================
# 七、日程管理
# ============================================================

def show_manage():

    st.subheader("🛠️ 日程管理")

    day = st.date_input(
        "管理哪一天",
        value=date.today(),
        key="_sch_manage_day",
    ).isoformat()

    # 添加任务
    with st.expander("➕ 添加新任务", expanded=False):

        with st.form(
            "add_schedule_form",
            clear_on_submit=True
        ):

            title = st.text_input("活动名称（短句）")

            scene = st.selectbox(
                "所属生活场景",
                ALL_SCENES,
                index=0,
            )

            icon = _icon_picker(
                "图标来源",
                "add_schedule_icon"
            )

            start_time = st.text_input(
                "时间（如 09:00，可留空）"
            )

            note = st.text_input(
                "短句说明（可留空）"
            )

            if st.form_submit_button("➕ 添加"):

                if title.strip():

                    _add_item(
                        day,
                        title.strip(),
                        icon,
                        scene,
                        start_time.strip(),
                        note.strip(),
                    )

                    st.success("任务已添加")
                    _rerun()

                else:
                    st.warning("请先填写活动名称")

    items = _load_items(day)

    st.markdown(f"**共 {len(items)} 项安排**")

    if not items:
        st.info("还没有任务，可以点击上方添加。")
        return

    for item in items:

        scene_icon = SCENES.get(
            item.get("scene"),
            {}
        ).get("icon", "⭐")

        icon_label = (
            "🖼️"
            if _is_image_icon(item["icon"])
            else (item["icon"] or "⭐")
        )

        with st.expander(
            f"{icon_label} {item['title']}　"
            f"{scene_icon}{item.get('scene', '其他')}　"
            f"{STATUS_TEXT.get(item['status'], '')}"
        ):

            with st.form(f"edit_{item['id']}_{day}"):

                new_title = st.text_input(
                    "活动名称",
                    value=item["title"]
                )

                current_scene = item.get("scene", "其他")

                new_scene = st.selectbox(
                    "所属生活场景",
                    ALL_SCENES,
                    index=ALL_SCENES.index(current_scene)
                    if current_scene in ALL_SCENES else 4,
                )

                new_icon = _icon_picker(
                    "图标来源",
                    f"edit_schedule_icon_{item['id']}",
                    current=item["icon"],
                )

                new_time = st.text_input(
                    "时间",
                    value=item.get("time") or ""
                )

                new_note = st.text_input(
                    "说明",
                    value=item.get("note") or ""
                )

                if st.form_submit_button("💾 保存"):

                    if not new_title.strip():
                        st.warning("活动名称不能为空")

                    else:

                        _update_item(
                            day,
                            item["id"],
                            title=new_title.strip(),
                            icon=new_icon,
                            scene=new_scene,
                            time=new_time.strip(),
                            note=new_note.strip(),
                        )

                        st.success("已保存")
                        _rerun()

            c1, c2, c3 = st.columns(3)

            if c1.button(
                "⬆️ 上移",
                key=f"up_{item['id']}_{day}"
            ):
                _move_item(day, item["id"], -1)
                _rerun()

            if c2.button(
                "⬇️ 下移",
                key=f"down_{item['id']}_{day}"
            ):
                _move_item(day, item["id"], 1)
                _rerun()

            if c3.button(
                "🗑️ 删除",
                key=f"del_{item['id']}_{day}"
            ):
                _delete_item(day, item["id"])
                _rerun()


# ============================================================
# 八、变化预告
# ============================================================

def show_preview():

    st.subheader("🔮 变化预告")

    tomorrow = (
        date.today() + timedelta(days=1)
    ).isoformat()

    st.caption(f"明天：{tomorrow}")

    items = _load_items(tomorrow)

    if items:
        _show_cards(items)
    else:
        st.info(
            "明天还没有安排，可以先去「日程管理」添加。"
        )

    st.markdown("---")

    st.markdown("**📢 临时变化 / 提醒**")

    text = st.text_input(
        "例如：明天美术课改到下午",
        key="_sch_change_input",
    )

    if st.button(
        "➕ 记录变化",
        key="_sch_add_change"
    ):

        if text.strip():

            _load_changes(tomorrow).append(
                text.strip()
            )
            _persist_schedule()

            st.success("已记录")
            _rerun()

    changes = _load_changes(tomorrow)

    for idx, change in enumerate(changes):

        c1, c2 = st.columns([6, 1])

        c1.write(f"• {change}")

        if c2.button(
            "🗑️",
            key=f"del_change_{idx}"
        ):

            changes.pop(idx)
            _persist_schedule()
            _rerun()


# ============================================================
# 九、生活习惯
# ============================================================

def show_habits():

    st.subheader("🌱 生活习惯图卡")

    day = date.today().isoformat()

    habits = _load_habits(day)

    # 添加习惯
    with st.expander(
        "➕ 添加自定义习惯",
        expanded=False
    ):

        with st.form(
            "add_habit_form",
            clear_on_submit=True
        ):

            name = st.text_input("习惯名称（短句）")

            icon = _icon_picker(
                "图标来源",
                "add_habit_icon"
            )

            if st.form_submit_button("➕ 添加"):

                if name.strip():

                    _add_habit(
                        day,
                        name.strip(),
                        icon
                    )

                    st.success("已添加")
                    _rerun()

                else:
                    st.warning("请填写习惯名称")

    st.markdown(f"**共 {len(habits)} 个习惯**")

    if not habits:
        st.info("还没有习惯，可以添加一个。")
        return

    for start in range(0, len(habits), 3):

        cols = st.columns(3)

        for col, habit in zip(
            cols,
            habits[start:start + 3]
        ):

            with col:

                cls = (
                    "habit-card done"
                    if habit["done"]
                    else "habit-card"
                )

                st.markdown(
                    f'<div class="{cls}">'
                    + _icon_html(
                        habit["icon"],
                        "habit-icon",
                        "🌱"
                    )
                    + f'<div class="planet-title">'
                    f'{html.escape(habit["name"])}'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )

                checked = st.checkbox(
                    habit["name"],
                    value=habit["done"],
                    key=f"habit_{habit['id']}",
                )

                if checked != habit["done"]:

                    _update_habit(
                        day,
                        habit["id"],
                        done=checked
                    )

                    _rerun()

                with st.expander("✏️ 修改 / 删除"):

                    with st.form(
                        f"edit_habit_{habit['id']}"
                    ):

                        new_name = st.text_input(
                            "习惯名称",
                            value=habit["name"]
                        )

                        new_icon = _icon_picker(
                            "图标来源",
                            f"edit_habit_icon_{habit['id']}",
                            current=habit["icon"],
                        )

                        if st.form_submit_button("💾 保存"):

                            if new_name.strip():

                                _update_habit(
                                    day,
                                    habit["id"],
                                    name=new_name.strip(),
                                    icon=new_icon,
                                )

                                st.success("已保存")
                                _rerun()

                            else:
                                st.warning("习惯名称不能为空")

                    if st.button(
                        "🗑️ 删除这个习惯",
                        key=f"del_habit_{habit['id']}"
                    ):

                        _delete_habit(
                            day,
                            habit["id"]
                        )

                        _rerun()


# ============================================================
# 十、历史日程
# ============================================================

def show_history():

    st.subheader("📜 历史日程")

    today = date.today().isoformat()

    records = [
        (day, _load_items(day))
        for day, items in st.session_state["_sch_items"].items()
        if day < today and items
    ]

    records.sort(
        key=lambda x: x[0],
        reverse=True
    )

    if not records:
        st.info(
            "还没有历史记录，完成几天的日程后就会显示在这里。"
        )
        return

    for day, items in records:

        done = sum(
            1 for item in items
            if item["status"] == "done"
        )

        with st.expander(
            f"{day}　完成 {done}/{len(items)}"
        ):

            for item in items:

                scene_icon = SCENES.get(
                    item.get("scene"),
                    {}
                ).get("icon", "⭐")

                icon_label = (
                    "🖼️"
                    if _is_image_icon(item["icon"])
                    else (item["icon"] or "⭐")
                )

                st.write(
                    f"{icon_label} {item['title']}　"
                    f"{scene_icon}{item.get('scene', '其他')}　"
                    f"{STATUS_TEXT.get(item['status'], '')}"
                )


# ============================================================
# 十一、对外入口
# ============================================================

def show_schedule():

    _ensure_state()

    st.markdown(
        _CSS,
        unsafe_allow_html=True
    )

    st.title("🪐 生活星球")

    # 如果已经选择了某个场景，
    # 就直接显示场景详情，不再显示原来的标签页。
    selected_scene = st.session_state.get(
        "_sch_selected_scene",
        "全部"
    )

    if selected_scene in SCENES:

        show_scene_detail(selected_scene)

        return

    # 没有选择场景时，显示生活星球主页
    tabs = st.tabs([
        "🗺️ 场景地图",
        "📅 今日日程",
        "🛠️ 日程管理",
        "🔮 变化预告",
        "🌱 生活习惯",
        "📜 历史日程",
    ])

    with tabs[0]:
        show_scene_map()

    with tabs[1]:
        show_today()

    with tabs[2]:
        show_manage()

    with tabs[3]:
        show_preview()

    with tabs[4]:
        show_habits()

    with tabs[5]:
        show_history()
