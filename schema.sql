-- 心情记录表：一次提交 = 一条记录
CREATE TABLE mood_records (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    mood TEXT NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 生活任务/日程表：一条日程为一行
CREATE TABLE life_tasks (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    task_name TEXT NOT NULL,
    task_date DATE,
    start_time TIME,
    end_time TIME,
    status TEXT DEFAULT '未完成',
    remark TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 习惯打卡记录表：一次打卡一条记录
CREATE TABLE habit_checkins (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    habit_name TEXT NOT NULL,
    checkin_date DATE NOT NULL,
    remark TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
