"""兴趣探索模块：show_game() 供主程序调用，浏览器交互与 SQLite 分层。"""

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import sqlite3

import streamlit as st
import streamlit.components.v1 as components

from game_storage import GAME_NAMES, STATUS_NAMES, export_csv, list_records, save_run

_component = components.declare_component(
    "startrack_games", path=str(Path(__file__).parent / "game_frontend"))
_STATE = "shenyan_games_state"


def _save_state(state):
    player = st.session_state.setdefault("shenyan_player_id", str(uuid4()))
    for run in state.get("history", []):
        save_run(run, player)
    if state.get("current"):
        save_run(state["current"], player)


def leave_game():
    """离开主导航时结束当前局，避免把离页时间计入游戏。"""
    state = st.session_state.get(_STATE)
    if not state or not state.get("current"):
        return
    run = state["current"]
    if run["status"] not in ("playing", "paused"):
        return
    state = deepcopy(state)
    state["revision"] = state.get("revision", 0) + 1
    run = state["current"]
    now = datetime.now(timezone.utc)
    # 浏览器每十秒同步一次；只补记最后一个同步点之后的前台游戏时间。
    if run["status"] == "playing":
        updated = datetime.fromisoformat(run["updated_at"].replace("Z", "+00:00"))
        run["active_ms"] += max(0, min(10000, (now - updated).total_seconds() * 1000))
    run.update(status="exited", exit_reason="切换主导航", updated_at=now.isoformat())
    st.session_state[_STATE] = state
    try:
        _save_state(state)
    except (OSError, sqlite3.Error, ValueError):
        st.warning("本次记录暂未写入磁盘。回到兴趣探索后会再次尝试保存。")


def _go_to_emotion():
    """完成游戏后跳到心情星球：page 是侧边栏 radio 的 widget key，
    只能在 on_click 回调里赋值（回调先于控件创建执行）。"""
    st.session_state["game_completed_guidance"] = False
    st.session_state["page"] = "心情星球"


def show_game():
    st.subheader("🪐 兴趣探索")
    st.caption("魔方互动与小游戏｜按照自己的节奏探索，随时可以暂停或结束。")
    state = st.session_state.setdefault(_STATE, {"version": 1, "current": None, "history": []})
    preferred = st.session_state.pop("selected_game", "")
    value = _component(saved_state=state, preferred=preferred, key="shenyan_games", default=None)
    if isinstance(value, dict) and value.get("version") == 1:
        if value.get("revision", 0) > state.get("revision", 0):
            old_current = state.get("current") or {}
            new_current = value.get("current") or {}
            # 检测是否刚刚完成一局游戏
            if (
                new_current.get("status") == "completed"
                and old_current.get("status") != "completed"
            ):
                st.session_state["game_completed_guidance"] = True
            st.session_state[_STATE] = value
            st.rerun()
    # ========================================================
    # 游戏完成后的跨模块引导
    # ========================================================
    if st.session_state.get("game_completed_guidance", False):
        with st.container(border=True):
            st.markdown("### 本次探索完成！")
            st.write(
                "你已经完成了一次游戏探索。"
                "还可以继续体验其他游戏，或者去其他星球看看。"
            )
            col1, col2 = st.columns(2)
            with col1:
                if st.button(
                    "继续留在兴趣探索",
                    use_container_width=True,
                    key="game_continue_exploring"
                ):
                    st.session_state["game_completed_guidance"] = False
                    st.rerun()
            with col2:
                st.button(
                    "去心情星球看看",
                    type="primary",
                    use_container_width=True,
                    key="game_to_emotion",
                    on_click=_go_to_emotion
                )
    try:
        _save_state(state)
        records = list_records()
    except (OSError, sqlite3.Error, ValueError) as exc:
        st.warning(f"游戏可以继续，但记录暂时无法保存：{exc}")
        return
    played = set(st.session_state.get("played_games", []))
    for run in state.get("history", []) + ([state["current"]] if state.get("current") else []):
        if run["status"] == "completed":
            played.add(GAME_NAMES[run["game"]])
    st.session_state["played_games"] = sorted(played)
    with st.expander("📋 查看与导出游戏记录"):
        st.caption("展示本机最近 200 局匿名演示记录。时长不包含暂停和切到后台的时间。")
        st.caption("直接关闭或刷新浏览器时，最近一局可能保留为“进行中／未结束”；这不代表已完成。")
        if not records:
            st.info("开始一局游戏后，这里会显示记录。")
        else:
            st.dataframe([{
                "游戏": GAME_NAMES[r["game"]], "难度": r["difficulty"],
                "状态": STATUS_NAMES[r["status"]], "有效时长（秒）": r["duration_seconds"],
                "操作次数": r["moves"], "不匹配次数": r["mistakes"],
                "提示次数": r["hints"], "演示步数": r["assisted_steps"],
                "开始时间（UTC）": r["started_at"],
            } for r in records], use_container_width=True, hide_index=True)
            st.download_button("下载游戏记录 CSV", export_csv(records),
                               "星轨嘉年华_游戏记录.csv", "text/csv", key="games_csv")
