import base64
import html
import json
from datetime import date, timedelta

import streamlit as st
import streamlit.components.v1 as components


# ---------------------------------------------------------------- 常量
ICON_CHOICES = [
    "⭐", "📚", "🎨", "⚽", "🍎", "🪥", "🧼", "🎒",
    "🌙", "🎵", "🧩", "🚀", "🐻", "🌱", "🛏️", "🍼",
]
DEFAULT_HABITS = [("🪥", "刷牙"), ("🧼", "洗漱"), ("🎒", "整理书包")]
STATUS_TEXT = {"todo": "⬜ 待完成", "done": "✅ 已完成"}

_CSS = """
<style>
  .planet-grid { display:flex; flex-direction:column; gap:10px; margin:8px 0 16px; }
  .planet-card {
    display:flex; align-items:center; gap:14px;
    background:linear-gradient(135deg,#fdf7ff,#eef4ff);
    border:1px solid #e2d8ff; border-radius:16px; padding:12px 16px;
    box-shadow:0 3px 10px rgba(110,80,190,.08);
  }
  .planet-card.done {
    background:linear-gradient(135deg,#f3fff7,#eafaf0);
    border-color:#bfe6cd; opacity:.82;
  }
  .planet-icon { font-size:32px; line-height:1; min-width:42px; text-align:center; }
  .planet-title { font-weight:700; font-size:16px; color:#3b2f63; }
  .planet-sub { font-size:12px; color:#7a7196; margin-top:2px; }
  .planet-status { margin-left:auto; font-size:12px; font-weight:600; color:#5f3fb0; white-space:nowrap; }
  .planet-card.done .planet-status { color:#2e8b57; }
  .habit-card {
    text-align:center; background:linear-gradient(160deg,#fffaf2,#fff2e2);
    border:1px solid #ffe0b8; border-radius:18px; padding:16px 8px;
  }
  .habit-card.done {
    background:linear-gradient(160deg,#f3fff7,#eafaf0);
    border-color:#bfe6cd;
  }
  .habit-icon { font-size:38px; }
  .icon-img { width:40px; height:40px; border-radius:10px; object-fit:cover; vertical-align:middle; }
  .icon-img.habit { width:46px; height:46px; }
  .voice-btn {
    border:none; background:#efe8ff; color:#5f3fb0; border-radius:10px;
    padding:5px 11px; cursor:pointer; font-size:13px; font-weight:600;
  }
</style>
"""


# ---------------------------------------------------------------- 数据层
# 说明：以后接数据库时，只需替换这一层的函数实现，下面的页面函数保持不变。
def _ensure_state():
    """初始化内存存储（只在首次运行时执行）。"""
    st.session_state.setdefault("_sch_items", {})    # {日期: [图卡, ...]}
    st.session_state.setdefault("_sch_habits", {})   # {日期: [习惯, ...]}
    st.session_state.setdefault("_sch_changes", {})  # {日期: [变化说明, ...]}
    st.session_state.setdefault("_sch_next_id", 1)
    st.session_state.setdefault("_sch_habit_next_id", 1)
    st.session_state.setdefault("_sch_habits_inited", set())  # 已初始化默认习惯的日期


def _load_items(day):
    """读取某天的日程，按设定顺序返回。"""
    items = st.session_state["_sch_items"].get(day, [])
    return sorted(items, key=lambda x: x["order"])


def _add_item(day, title, icon, start_time, note):
    items = st.session_state["_sch_items"].setdefault(day, [])
    items.append({
        "id": st.session_state["_sch_next_id"],
        "title": title,
        "icon": icon,
        "time": start_time,
        "note": note,
        "order": len(items),
        "status": "todo",
    })
    st.session_state["_sch_next_id"] += 1


def _update_item(day, item_id, **fields):
    for item in st.session_state["_sch_items"].get(day, []):
        if item["id"] == item_id:
            item.update(fields)
            return


def _delete_item(day, item_id):
    items = st.session_state["_sch_items"].get(day, [])
    st.session_state["_sch_items"][day] = [i for i in items if i["id"] != item_id]


def _move_item(day, item_id, delta):
    """与相邻图卡交换顺序：delta=-1 上移，+1 下移。"""
    items = _load_items(day)
    idx = next((i for i, it in enumerate(items) if it["id"] == item_id), -1)
    j = idx + delta
    if idx < 0 or j < 0 or j >= len(items):
        return
    items[idx]["order"], items[j]["order"] = items[j]["order"], items[idx]["order"]


