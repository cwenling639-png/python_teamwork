"""心情记录本：仅在本机保存，使用独立表，不修改游戏数据。"""
import csv
import io
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

from game_storage import database_path
from user_store import ensure_column

LOCAL_TZ = timezone(timedelta(hours=8))


def connect(path=None):
    destination = path or database_path()
    from pathlib import Path
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(destination, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS emotion_records (
        id TEXT PRIMARY KEY, notebook TEXT NOT NULL, created_at TEXT NOT NULL,
        emotion TEXT NOT NULL, weather TEXT NOT NULL, intensity TEXT NOT NULL,
        scenario TEXT NOT NULL, needs TEXT NOT NULL, note TEXT NOT NULL,
        sentence TEXT NOT NULL, user_id TEXT NOT NULL DEFAULT ''
    )""")
    ensure_column(conn, "emotion_records", "user_id", "TEXT NOT NULL DEFAULT ''")
    conn.execute("CREATE INDEX IF NOT EXISTS emotion_notebook_time ON emotion_records(notebook, created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS emotion_user_time ON emotion_records(user_id, created_at)")
    conn.commit()
    return conn


def save_record(record, path=None, user_id=None):
    if not record.get('emotion') and not record.get('needs') and not record.get('note'):
        raise ValueError('请先选一个感受、需要，或写一句话。')
    if not record.get('notebook', '').strip():
        raise ValueError('请给记录本起个名字。')
    fields = ['id', 'notebook', 'created_at', 'emotion', 'weather', 'intensity', 'scenario', 'needs', 'note', 'sentence']
    if any(not isinstance(record.get(k), str) for k in fields):
        raise ValueError('记录格式不完整。')
    with closing(connect(path)) as conn, conn:
        # 同一保存动作重试时不会生成重复记录。
        conn.execute('INSERT OR IGNORE INTO emotion_records '
                     '(id,notebook,created_at,emotion,weather,intensity,scenario,needs,note,sentence,user_id) '
                     'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                     [record[k] for k in fields] + [user_id or ''])
    _mirror_to_cloud(record, user_id)


def _mirror_to_cloud(record, user_id):
    """把心情记录镜像到 Supabase；未配置或失败时静默跳过，不影响本地保存。"""
    try:
        import database
        if database.is_configured():
            data = dict(record)
            data["user_id"] = user_id or ''
            database.upsert_emotion_record(data)
    except Exception:
        pass


def list_records(notebook, start=None, end=None, emotion=None, path=None, user_id=None):
    where, args = ['notebook = ?'], [notebook]
    if user_id:
        where.append('(user_id = ? OR user_id = \'\')'); args.append(user_id)
    if start:
        where.append('created_at >= ?'); args.append(start.isoformat())
    if end:
        where.append('created_at < ?'); args.append((end + timedelta(days=1)).isoformat())
    if emotion:
        where.append('emotion = ?'); args.append(emotion)
    with closing(connect(path)) as conn:
        return [dict(r) for r in conn.execute(
            'SELECT * FROM emotion_records WHERE ' + ' AND '.join(where) + ' ORDER BY created_at DESC, rowid DESC LIMIT 200', args)]


def delete_record(record_id, notebook, path=None, user_id=None):
    where = 'id = ? AND notebook = ?'
    args = [record_id, notebook]
    if user_id:
        where += " AND (user_id = ? OR user_id = '')"
        args.append(user_id)
    with closing(connect(path)) as conn, conn:
        conn.execute('DELETE FROM emotion_records WHERE ' + where, args)


def export_csv(records):
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(['记录本', '时间（北京时间）', '心情', '天气', '感受强度', '情境', '需要', '补充', '表达句子'])
    for r in records:
        values = [r[k] for k in ['notebook', 'created_at', 'emotion', 'weather', 'intensity', 'scenario', 'needs', 'note', 'sentence']]
        writer.writerow(["'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v for v in values])
    return output.getvalue().encode('utf-8-sig')


def timestamp():
    return datetime.now(LOCAL_TZ).isoformat(timespec='seconds')
