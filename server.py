import os
import re
import sqlite3
from mcp.server.fastmcp import FastMCP

DB_PATH = os.environ.get("COT_DB_PATH", "cot.db")
TABLE = os.environ.get("COT_TABLE", "cot_history_combined")

if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", TABLE):
    raise ValueError(f"Invalid COT_TABLE name: {TABLE!r}")

mcp = FastMCP(
    "cftc-cot",
    host=os.environ.get("MCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("MCP_PORT", "8000")),
)


def _conn():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"COT database not found at {DB_PATH!r}; set COT_DB_PATH")
    c = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def _rows(sql, params=()):
    c = _conn()
    try:
        return [dict(r) for r in c.execute(sql, params).fetchall()]
    finally:
        c.close()


@mcp.tool()
def get_latest_cot() -> dict:
    """Most recent CFTC Commitments of Traders report: managed-money
    long/short/net, open interest, market, report_date. {} if empty."""
    r = _rows(f"SELECT * FROM {TABLE} ORDER BY report_date DESC LIMIT 1")
    return r[0] if r else {}


@mcp.tool()
def query_cot_history(last_n: int = 12, start_date: str | None = None,
                      end_date: str | None = None) -> list[dict]:
    """COT weekly history. With start_date/end_date (YYYY-MM-DD), that
    inclusive range oldest-first; else the most recent `last_n` reports
    newest-first. `last_n` clamped 1..520."""
    if start_date or end_date:
        for d in (start_date, end_date):
            if d and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                raise ValueError(f"Dates must be YYYY-MM-DD, got {d!r}")
        return _rows(
            f"SELECT * FROM {TABLE} WHERE report_date BETWEEN ? AND ? "
            f"ORDER BY report_date ASC",
            (start_date or "0000-00-00", end_date or "9999-99-99"))
    n = max(1, min(int(last_n), 520))
    return _rows(
        f"SELECT * FROM {TABLE} ORDER BY report_date DESC LIMIT ?", (n,))


@mcp.tool()
def cot_positioning_signal(lookback: int = 156) -> dict:
    """Derived managed-money positioning over the last `lookback` weeks
    (default ~3y): latest net, week-over-week change, min/max, percentile
    rank, z-score, extreme flag (percentile >=90 or <=10)."""
    n = max(2, min(int(lookback), 2000))
    rows = _rows(
        f"SELECT report_date, mm_net FROM {TABLE} "
        f"ORDER BY report_date DESC LIMIT ?", (n,))
    if len(rows) < 2:
        return {"error": "not enough data", "rows": len(rows)}
    nets = [r["mm_net"] for r in rows]
    latest, prev = nets[0], nets[1]
    mean = sum(nets) / len(nets)
    std = (sum((x - mean) ** 2 for x in nets) / len(nets)) ** 0.5
    pct = 100 * sum(1 for x in nets if x <= latest) / len(nets)
    return {
        "report_date": rows[0]["report_date"],
        "window_weeks": len(nets),
        "mm_net": latest,
        "wow_change": latest - prev,
        "min": min(nets), "max": max(nets),
        "percentile": round(pct, 1),
        "z_score": round((latest - mean) / std, 2) if std else 0.0,
        "extreme": pct >= 90 or pct <= 10,
    }


if __name__ == "__main__":
    mcp.run(transport=os.environ.get("MCP_TRANSPORT", "stdio"))
