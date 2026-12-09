"""星轨嘉年华 · 用户账户与数据持久化层。

默认写入项目内 SQLite（data/startrack.sqlite3），无需联网即可使用。
如果配置了 Supabase，则通过 database.py 做尽力而为的云端镜像；
云端不可用时本地数据仍然完整保存。
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

GENDERS = ("女生", "男生", "其他", "不想说")
DEFAULT_INTERESTS = (
    "魔方", "空间", "逻辑", "颜色", "分类", "图形", "观察", "记忆", "生活",
    "音乐", "绘画", "阅读", "运动", "手工", "自然", "动物", "讲故事",
)
GUEST_ID = "guest_local"


def database_path():
    return Path(os.environ.get("STARTRACK_DB_PATH", Path(__file__).parent / "data" / "startrack.sqlite3"))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def _verify_password(password, stored):
    try:
        algorithm, salt, digest = (stored or "").split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def _column_exists(conn, table, column):
    return any(row[1] == column for row in conn.execute(f"PRAGMA table_info({table})"))


def ensure_column(conn, table, column, declaration):
    """给旧数据库补列，重复调用安全；表还不存在时留给建表语句处理。"""
    tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    if table not in tables or _column_exists(conn, table, column):
        return
    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def connect(path=None):
    destination = Path(path) if path is not None else database_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(destination, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL DEFAULT '',
            nickname TEXT NOT NULL,
            gender TEXT NOT NULL DEFAULT '不想说',
            age INTEGER,
            interests TEXT NOT NULL DEFAULT '[]',
            self_intro TEXT NOT NULL DEFAULT '',
            avatar TEXT NOT NULL DEFAULT '🌟',
            is_guest INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_login_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS user_state (
            user_id TEXT NOT NULL,
            key TEXT NOT NULL,
            value_json TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (user_id, key)
        );
        CREATE TABLE IF NOT EXISTS life_changes (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            day TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS scene_activities (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            scene TEXT NOT NULL,
            title TEXT NOT NULL,
            icon TEXT NOT NULL DEFAULT '⭐',
            steps_json TEXT NOT NULL DEFAULT '[]',
            is_custom INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS simulation_records (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            persona TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_user_state_user ON user_state(user_id);
        CREATE INDEX IF NOT EXISTS idx_life_changes_user_day ON life_changes(user_id, day);
        CREATE INDEX IF NOT EXISTS idx_scene_activities_user_scene ON scene_activities(user_id, scene);
        CREATE INDEX IF NOT EXISTS idx_simulation_records_user ON simulation_records(user_id, created_at);
    """)
    # 兼容旧版本：让游戏/心情记录也能归属到具体用户。
    ensure_column(conn, "game_records", "user_id", "TEXT NOT NULL DEFAULT ''")
    ensure_column(conn, "emotion_records", "user_id", "TEXT NOT NULL DEFAULT ''")
    conn.commit()
    return conn


def _row_to_user(row):
    if row is None:
        return None
    user = dict(row)
    user["is_guest"] = bool(user.get("is_guest"))
    try:
        user["interests"] = json.loads(user.get("interests") or "[]")
    except (TypeError, ValueError):
        user["interests"] = []
    return user


def _cloud_call(name, *args):
    """云端镜像失败不影响本地使用。"""
    try:
        import database
        if database.is_configured():
            getattr(database, name)(*args)
    except Exception:
        pass


def get_user(user_id, path=None):
    with closing(connect(path)) as conn:
        return _row_to_user(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())


def get_user_by_username(username, path=None):
    with closing(connect(path)) as conn:
        return _row_to_user(conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone())


def list_users(path=None):
    with closing(connect(path)) as conn:
        return [_row_to_user(row) for row in conn.execute("SELECT * FROM users ORDER BY created_at")]


def register(username, password, nickname, gender="不想说", age=None,
             interests=None, self_intro="", avatar="🌟", path=None):
    """注册新用户；用户名唯一。返回用户字典，失败时抛出 ValueError。"""
    username = (username or "").strip()
    nickname = (nickname or "").strip()
    if len(username) < 3 or len(username) > 20:
        raise ValueError("账号需要 3 到 20 个字符。")
    if not nickname or len(nickname) > 30:
        raise ValueError("请填写昵称（不超过 30 个字）。")
    if len(password or "") < 6:
        raise ValueError("密码至少需要 6 个字符。")
    if gender not in GENDERS:
        raise ValueError("请选择性别。")
    if age is not None:
        try:
            age = int(age)
        except (TypeError, ValueError):
            raise ValueError("年龄请填写数字。")
        if not 3 <= age <= 120:
            raise ValueError("年龄请填写 3 到 120 之间。")
    interests = list(dict.fromkeys(str(item).strip() for item in (interests or []) if str(item).strip()))
    user = {
        "id": "u_" + secrets.token_hex(8),
        "username": username,
        "password_hash": _hash_password(password),
        "nickname": nickname,
        "gender": gender,
        "age": age,
        "interests": json.dumps(interests, ensure_ascii=False),
        "self_intro": (self_intro or "").strip(),
        "avatar": (avatar or "🌟").strip() or "🌟",
        "is_guest": 0,
        "created_at": _now(),
        "updated_at": _now(),
        "last_login_at": _now(),
    }
    columns = ",".join(user)
    placeholders = ",".join("?" for _ in user)
    try:
        with closing(connect(path)) as conn, conn:
            conn.execute(f"INSERT INTO users ({columns}) VALUES ({placeholders})", tuple(user.values()))
    except sqlite3.IntegrityError:
        raise ValueError("这个账号已经被注册了，请换一个账号或登录。")
    result = _row_to_user(user)
    result["interests"] = interests
    _cloud_call("upsert_user_profile", result)
    return result


