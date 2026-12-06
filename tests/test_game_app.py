from pathlib import Path

from streamlit.testing.v1 import AppTest

from game_storage import list_records

ROOT = Path(__file__).resolve().parents[1]


def test_navigation_loads_without_exceptions(tmp_path, monkeypatch):
    monkeypatch.setenv("STARTRACK_DB_PATH", str(tmp_path / "records.sqlite3"))
    app = AppTest.from_file(str(ROOT / "main.py"), default_timeout=15).run()
    assert not app.exception
    for page in ["兴趣探索", "智能推荐", "首页"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception


def test_leaving_game_records_exit(tmp_path, monkeypatch):
    db = tmp_path / "records.sqlite3"
    monkeypatch.setenv("STARTRACK_DB_PATH", str(db))
    app = AppTest.from_file(str(ROOT / "main.py"), default_timeout=15).run()
    app.sidebar.radio[0].set_value("兴趣探索").run()
    app.session_state["shenyan_games_state"] = {"version": 1, "revision": 1, "history": [], "current": {
        "id": "navigation-test", "game": "color", "difficulty": "轻松", "status": "paused",
        "started_at": "2026-11-29T12:00:00Z", "updated_at": "2026-11-29T12:00:02Z",
        "active_ms": 2000, "moves": 2, "mistakes": 0, "hints": 0, "assisted_steps": 0,
    }}
    app.sidebar.radio[0].set_value("首页").run()
    assert not app.exception
    record = list_records(db)[0]
    assert record["status"] == "exited"
    assert record["duration_seconds"] == 2
    assert app.session_state["shenyan_games_state"]["revision"] == 2
