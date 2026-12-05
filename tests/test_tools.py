import os
import sqlite3
import tempfile

import pytest

# build a throwaway DB BEFORE importing server (it reads env at import time)
_DIR = tempfile.mkdtemp()
_DB = os.path.join(_DIR, "cot.db")
_c = sqlite3.connect(_DB)
_c.execute(
    "CREATE TABLE cot_history_combined("
    "report_date TEXT PRIMARY KEY, mm_long INTEGER, mm_short INTEGER, "
    "mm_net INTEGER, open_interest INTEGER, market TEXT, fetched_at TEXT)")
_c.executemany(
    "INSERT INTO cot_history_combined VALUES (?,?,?,?,?,?,?)",
    [("2026-11-03", 20000, 30000, -10000, 200000, "COCOA", "x"),
     ("2026-11-10", 18000, 32000, -14000, 201000, "COCOA", "x"),
     ("2026-11-17", 15000, 35000, -20000, 205000, "COCOA", "x")])
_c.commit()
_c.close()

os.environ["COT_DB_PATH"] = _DB
os.environ["COT_TABLE"] = "cot_history_combined"

import server  # noqa: E402


def test_get_latest_cot():
    r = server.get_latest_cot()
    assert r["report_date"] == "2026-11-17"
    assert r["mm_net"] == -20000


def test_query_last_n_newest_first():
    rows = server.query_cot_history(last_n=2)
    assert [r["report_date"] for r in rows] == ["2026-11-17", "2026-11-10"]


def test_query_range_oldest_first():
    rows = server.query_cot_history(
        start_date="2026-11-03", end_date="2026-11-10")
    assert [r["report_date"] for r in rows] == ["2026-11-03", "2026-11-10"]


def test_query_bad_date_raises():
    with pytest.raises(ValueError):
        server.query_cot_history(start_date="11/03/2026")


def test_last_n_clamped_not_error():
    assert len(server.query_cot_history(last_n=9999)) == 3


def test_signal():
    s = server.cot_positioning_signal(lookback=3)
    assert s["mm_net"] == -20000
    assert s["wow_change"] == -6000
    assert s["min"] == -20000 and s["max"] == -10000
    assert 0 <= s["percentile"] <= 100
