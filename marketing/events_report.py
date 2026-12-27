"""Báo cáo hành vi người dùng trên kaitoriprice.com (sự kiện ẩn danh từ worker kaitori-push /stats).

Cho biết: người dùng tìm gì, tìm mà không ra gì, bấm sang tiệm nào / món nào, vào từ link nào.
  python marketing/events_report.py            → in báo cáo hôm qua (JST)
  python marketing/events_report.py --today    → hôm nay tính tới giờ
  python marketing/events_report.py --days 7   → 7 ngày gần nhất
  thêm --send để gửi Telegram
daily_traffic.py gọi summary() để gộp vào báo cáo buổi sáng.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

URL = "https://kaitori-push.thanhduy8vn.workers.dev/stats"
ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))

LABEL = {
    "search": "🔎 Tìm nhiều", "search_none": "❓ Tìm mà KHÔNG ra kết quả", "shop_click": "🏪 Bấm sang tiệm",
    "affiliate_click": "🤝 Bấm link đối tác", "land": "🚪 Vào từ link", "guide_click": "📚 Mở bài hướng dẫn", "guide_item": "📋 Bấm mẫu trong bảng hướng dẫn",
    "drill": "🗂 Lọc danh mục", "watch_add": "⭐ Theo dõi giá", "push_on": "🔔 Bật thông báo", "stock_add": "📦 Thêm máy của tôi",
    "share": "📤 Chia sẻ", "profit_teaser": "💹 Mở bảng lời/lỗ", "profit_open": "💹 Bấm mẫu trong bảng lời/lỗ",
    "scan_open": "📷 Mở quét mã vạch", "scan_ok": "📷 Quét ra giá", "scan_miss": "📷 Quét không ra",
}


def key() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("EV_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("chưa có EV_KEY trong .env (chạy cron/deploy_push.py)")


def fetch(days: int) -> list[dict]:
    r = requests.get(URL, params={"key": key(), "days": days}, timeout=30)
    r.raise_for_status()
    return [x for x in r.json()["rows"] if not x["e"].startswith("dev_")]


def summary(day_from: str, day_to: str, top: int = 6) -> str:
    """Tóm tắt các sự kiện trong khoảng ngày (YYYY-MM-DD, tính cả 2 đầu)."""
    pilot_start, pilot_end = "2026-12-17", "2026-12-23"
    qpick_period = pilot_start <= day_to <= pilot_end
    fetch_from = min(day_from, pilot_start) if qpick_period else day_from
    days = (datetime.now(JST).date() - datetime.fromisoformat(fetch_from).date()).days + 1
    all_rows = fetch(max(1, days))
    rows = [x for x in all_rows if day_from <= x["day"] <= day_to]
    qpick_report = ""
    if qpick_period:
        counts = Counter()
        for x in all_rows:
            if pilot_start <= x["day"] <= day_to and x["p"] == "/vi/" and x["e"] in ("qpick_18_open", "qpick_18_shop"):
                counts[x["e"]] += x["n"]
        opens, shops = counts["qpick_18_open"], counts["qpick_18_shop"]
        rate = f" ({shops / opens:.0%})" if opens else ""
        qpick_report = f"🔥 Hay xem 18 Pro Max VI (17–{day_to[-2:]}/12): {opens} lượt mở kết quả, {shops} lượt có bấm sang tiệm{rate}"
    if not rows:
        return qpick_report or "🧭 Hành vi: chưa có sự kiện nào (theo dõi mới bật từ 03/11)."
    by = defaultdict(Counter)
    for x in rows:
        a = x["a"].strip()
        if x["e"] in ("search", "search_none"):
            a = a.lower()
        if x["e"] == "shop_click" and x["b"]:
            by["shop_item"][f'{x["b"][:40]} → {a}'] += x["n"]
        if x["e"] == "land":
            by["land_src"][x["b"] or "?"] += x["n"]
        if x["e"] == "land_exit":
            by["exit_t"][f'{a or "?"} {x["b"] or "?"}'] += x["n"]
        if x["e"] == "price_seen":
            by["seen_t"][x["b"] or "?"] += x["n"]
        by[x["e"]][a or "(trống)"] += x["n"]
    tot = Counter({e: sum(c.values()) for e, c in by.items() if e in LABEL})
    out = ["🧭 <b>Hành vi người dùng</b>: " + ", ".join(f"{LABEL[e].split(' ', 1)[1].lower()} {n}" for e, n in tot.most_common(5))]
    for e in ("search", "search_none", "shop_click", "land", "guide_click", "affiliate_click", "scan_ok", "scan_miss", "profit_open"):
        if by.get(e):
            items = by[e].most_common(top)
            out.append(f"{LABEL[e]}: " + ", ".join(f"{k} ({n})" for k, n in items))
    if by.get("shop_item"):
        out.append("🏪 Món + tiệm được bấm nhiều: " + ", ".join(f"{k} ({n})" for k, n in by["shop_item"].most_common(4)))
    if by.get("visit"):
        # 27/12: bot JS (gắn JP) đẩy 'visit' 19 → 190/ngày; dùng 'visit_q' (ở lại ≥3s hoặc chạm/cuộn) làm số chính khi có
        raw = sum(by["visit"].values())
        v = by["visit_q"] if by.get("visit_q") else by["visit"]; n = sum(v.values()); ret = n - v.get("new", 0)
        if by.get("visit_q") and raw > n * 1.3:
            out.append(f"🤖 Lọc bot: 'visit' thô {raw}, lượt thật (≥3s/chạm) {n}" + (f", có chạm/cuộn/gõ {sum(by['visit_h'].values())}" if by.get("visit_h") else ""))
        out.append(f"🔁 Thiết bị vào (mỗi máy 1 lần/ngày): {n} — mới {v.get('new', 0)}, quay lại {ret} ({ret * 100 // max(1, n)}%: hôm qua {v.get('1d', 0)}, 2–7 ngày {v.get('2-7d', 0)}, >7 ngày {v.get('8d+', 0)})")
    if by.get("visit_w"):
        w = by["visit_w"]; n = sum(w.values()); r7 = w.get("1d", 0) + w.get("2-7d", 0)
        out.append(f"♥ Lượt ghé của máy đã lưu món (1 lượt/máy/ngày): {n} — lần ghé trước cách 1–7 ngày {r7} ({r7 * 100 // n}%), >7 ngày {w.get('8d+', 0)}")
    if any(by.get(k) for k in ("today_show", "today_item", "today_src", "today_cal", "today_watch", "today_share")):
        c = lambda k: sum(by[k].values()) if by.get(k) else 0
        out.append(f"📅 Mục Hôm nay: hiện {c('today_show')}, bấm giá {c('today_item')}, mở đăng ký/nguồn {c('today_src')}, lịch đầy đủ {c('today_cal')}, món ♥ {c('today_watch')}; chia sẻ hoặc sao chép thành công {c('today_share')}")
    if by.get("today_sell") or any(k.startswith("sell_today_") for k in by):
        view, shops, reserve = (sum(by[f"sell_today_{k}"].values()) for k in ("view", "shop", "reserve"))
        out.append(f"🏪 Bán ở đâu hôm nay: {sum(by['today_sell'].values())} lượt mở từ Hôm nay; {view} lượt thấy, {shops} lượt xem giá tiệm, {reserve} lượt xem cách giữ giá")
    if by.get("qpick_click"):  # 10/11: chip "🔥 Hay xem" trên trang chủ
        out.append("🔥 Bấm chip Hay xem: " + ", ".join(f"{k} ({n})" for k, n in by["qpick_click"].most_common(6)))
    if qpick_report:
        out.append(qpick_report)
    if by.get("recent_click") or by.get("recent_show"):
        out.append(f"👀 Dải 'lần trước bạn xem': hiện {sum(by['recent_show'].values())} lần, bấm {sum(by['recent_click'].values())}")
    if by.get("osaka_price") or by.get("osaka_map"):
        out.append(f"📍 Osaka iPhone 18 Pro Max 256GB: {sum(by['osaka_price'].values())} lượt mở giá tiệm, "
                   f"{sum(by['osaka_map'].values())} lượt mở bản đồ")
    if by.get("osaka_box_price") or by.get("osaka_box_map"):
        out.append(f"🃏 Osaka box Pokémon/One Piece: {sum(by['osaka_box_price'].values())} lượt mở giá tiệm, "
                   f"{sum(by['osaka_box_map'].values())} lượt mở bản đồ")
    if by.get("pokeca_line_visit"):
        line = by["pokeca_line_visit"]
        out.append(f"🔗 Pokémon LINE: {sum(line.values())} thiết bị mở link lần đầu, "
                   f"{line['new']} mới với web, {line['returning']} đã ghé trước đó")
    if by.get("box_guide"):  # 11/12: link trang chủ → /guide/pokeca-box-kaitori/
        out.append(f"🃏 Bấm link so giá box (từ kết quả tìm): {sum(by['box_guide'].values())} — " + _top(by["box_guide"]))
    if by.get("land_exit"):  # 07/11/2026: điểm bỏ đi của người vào từ link
        ex = by["land_exit"]; n = sum(ex.values())
        nm = {"shop": "bấm sang tiệm", "click": "có bấm/gõ", "scroll": "chỉ cuộn", "none": "không làm gì"}
        out.append(f"🚶 Rời trang (người vào từ link, {n} lượt): " + ", ".join(f"{nm.get(k, k)} {v * 100 // max(1, n)}%" for k, v in ex.most_common()))
        q = Counter({k: v for k, v in by["exit_t"].items() if k.startswith("none ")})
        if q:
            out.append("   ↳ 'không làm gì' ở lại: " + ", ".join(f"{k[5:]} ({v})" for k, v in q.most_common()))
    if by.get("price_seen"):
        out.append(f"👁 Thấy thẻ giá (người vào từ link): {sum(by['price_seen'].values())} lượt")
    if by.get("land_src"):
        out.append("🚪 Nguồn vào: " + ", ".join(f"{k} ({n})" for k, n in by["land_src"].most_common(4)))
    s, c = sum(by["search"].values()) + sum(by["search_none"].values()), sum(by["shop_click"].values())
    if s:
        out.append(f"💡 {sum(by['search_none'].values()) * 100 // s}% lượt tìm không ra kết quả; {c} lượt bấm sang tiệm / {s} lượt tìm.")
    return "\n".join(out)


if __name__ == "__main__":
    now = datetime.now(JST)
    if "--today" in sys.argv:
        a = b = now.strftime("%Y-%m-%d")
    elif "--days" in sys.argv:
        n = int(sys.argv[sys.argv.index("--days") + 1])
        a, b = (now - timedelta(days=n - 1)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")
    else:
        a = b = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    msg = f"<b>kaitoriprice.com {a[8:]}/{a[5:7]}" + (f"–{b[8:]}/{b[5:7]}" if a != b else "") + "</b>\n" + summary(a, b)
    if "--send" in sys.argv:
        from daily_traffic import send
        send(msg)
        print("Đã gửi Telegram.")
    else:
        print(msg)
