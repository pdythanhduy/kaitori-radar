"""Bot báo có hàng giá gốc (01/12/2026, user: "phát hiện nhanh báo tôi, thanh toán tôi tự làm").

CHỈ ĐỌC trang công khai bằng request thường, KHÔNG đăng nhập, KHÔNG cho vào giỏ, KHÔNG lách chặn bot.
Trang nào chặn (403 / timeout) → bỏ qua, ghi lỗi, không thử lách.

Cách phát hiện: 価格.com gom giá nhiều tiệm. Khi có tiệm đăng gần giá bán lẻ (vd PS5 Pro 137,980円)
thì "最安価格" tụt xuống dưới ngưỡng → gửi Telegram kèm link để user tự vào mua.

Chạy:  python -m radar.stock_watch            (kiểm 1 lần, in kết quả)
       python -m radar.stock_watch --loop     (kiểm mỗi INTERVAL giây, báo Telegram khi vừa xuống ngưỡng)
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (compatible; kaitori-radar/1.0; +https://kaitoriprice.com/)"}
STATE = Path(__file__).parent / "stock_watch_state.json"
INTERVAL = 180  # giây; đừng hạ thấp hơn — tôn trọng trang nguồn

# name, url 価格.com, ngưỡng: giá thấp nhất ≤ ngưỡng thì coi là có tiệm bán gần giá gốc
TARGETS = [
    {"name": "PS5 Pro CFI-7100B01 (2TB)", "url": "https://kakaku.com/item/K0001764045/",
     "retail": 137980, "alert_below": 160000, "kai_match": "PlayStation5 Pro"},
]


def page_text(url: str) -> str:
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    raw = r.content.decode("shift_jis", "ignore") if b"Shift_JIS" in r.content[:3000] or "kakaku.com" in url else r.text
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(t))


def check(t: dict) -> dict:
    txt = page_text(t["url"])
    m = re.search(r"最安価格\s*([\d,]+)\s*円", txt)
    low = int(m[1].replace(",", "")) if m else None
    # tiệm có giá thấp nhất (dòng đầu bảng "全Nショップ で最安")
    shop = None
    s = re.search(r"\(最安\)\s*\S+\s*在庫あり\s*(?:店頭販売あり\s*)?(\S+)", txt)
    if s:
        shop = s[1]
    return {"low": low, "shop": shop}


def kai_best(match: str) -> int | None:
    try:
        p = Path(__file__).resolve().parent.parent / "site" / "data" / "cat" / "game.json"
        j = json.loads(p.read_text(encoding="utf-8"))
        items = j if isinstance(j, list) else j.get("items", [])
        hit = sorted([i for i in items if match in i["name"] and i.get("n_shops", 0) >= 2], key=lambda i: -i["best"])
        return hit[0]["best"] if hit else None
    except Exception:
        return None


def notify(msg: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "marketing"))
    from daily_traffic import send  # noqa: E402
    send(msg)


def run_once(alert: bool) -> None:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    now = datetime.now(JST).strftime("%m/%d %H:%M")
    for t in TARGETS:
        try:
            r = check(t)
        except Exception as ex:
            print(f"{now} {t['name']}: lỗi {str(ex)[:80]} (bỏ qua, không lách)")
            continue
        low, prev = r["low"], state.get(t["name"], {}).get("low")
        print(f"{now} {t['name']}: thấp nhất {low} ({r['shop']}) — ngưỡng {t['alert_below']}")
        hit = low is not None and low <= t["alert_below"]
        was = prev is not None and prev <= t["alert_below"]
        if alert and hit and not was:
            kai = kai_best(t.get("kai_match", ""))
            kai_s = f" · kai cao nhất {kai:,}円 (chênh {kai - low:+,}円)" if kai else ""
            notify(f"🚨 CÓ HÀNG GIÁ GẦN GỐC: {t['name']}\n{low:,}円 ở {r['shop'] or '?'} (giá gốc {t['retail']:,}){kai_s}\n"
                   f"👉 {t['url']}\n(bot chỉ báo — tự kiểm tra tiệm & tự mua)")
        state[t["name"]] = {"low": low, "shop": r["shop"], "ts": now}
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            run_once(alert=True)
            time.sleep(INTERVAL)
    else:
        run_once(alert=False)