def login(username, password, path=None):
    user = get_user_by_username((username or "").strip(), path)
    if user is None or user["is_guest"] or not _verify_password(password, user["password_hash"]):
        raise ValueError("账号或密码不正确。")
    with closing(connect(path)) as conn, conn:
        conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (_now(), user["id"]))
    user["last_login_at"] = _now()
    _cloud_call("upsert_user_profile", user)
    return user


def ensure_guest(path=None):
    """本机游客：不注册也能使用，数据仍会按固定 ID 持久保存。"""
    existing = get_user(GUEST_ID, path)
    if existing:
        return existing
    now = _now()
    user = {
        "id": GUEST_ID,
        "username": "游客_本机",
        "password_hash": "",
        "nickname": "游客",
        "gender": "不想说",
        "age": None,
        "interests": "[]",
        "self_intro": "",
        "avatar": "🌙",
        "is_guest": 1,
        "created_at": now,
        "updated_at": now,
        "last_login_at": now,
    }
    columns = ",".join(user)
    placeholders = ",".join("?" for _ in user)
    with closing(connect(path)) as conn, conn:
        conn.execute(f"INSERT OR IGNORE INTO users ({columns}) VALUES ({placeholders})", tuple(user.values()))
    return get_user(GUEST_ID, path)


def update_profile(user_id, nickname, gender, age, interests, self_intro, avatar="🌟", path=None):
    """更新基本资料；所有字段都保存，不做裁剪。"""
    nickname = (nickname or "").strip()
    if not nickname:
        raise ValueError("昵称不能为空。")
    if gender not in GENDERS:
        raise ValueError("请选择性别。")
    if age not in (None, ""):
        try:
            age = int(age)
        except (TypeError, ValueError):
            raise ValueError("年龄请填写数字。")
        if not 3 <= age <= 120:
            raise ValueError("年龄请填写 3 到 120 之间。")
    else:
        age = None
    interests = list(dict.fromkeys(str(item).strip() for item in (interests or []) if str(item).strip()))
    with closing(connect(path)) as conn, conn:
        conn.execute("""UPDATE users SET nickname=?, gender=?, age=?, interests=?, self_intro=?,
                       avatar=?, updated_at=? WHERE id=?""",
                     (nickname, gender, age, json.dumps(interests, ensure_ascii=False),
                      (self_intro or "").strip(), (avatar or "🌟").strip() or "🌟", _now(), user_id))
    user = get_user(user_id, path)
    _cloud_call("upsert_user_profile", user)
    return user


def save_state(user_id, key, value, path=None):
    """保存任意模块的可填写内容（兴趣、日程、测试记录等）。"""
    with closing(connect(path)) as conn, conn:
        conn.execute("""INSERT INTO user_state (user_id, key, value_json, updated_at)
                       VALUES (?,?,?,?) ON CONFLICT(user_id, key) DO UPDATE SET
                       value_json=excluded.value_json, updated_at=excluded.updated_at""",
                     (user_id, key, json.dumps(value, ensure_ascii=False), _now()))
    _cloud_call("save_user_state", user_id, key, value)


def load_state(user_id, key, default=None, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT value_json FROM user_state WHERE user_id=? AND key=?",
                           (user_id, key)).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row["value_json"])
    except (TypeError, ValueError):
        return default


def load_all_state(user_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT key, value_json FROM user_state WHERE user_id=?", (user_id,)).fetchall()
    result = {}
    for row in rows:
        try:
            result[row["key"]] = json.loads(row["value_json"])
        except (TypeError, ValueError):
            continue
    return result


def _remember_file(path=None):
    return database_path().parent / ".login.json" if path is None else Path(path).parent / ".login.json"


def remember(user_id, path=None):
    target = _remember_file(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"user_id": user_id}), encoding="utf-8")


def forget(path=None):
    target = _remember_file(path)
    if target.exists():
        target.unlink(missing_ok=True)


def restore(path=None):
    """读取上次保持登录的用户；用户已不存在时自动回退。"""
    target = _remember_file(path)
    if not target.exists():
        return None
    try:
        user_id = json.loads(target.read_text(encoding="utf-8")).get("user_id")
    except (OSError, TypeError, ValueError):
        return None
    user = get_user(user_id, path)
    if user is None:
        forget(path)
        return None
    return user
