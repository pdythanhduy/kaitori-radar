"""Ghi chú công khai theo ngày cho bản tin /tin/<ngày>/ (06/12/2026, user: "gửi tele tôi không xem, đưa lên web hết").

radar/daily_notes.json = {"YYYY-MM-DD": {"market": ["dòng tin…"], "deals": [{name, low, best, gain, pct, seller, url}], "deals_ts": "HH:MM"}}
- market: do market_watch.py --news / radar HK ghi (tin có nguồn, tiếng Việt)
- deals: do deal_scan.py ghi (mua trên 価格.com rẻ hơn giá kai cao nhất)
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

FILE = Path(__file__).parent / "daily_notes.json"
JST = timezone(timedelta(hours=9))
KEEP = 40


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def put(kind: str, value, day: str | None = None, append: bool = False) -> None:
    d = day or datetime.now(JST).strftime("%Y-%m-%d")
    j = load()
    cur = j.setdefault(d, {})
    if append and isinstance(value, list):
        cur[kind] = [x for x in cur.get(kind, []) if x not in value] + value
    else:
        cur[kind] = value
    if kind == "deals":
        cur["deals_ts"] = datetime.now(JST).strftime("%H:%M")
    cut = str(date.fromisoformat(d) - timedelta(days=KEEP))
    j = {k: v for k, v in sorted(j.items()) if k >= cut}
    FILE.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")
