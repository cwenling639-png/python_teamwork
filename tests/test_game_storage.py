from copy import deepcopy
import json

import pytest

from game_storage import export_csv, list_records, save_run


@pytest.fixture
def run():
    return dict(id="test-1", game="cube", difficulty="轻松", status="playing",
                started_at="2026-11-29T12:00:00Z", updated_at="2026-11-29T12:00:01Z",
                active_ms=1250, moves=1, mistakes=0, hints=0, assisted_steps=0)


def test_update_and_replay_are_idempotent(tmp_path, run):
    db = tmp_path / "records.sqlite3"
    save_run(run, "demo", db)
    stale = deepcopy(run)
    run.update(status="completed", moves=4, hints=3, assisted_steps=1, active_ms=2500)
    save_run(run, "demo", db)
    save_run(run, "demo", db)
    save_run(stale, "demo", db)  # 旧组件消息不能把已完成记录改回进行中。
    records = list_records(db)
    assert len(records) == 1
    assert records[0]["status"] == "completed"
    assert records[0]["duration_seconds"] == 2.5
    assert records[0]["assisted_steps"] == 1
    assert records[0]["moves"] == 4


def test_player_cannot_overwrite_another_session(tmp_path, run):
    db = tmp_path / "records.sqlite3"
    save_run(run, "first", db)
    run["moves"] = 100
    save_run(run, "second", db)
    assert list_records(db)[0]["moves"] == 1


def test_exit_and_csv(tmp_path, run):
    db = tmp_path / "records.sqlite3"
    run.update(status="exited", exit_reason="切换游戏")
    save_run(run, "demo", db)
    records = list_records(db)
    assert json.loads(records[0]["details_json"])["exit_reason"] == "切换游戏"
    data = export_csv(records)
    assert data.startswith(b"\xef\xbb\xbf")
    assert "已退出" in data.decode("utf-8-sig")
    assert "魔方探索" in data.decode("utf-8-sig")


@pytest.mark.parametrize("field,value", [("status", "invalid"), ("game", "unknown"),
                                         ("active_ms", -1), ("moves", -1)])
def test_invalid_records_rejected(tmp_path, run, field, value):
    run[field] = value
    with pytest.raises(ValueError):
        save_run(run, "demo", tmp_path / "records.sqlite3")
