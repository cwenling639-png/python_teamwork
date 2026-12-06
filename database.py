import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# 测试阶段默认用户；以后接入登录后替换为真实用户 ID。
DEFAULT_USER = os.getenv("APP_USER_ID", "local_test_user")

# ========== 心情记录接口 ==========
def add_mood_record(user_id: str, mood: str, note: str = ""):
    data = {"user_id": user_id, "mood": mood, "note": note}
    return supabase.table("mood_records").insert(data).execute()

def get_mood_by_user(user_id: str):
    return supabase.table("mood_records").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()

def delete_mood_record(record_id: int):
    return supabase.table("mood_records").delete().eq("id", record_id).execute()

# ========== 日程/生活任务接口 ==========
def add_life_task(user_id: str, task_name: str, task_date, start_time, end_time, remark: str = "", status: str = "未完成"):
    data = {
        "user_id": user_id,
        "task_name": task_name,
        "task_date": task_date,
        "start_time": start_time,
        "end_time": end_time,
        "remark": remark,
        
    }
    return supabase.table("life_tasks").insert(data).execute()

def get_task_by_user(user_id: str):
    return supabase.table("life_tasks").select("*").eq("user_id", user_id).order("task_date", desc=True).execute()

def update_task_status(task_id: int, new_status: str):
    return supabase.table("life_tasks").update({"status": new_status}).eq("id", task_id).execute()

def delete_task(task_id: int):
    return supabase.table("life_tasks").delete().eq("id", task_id).execute()

# ========== 习惯打卡接口 ==========
def add_habit_checkin(user_id: str, habit_name: str, checkin_date, remark: str = ""):
    data = {
        "user_id": user_id,
        "habit_name": habit_name,
        "checkin_date": checkin_date,
        "remark": remark
    }
    return supabase.table("habit_checkins").insert(data).execute()

def get_checkin_by_user(user_id: str):
    return supabase.table("habit_checkins").select("*").eq("user_id", user_id).order("checkin_date", desc=True).execute()

def delete_checkin(checkin_id: int):
    return supabase.table("habit_checkins").delete().eq("id", checkin_id).execute()
