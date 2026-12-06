from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

import emotion_storage as store
from emotion import build_expression

ROOT = Path(__file__).resolve().parents[1]


def record(id='a', **kwargs):
    return dict(id=id, notebook='小宇', created_at='2026-12-06T15:00:00+08:00',
                emotion='开心', weather='晴天', intensity='有一点', scenario='玩游戏时',
                needs='想再试一次', note='', sentence='我现在觉得开心，我想再试一次。', **kwargs)


def test_storage_persistence_filters_idempotency_and_delete(tmp_path):
    path = tmp_path / 'records.sqlite3'
    first = record()
    store.save_record(first, path)
    store.save_record(first, path)
    second = dict(record('b'), notebook='另一本', emotion='难过')
    store.save_record(second, path)
    assert len(store.list_records('小宇', path=path)) == 1
    assert not store.list_records('小宇', emotion='难过', path=path)
    assert not store.list_records('小宇', end=date(2026, 12, 5), path=path)
    rows = store.list_records('小宇', start=date(2026, 12, 6), end=date(2026, 12, 6), path=path)
    assert rows[0]['sentence'] == first['sentence']
    assert '我想再试一次' in store.export_csv(rows).decode('utf-8-sig')
    store.delete_record('a', '另一本', path)
    assert len(store.list_records('小宇', path=path)) == 1
    store.delete_record('a', '小宇', path)
    assert not store.list_records('小宇', path=path)
    assert len(store.list_records('另一本', path=path)) == 1


def test_expression_does_not_invent_emotion_or_scenario():
    assert build_expression(None, ['需要帮助', '想安静一点']) == '我需要一点帮助，我想让周围安静一点。'
    assert build_expression('说不清', []) == '我现在还说不清自己的感受。'
    assert build_expression(None, [], '我想画画') == '我想画画'


def test_emotion_ui_save_and_fresh_session(tmp_path, monkeypatch):
    db = tmp_path / 'record.sqlite3'
    monkeypatch.setenv('STARTRACK_DB_PATH', str(db))
    app = AppTest.from_file(str(ROOT / 'main.py'), default_timeout=15).run()
    app.sidebar.radio[0].set_value('心情星球').run()
    assert not app.exception
    app.button(key='emotion_choose_开心').click().run()
    app.button_group[0].set_value(['想安静一点', '需要帮助']).run()
    assert app.session_state['emotion_weather_choice'] == '开心'
    app.button(key='emotion_save_button').click().run()
    assert not app.exception
    assert app.button(key='emotion_save_button').disabled
    assert len(store.list_records('我的记录本', path=db)) == 1
    fresh = AppTest.from_file(str(ROOT / 'main.py'), default_timeout=15).run()
    fresh.sidebar.radio[0].set_value('心情星球').run()
    assert not fresh.exception
    assert any('我现在觉得开心' in x.value for x in fresh.markdown)
    app.button(key='emotion_new_button').click().run()
    assert not app.exception
    assert app.session_state.get('emotion_weather_choice') is None
