CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    nickname TEXT NOT NULL,
    gender TEXT NOT NULL DEFAULT '不想说',
    age INTEGER,
    interests JSONB NOT NULL DEFAULT '[]'::jsonb,
    self_intro TEXT NOT NULL DEFAULT '',
    avatar TEXT NOT NULL DEFAULT '🌟',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_login_at TIMESTAMPTZ DEFAULT NOW()
);

-- 通用用户状态表：兴趣选择、场景活动、模拟测试记录等可填写内容
CREATE TABLE IF NOT EXISTS user_state (
    user_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, key)
);

-- 心情记录表：一次提交 = 一条记录
CREATE TABLE IF NOT EXISTS mood_records (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    mood TEXT NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 生活任务/日程表：一条日程为一行
CREATE TABLE IF NOT EXISTS life_tasks (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    task_name TEXT NOT NULL,
    task_date DATE,
    start_time TIME,
    end_time TIME,
    status TEXT DEFAULT '未完成',
    remark TEXT,
    scene TEXT DEFAULT '其他',
    icon TEXT DEFAULT '⭐',
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 习惯打卡记录表：一次打卡一条记录
CREATE TABLE IF NOT EXISTS habit_checkins (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    habit_name TEXT NOT NULL,
    checkin_date DATE NOT NULL,
    remark TEXT,
    icon TEXT DEFAULT '🌱',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 临时变化 / 提醒
CREATE TABLE IF NOT EXISTS life_changes (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id TEXT NOT NULL,
    day DATE NOT NULL,
    text TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 生活场景中自定义的活动和步骤
CREATE TABLE IF NOT EXISTS scene_activities (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id TEXT NOT NULL,
    scene TEXT NOT NULL,
    title TEXT NOT NULL,
    icon TEXT DEFAULT '⭐',
    steps_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_custom BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 用户模拟测试记录
CREATE TABLE IF NOT EXISTS simulation_records (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id TEXT NOT NULL,
    persona TEXT NOT NULL,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 旧表升级：已建过表的执行下面这些语句补齐新字段
ALTER TABLE life_tasks ADD COLUMN IF NOT EXISTS scene TEXT DEFAULT '其他';
ALTER TABLE life_tasks ADD COLUMN IF NOT EXISTS icon TEXT DEFAULT '⭐';
ALTER TABLE life_tasks ADD COLUMN IF NOT EXISTS sort_order INTEGER DEFAULT 0;
ALTER TABLE life_tasks ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE habit_checkins ADD COLUMN IF NOT EXISTS icon TEXT DEFAULT '🌱';
-- 旧表补 id 默认值：代码插入时不传 id，需由数据库自动生成
ALTER TABLE life_changes ALTER COLUMN id SET DEFAULT gen_random_uuid()::text;
ALTER TABLE scene_activities ALTER COLUMN id SET DEFAULT gen_random_uuid()::text;
ALTER TABLE simulation_records ALTER COLUMN id SET DEFAULT gen_random_uuid()::text;

CREATE INDEX IF NOT EXISTS idx_user_state_user ON user_state(user_id);
CREATE INDEX IF NOT EXISTS idx_life_changes_user_day ON life_changes(user_id, day);
CREATE INDEX IF NOT EXISTS idx_scene_activities_user_scene ON scene_activities(user_id, scene);
CREATE INDEX IF NOT EXISTS idx_simulation_records_user ON simulation_records(user_id, created_at);


