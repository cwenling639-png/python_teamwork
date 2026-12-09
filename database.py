import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# 测试阶段默认用户；登录功能接入后使用真实用户 ID。
DEFAULT_USER = os.getenv("APP_USER_ID", "local_test_user")

_supabase = None
_checked = False


def _client():
    global _supabase, _checked
    if _checked:
        return _supabase
    _checked = True
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    try:
        from supabase import create_client
        _supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception:
        _supabase = None
    return _supabase


def is_configured():
    return _client() is not None


# ========== 用户资料接口 ==========
def upsert_user_profile(user):
    """注册、登录、修改资料时同步；密码哈希只保存在本地，不上传云端。"""
    client = _client()
    if client is None:
        return None
    data = {
        "id": user["id"], "username": user["username"], "nickname": user["nickname"],
        "gender": user["gender"], "age": user.get("age"), "interests": user.get("interests", []),
        "self_intro": user.get("self_intro", ""), "avatar": user.get("avatar", "🌟"),
        "updated_at": user.get("updated_at") or user.get("created_at"),
    }
    return client.table("users").upsert(data).execute()


def get_user_profile(user_id):
    client = _client()
    if client is None:
        return None
    return client.table("users").select("*").eq("id", user_id).execute()


def save_user_state(user_id, key, value):
    """任意可填写内容的通用云端镜像。"""
    client = _client()
    if client is None:
        return None
    data = {"user_id": user_id, "key": key, "value_json": value}
    return client.table("user_state").upsert(data).execute()


def load_user_state(user_id):
    client = _client()
    if client is None:
        return None
    return client.table("user_state").select("*").eq("user_id", user_id).execute()


# ========== 心情记录接口 ==========
def add_mood_record(user_id, mood, note=""):
    client = _client()
    if client is None:
        return None
    return client.table("mood_records").insert({"user_id": user_id, "mood": mood, "note": note}).execute()


def get_mood_by_user(user_id):
    client = _client()
    if client is None:
        return None
    return client.table("mood_records").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()


def delete_mood_record(record_id):
    client = _client()
    if client is None:
        return None
    return client.table("mood_records").delete().eq("id", record_id).execute()


# ========== 日程/生活任务接口 ==========
def add_life_task(user_id, task_name, task_date, start_time, end_time, remark="", status="未完成"):
    client = _client()
    if client is None:
        return None
    data = {
        "user_id": user_id, "task_name": task_name, "task_date": task_date,
        "start_time": start_time, "end_time": end_time, "remark": remark, "status": status,
    }
    return client.table("life_tasks").insert(data).execute()


def get_task_by_user(user_id):
    client = _client()
    if client is None:
        return None
    return client.table("life_tasks").select("*").eq("user_id", user_id).order("task_date", desc=True).execute()


def update_task_status(task_id, new_status):
    client = _client()
    if client is None:
        return None
    return client.table("life_tasks").update({"status": new_status}).eq("id", task_id).execute()


def delete_task(task_id):
    client = _client()
    if client is None:
        return None
    return client.table("life_tasks").delete().eq("id", task_id).execute()


# ========== 习惯打卡接口 ==========
def add_habit_checkin(user_id, habit_name, checkin_date, remark=""):
    client = _client()
    if client is None:
        return None
    data = {"user_id": user_id, "habit_name": habit_name,
            "checkin_date": checkin_date, "remark": remark}
    return client.table("habit_checkins").insert(data).execute()


def get_checkin_by_user(user_id):
    client = _client()
    if client is None:
        return None
    return client.table("habit_checkins").select("*").eq("user_id", user_id).order("checkin_date", desc=True).execute()


def delete_checkin(checkin_id):
    client = _client()
    if client is None:
        return None
    return client.table("habit_checkins").delete().eq("id", checkin_id).execute()


# ========== 其他可填写内容 ==========
def add_life_change(user_id, day, text):
    client = _client()
    if client is None:
        return None
    return client.table("life_changes").insert({"user_id": user_id, "day": day, "text": text}).execute()


def add_scene_activity(user_id, scene, title, icon, steps, is_custom=True):
    client = _client()
    if client is None:
        return None
    return client.table("scene_activities").insert({
        "user_id": user_id, "scene": scene, "title": title,
        "icon": icon, "steps_json": steps, "is_custom": is_custom,
    }).execute()


def add_simulation_record(user_id, persona, payload):
    client = _client()
    if client is None:
        return None
    return client.table("simulation_records").insert({
        "user_id": user_id, "persona": persona, "payload_json": payload,
    }).execute()


# ========== 心情记录 / 游戏记录镜像接口 ==========
def upsert_emotion_record(record):
    """心情记录镜像：用本地记录 id 作主键，重复保存不会产生重复行。"""
    client = _client()
    if client is None:
        return None
    data = {
        "id": record.get("id"),
        "notebook": record.get("notebook", ""),
        "created_at": record.get("created_at"),
        "emotion": record.get("emotion", ""),
        "weather": record.get("weather", ""),
        "intensity": record.get("intensity", ""),
        "scenario": record.get("scenario", ""),
        "needs": record.get("needs", ""),
        "note": record.get("note", ""),
        "sentence": record.get("sentence", ""),
        "user_id": record.get("user_id", ""),
    }
    return client.table("emotion_records").upsert(data).execute()


def upsert_game_record(record):
    """游戏记录镜像：用本地记录 id 作主键，重复保存不会产生重复行。"""
    client = _client()
    if client is None:
        return None
    data = {
        "id": record.get("id"),
        "player_id": record.get("player_id", ""),
        "game": record.get("game", ""),
        "difficulty": record.get("difficulty", ""),
        "status": record.get("status", ""),
        "started_at": record.get("started_at"),
        "updated_at": record.get("updated_at"),
        "duration_seconds": record.get("duration_seconds", 0),
        "moves": record.get("moves", 0),
        "mistakes": record.get("mistakes", 0),
        "hints": record.get("hints", 0),
        "assisted_steps": record.get("assisted_steps", 0),
        "details_json": record.get("details_json", "{}"),
        "user_id": record.get("user_id", ""),
    }
    return client.table("game_records").upsert(data).execute()