def _load_habits(day):
    """读取某天的习惯列表；第一次访问该日期时放入三条默认习惯。"""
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


def _update_habit(day, habit_id, **fields):
    for habit in st.session_state["_sch_habits"].get(day, []):
        if habit["id"] == habit_id:
            habit.update(fields)
            return


def _delete_habit(day, habit_id):
    habits = st.session_state["_sch_habits"].get(day, [])
    st.session_state["_sch_habits"][day] = [h for h in habits if h["id"] != habit_id]


def _load_changes(day):
    return st.session_state["_sch_changes"].setdefault(day, [])


# ---------------------------------------------------------------- 小工具
def _rerun():
    """兼容不同版本的 Streamlit。"""
    try:
        st.rerun()
    except AttributeError:
        st.experimental_rerun()


def _card_html(item):
    """3.2 图卡展示：用图标 + 短句代替大段文字。"""
    done = item["status"] == "done"
    cls = "planet-card done" if done else "planet-card"
    sub = item.get("time") or "随时"
    if item.get("note"):
        sub += " · " + item["note"]
    return (
        f'<div class="{cls}">'
        + _icon_html(item["icon"], "planet-icon")
        + f'<div><div class="planet-title">{html.escape(item["title"])}</div>'
        f'<div class="planet-sub">{html.escape(sub)}</div></div>'
        f'<div class="planet-status">{STATUS_TEXT.get(item["status"], "")}</div>'
        f'</div>'
    )


