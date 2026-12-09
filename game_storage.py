"""沈研：游戏记录存储。仅使用标准库，可由数据库负责人替换此层。"""

import csv
import io
import json
import os
import sqlite3
from pathlib import Path

from user_store import ensure_column

GAME_NAMES = {"cube": "魔方探索", "color": "颜色分类", "shape": "图形配对",
              "memory": "记忆翻牌", "tidy": "物品归位"}
STATUS_NAMES = {"playing": "进行中／未结束", "paused": "已暂停", "completed": "已完成", "exited": "已退出"}


def database_path():
    return Path(os.environ.get("STARTRACK_DB_PATH", Path(__file__).parent / "data" / "startrack.sqlite3"))


def connect(path=None):
    path = Path(path) if path is not None else database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS game_records (
        id TEXT PRIMARY KEY, player_id TEXT NOT NULL, game TEXT NOT NULL,
        difficulty TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, duration_seconds REAL NOT NULL,
        moves INTEGER NOT NULL, mistakes INTEGER NOT NULL, hints INTEGER NOT NULL,
        assisted_steps INTEGER NOT NULL, details_json TEXT NOT NULL,
        user_id TEXT NOT NULL DEFAULT ''
    )""")
    ensure_column(conn, "game_records", "user_id", "TEXT NOT NULL DEFAULT ''")
    conn.execute("UPDATE game_records SET user_id = player_id WHERE user_id = '' OR user_id IS NULL")
    conn.commit()
    return conn


def save_run(run, player_id, path=None, user_id=None):
    """按局号更新而非追加；组件重跑或重发不会重复记录。"""
    if run.get("game") not in GAME_NAMES or run.get("status") not in STATUS_NAMES:
        raise ValueError("未知的游戏或记录状态")
    duration = float(run.get("active_ms", 0)) / 1000
    if not 0 <= duration <= 365 * 86400:
        raise ValueError("游戏时间不合法")
    counts = [int(run.get(k, 0)) for k in ("moves", "mistakes", "hints", "assisted_steps")]
    if any(v < 0 for v in counts):
        raise ValueError("游戏次数不能小于零")
    details = json.dumps({"hint_level": run.get("hint_level", 0),
                          "exit_reason": run.get("exit_reason", ""),
                          "progress": run.get("progress", 0),
                          "total": run.get("total", 0),
                          "mode": run.get("mode", "classic")}, ensure_ascii=False)
    owner = user_id or player_id
    conn = connect(path)
    try:
        with conn:
            conn.execute("""INSERT INTO game_records
                (id, player_id, game, difficulty, status, started_at, updated_at,
                 duration_seconds, moves, mistakes, hints, assisted_steps, details_json, user_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                status=excluded.status, updated_at=excluded.updated_at,
                duration_seconds=excluded.duration_seconds, moves=excluded.moves,
                mistakes=excluded.mistakes, hints=excluded.hints,
                assisted_steps=excluded.assisted_steps, details_json=excluded.details_json,
                user_id=excluded.user_id
                WHERE game_records.player_id=excluded.player_id
                  AND game_records.status NOT IN ('completed','exited')""",
                         (run["id"], player_id, run["game"], run["difficulty"], run["status"],
                          run["started_at"], run["updated_at"], round(duration, 2), *counts, details, owner))
        _mirror_to_cloud(run, player_id, owner, duration, counts, details)
    finally:
        conn.close()


def _mirror_to_cloud(run, player_id, owner, duration, counts, details):
    """把游戏记录镜像到 Supabase；未配置或失败时静默跳过，不影响本地保存。"""
    try:
        import database
        if database.is_configured():
            database.upsert_game_record({
                "id": run["id"], "player_id": player_id, "game": run["game"],
                "difficulty": run["difficulty"], "status": run["status"],
                "started_at": run["started_at"], "updated_at": run["updated_at"],
                "duration_seconds": round(duration, 2),
                "moves": counts[0], "mistakes": counts[1],
                "hints": counts[2], "assisted_steps": counts[3],
                "details_json": details, "user_id": owner,
            })
    except Exception:
        pass


def list_records(path=None, limit=200, user_id=None):
    conn = connect(path)
    try:
        if user_id:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM game_records WHERE user_id = ? ORDER BY started_at DESC LIMIT ?",
                (user_id, limit))]
        return [dict(row) for row in conn.execute(
            "SELECT * FROM game_records ORDER BY started_at DESC LIMIT ?", (limit,))]
    finally:
        conn.close()


def export_csv(records):
    """UTF-8 BOM 便于中文 Windows Excel 打开。"""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["局号", "匿名会话", "游戏", "难度", "状态", "开始时间(UTC)", "有效时长(秒)",
                     "操作次数", "不匹配次数", "提示次数", "演示步数"])
    for row in records:
        writer.writerow([row["id"], row["player_id"], GAME_NAMES[row["game"]], row["difficulty"],
                         STATUS_NAMES[row["status"]], row["started_at"], row["duration_seconds"],
                         row["moves"], row["mistakes"], row["hints"], row["assisted_steps"]])
    return output.getvalue().encode("utf-8-sig")