def _speak_button(text, label="🔊 语音"):
    """3.7 语音提示（选做）：朗读活动名称和相关说明，无需额外安装库。

    注意：不能用 st.markdown 插 <button onclick>，Streamlit 会过滤掉内联事件。
    这里用 components.html 在 iframe 里执行真正的 JS。
    """
    # 用 json.dumps 安全地把中文文本嵌入 JS 字符串，避免引号/换行破坏脚本
    safe_text = json.dumps(text, ensure_ascii=False)
    btn_html = f"""
    <div style="font-family: inherit;">
      <button onclick="speakNow()" style="border:none;background:#efe8ff;color:#5f3fb0;
        border-radius:10px;padding:6px 12px;cursor:pointer;font-size:13px;font-weight:600;">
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


def _is_image_icon(icon):
    """判断图标值是不是图片（base64 data URL）。"""
    return isinstance(icon, str) and icon.startswith("data:image/")


def _icon_html(icon, css_class="planet-icon", default="⭐"):
    """把图标值变成 HTML：图片用 <img>，其余按 emoji/文字渲染。"""
    value = icon or default
    if _is_image_icon(value):
        # data URL 来自本地上传，src 里不含引号，直接用
        return f'<img class="{css_class} icon-img" src="{value}" alt="图标">'
    return f'<div class="{css_class}">{html.escape(value)}</div>'


def _icon_picker(label, key, current=None):
    """图标选择器：预设 emoji + 自定义输入 + 上传图片，返回图标字符串。

    三个控件同时可用，按优先级取值：上传图片 > 自定义文字 > 预设图标。
    把自定义和上传收在 expander 里，界面清爽，且不需要切换模式触发重绘。

    返回值约定：
      - 文字/emoji：直接存字符串
      - 图片：存 'data:image/...;base64,...'，_icon_html 会自动渲染成 <img>
    """
    current = current or "⭐"

    # 预设下拉：编辑时尽量回显原来的图标
    idx = ICON_CHOICES.index(current) if current in ICON_CHOICES else 0
    preset = st.selectbox(f"{label}（预设）", ICON_CHOICES, index=idx, key=f"{key}_sel")

    # 自定义文字：编辑时若原值是自定义文字，回显出来
    custom_default = (
        current if (not _is_image_icon(current) and current not in ICON_CHOICES) else ""
    )

    with st.expander("🎨 自定义图标（输入 emoji 或上传图片，可选）", expanded=False):
        custom = st.text_input(
            "输入任意 emoji 或短文字（最多 8 个字）",
            value=custom_default, max_chars=8, key=f"{key}_txt",
        )
        uploaded = st.file_uploader(
            "或上传一张图片（PNG/JPG/GIF/WEBP，建议小于 1MB）",
            type=["png", "jpg", "jpeg", "gif", "webp"],
            key=f"{key}_file",
        )

    # 优先级 1：本次上传了图片
    if uploaded is not None:
        if uploaded.size > 1024 * 1024:
            st.warning("图片超过 1MB，请换一张小一点的")
        else:
            mime = uploaded.type or "image/png"
            b64 = base64.b64encode(uploaded.getvalue()).decode("ascii")
            return f"data:{mime};base64,{b64}"

    # 优先级 2：输入了自定义文字
    if custom and custom.strip():
        return custom.strip()

    # 优先级 3：编辑时保留原有图片；否则用预设
    if _is_image_icon(current):
        return current
    return preset


def _show_cards(items):
    """统一的图卡列表渲染。"""
    st.markdown('<div class="planet-grid">', unsafe_allow_html=True)
    for item in items:
        st.markdown(_card_html(item), unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- 页面函数
def show_today():
    """3.1 今日日程 / 3.2 图卡展示 / 3.5 完成反馈 / 3.7 语音提示"""
    st.subheader("📅 今日日程")
    day = st.date_input("选择日期", value=date.today(), key="_sch_today_day").isoformat()
    items = _load_items(day)

    if not items:
        st.info("这一天还没有安排，去「日程管理」添加第一条吧 ✨")
        return

    done = sum(1 for i in items if i["status"] == "done")
    st.progress(done / len(items))
    st.caption(f"完成进度：{done} / {len(items)}")

    # 3.7 语音提示：一键朗读当天全部日程
    all_text = "今天的安排是：" + "。".join(
        f"{i['title']}，{i.get('time') or '时间待定'}，{i.get('note') or ''}"
        for i in items
    )
    _speak_button(all_text, label="🔊 朗读全部日程")

    st.markdown('<div class="planet-grid">', unsafe_allow_html=True)
    for item in items:
        st.markdown(_card_html(item), unsafe_allow_html=True)
        b1, b2 = st.columns([1, 1])
        with b1:
            label = "↩️ 撤销完成" if item["status"] == "done" else "✅ 标记完成"
            if st.button(label, key=f"done_{item['id']}"):
                new_status = "todo" if item["status"] == "done" else "done"
                _update_item(day, item["id"], status=new_status)
                _rerun()
        with b2:
            _speak_button(item["title"] + "。" + (item.get("note") or ""))
    st.markdown("</div>", unsafe_allow_html=True)


def show_manage():
    """3.3 日程添加 / 3.4 日程修改（含排序、删除）"""
    st.subheader("🛠️ 日程管理")
    day = st.date_input("管理哪一天", value=date.today(), key="_sch_manage_day").isoformat()

    with st.expander("➕ 添加新图卡", expanded=False):
        with st.form("add_schedule_form", clear_on_submit=True):
            title = st.text_input("活动名称（短句）")
            icon = _icon_picker("图标来源", "add_schedule_icon")
            start_time = st.text_input("时间（如 09:00，可留空）")
            note = st.text_input("短句说明（可留空）")
            if st.form_submit_button("➕ 添加") and title.strip():
                _add_item(day, title.strip(), icon, start_time.strip(), note.strip())
                st.success("已添加")
                _rerun()

    items = _load_items(day)
    st.markdown(f"**共 {len(items)} 项安排**")
    for item in items:
        icon_label = "🖼️" if _is_image_icon(item["icon"]) else (item["icon"] or "⭐")
        with st.expander(f"{icon_label} {item['title']}　{STATUS_TEXT.get(item['status'], '')}"):
            with st.form(f"edit_{item['id']}"):
                new_title = st.text_input("活动名称", value=item["title"])
                new_icon = _icon_picker(
                    "图标来源", f"edit_schedule_icon_{item['id']}", current=item["icon"]
                )
                new_time = st.text_input("时间", value=item.get("time") or "")
                new_note = st.text_input("说明", value=item.get("note") or "")
                if st.form_submit_button("💾 保存"):
                    _update_item(
                        day, item["id"], title=new_title.strip(), icon=new_icon,
                        time=new_time.strip(), note=new_note.strip(),
                    )
                    st.success("已保存")
                    _rerun()

            c1, c2, c3 = st.columns(3)
            if c1.button("⬆️ 上移", key=f"up_{item['id']}"):
                _move_item(day, item["id"], -1)
                _rerun()
            if c2.button("⬇️ 下移", key=f"down_{item['id']}"):
                _move_item(day, item["id"], 1)
                _rerun()
            if c3.button("🗑️ 删除", key=f"del_{item['id']}"):
                _delete_item(day, item["id"])
                _rerun()


def show_preview():
    """3.6 变化预告：展示第二天的安排 + 临时变化提醒"""
    st.subheader("🔮 变化预告")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    st.caption(f"明天：{tomorrow}")

    items = _load_items(tomorrow)
    if items:
        _show_cards(items)
    else:
        st.info("明天还没有安排，可以先去「日程管理」添加。")

    st.markdown("---")
    st.markdown("**📢 临时变化 / 提醒**")
    text = st.text_input("例如：明天美术课改到下午", key="_sch_change_input")
    if st.button("➕ 记录变化", key="_sch_add_change") and text.strip():
        _load_changes(tomorrow).append(text.strip())
        st.success("已记录")
        _rerun()

    changes = _load_changes(tomorrow)
    for idx, change in enumerate(changes):
        c1, c2 = st.columns([6, 1])
        c1.markdown(f"• {html.escape(change)}")
        if c2.button("🗑️", key=f"del_change_{idx}"):
            changes.pop(idx)
            _rerun()


def show_habits():
    """3.8 生活习惯：默认三条 + 可自定义添加 / 改名换图标 / 删除 / 打卡"""
    st.subheader("🌱 生活习惯图卡")
    day = date.today().isoformat()
    habits = _load_habits(day)

    # 自定义添加
    with st.expander("➕ 添加自定义习惯", expanded=False):
        with st.form("add_habit_form", clear_on_submit=True):
            name = st.text_input("习惯名称（短句）")
            icon = _icon_picker("图标来源", "add_habit_icon")
            if st.form_submit_button("➕ 添加") and name.strip():
                _add_habit(day, name.strip(), icon)
                st.success("已添加")
                _rerun()

    st.markdown(f"**共 {len(habits)} 个习惯**")
    if not habits:
        st.info("还没有习惯，点上面的「添加自定义习惯」建一个吧 ✨")
        return

    # 每行三张图卡
    for start in range(0, len(habits), 3):
        cols = st.columns(3)
        for col, habit in zip(cols, habits[start:start + 3]):
            with col:
                cls = "habit-card done" if habit["done"] else "habit-card"
                st.markdown(
                    f'<div class="{cls}">'
                    + _icon_html(habit["icon"], "habit-icon", "🌱")
                    + f'<div class="planet-title">{html.escape(habit["name"])}</div></div>',
                    unsafe_allow_html=True,
                )
                checked = st.checkbox(
                    habit["name"], value=habit["done"], key=f"habit_{habit['id']}"
                )
                if checked != habit["done"]:
                    _update_habit(day, habit["id"], done=checked)
                    _rerun()

                with st.expander("✏️ 修改 / 删除"):
                    with st.form(f"edit_habit_{habit['id']}"):
                        new_name = st.text_input("习惯名称", value=habit["name"])
                        new_icon = _icon_picker(
                            "图标来源", f"edit_habit_icon_{habit['id']}",
                            current=habit["icon"],
                        )
                        if st.form_submit_button("💾 保存"):
                            _update_habit(
                                day, habit["id"], name=new_name.strip(), icon=new_icon
                            )
                            st.success("已保存")
                            _rerun()
                    if st.button("🗑️ 删除这个习惯", key=f"del_habit_{habit['id']}"):
                        _delete_habit(day, habit["id"])
                        _rerun()


def show_history():
    """3.9 历史日程（选做）：查看之前的日程和完成情况"""
    st.subheader("📜 历史日程")
    today = date.today().isoformat()
    records = [
        (day, _load_items(day))
        for day, items in st.session_state["_sch_items"].items()
        if day < today and items
    ]
    records.sort(key=lambda x: x[0], reverse=True)

    if not records:
        st.info("还没有历史记录，完成几天的日程后就会显示在这里。")
        return

    for day, items in records:
        done = sum(1 for i in items if i["status"] == "done")
        with st.expander(f"{day}　完成 {done}/{len(items)}"):
            for item in items:
                icon_label = "🖼️" if _is_image_icon(item["icon"]) else (item["icon"] or "⭐")
                st.markdown(
                    f"- {icon_label} {item['title']}　{STATUS_TEXT.get(item['status'], '')}"
                )


# ---------------------------------------------------------------- 对外入口
def show_schedule():
    """生活星球页面的统一入口，主程序调用这个函数即可。"""
    _ensure_state()
    st.markdown(_CSS, unsafe_allow_html=True)
    st.title("🪐 生活星球")

    tabs = st.tabs([
        "📅 今日日程",
        "🛠️ 日程管理",
        "🔮 变化预告",
        "🌱 生活习惯",
        "📜 历史日程",
    ])
    with tabs[0]:
        show_today()
    with tabs[1]:
        show_manage()
    with tabs[2]:
        show_preview()
    with tabs[3]:
        show_habits()
    with tabs[4]:
        show_history()

