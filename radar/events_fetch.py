"""Tự đọc lịch bốc thăm / phát hành từ trang CHÍNH THỨC (29/11/2026, user: thêm 抽選 Pokémon, One Piece… để thu hút).

Nguồn (đọc thường, không lách chống bot; trang nào lỗi/chặn → bỏ qua, giữ dữ liệu lần trước):
  - Pokémon Center Online: tin 「…抽選販売について」 trên trang chủ (ngày nhận đơn lấy từ tiêu đề nếu có)
  - ONE PIECE カードゲーム: /products/ (ngày phát hành + giá lẻ đề nghị)
Ghi radar/events_auto.json; guides.py gộp với radar/events.json (mục nhập tay, ưu tiên nhập tay).
Chạy:  python -m radar.events_fetch          (ghi file)
       python -m radar.events_fetch --show   (in, không ghi)
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

OUT = Path(__file__).parent / "events_auto.json"
JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (compatible; kaitori-radar/1.0; +https://kaitoriprice.com/)"}


def get(url: str) -> str:
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return r.text


def lines(raw: str) -> list[str]:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    return [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "\n", t)).split("\n") if x.strip()]


def md(y: int, m: int, d: int, ref: date) -> str:
    """Ngày không ghi năm: chọn năm gần ngày đăng tin nhất (tin 11 nói 1月 → năm sau)."""
    best = min((date(yy, m, d) for yy in (y - 1, y, y + 1)), key=lambda x: abs((x - ref).days))
    return best.isoformat()


def pokemon_center(today: date) -> list[dict]:
    raw = get("https://www.pokemoncenter-online.com/")
    out, seen = [], set()
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', raw, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        if "抽選" not in t or "カード" not in t:
            continue
        dm = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日\s*(.*)", t)
        if not dm:
            continue
        posted = date(int(dm[1]), int(dm[2]), int(dm[3]))
        title = dm[4].strip()
        if (today - posted).days > 21 or title in seen:
            continue
        seen.add(title)
        href = m.group(1)
        src = href if href.startswith("http") else "https://www.pokemoncenter-online.com" + href
        ev = {"kind": "lottery", "cat": "pokemon", "date": posted.isoformat(), "title": "Pokémon Center Online: " + title,
              "where": "Pokémon Center Online (cần tài khoản)", "src": src, "confirmed": True, "auto": True,
              "note": "Phần lớn suất trúng dành cho người đã xác minh danh tính ở プレイヤーズクラブ (thẻ My Number); xem thời hạn trong tin chính thức"}
        r = re.search(r"(\d{1,2})月(\d{1,2})日[^～〜~\-]*[～〜~\-]\s*(\d{1,2})月(\d{1,2})日", title)
        if r:
            ev["date"] = md(posted.year, int(r[1]), int(r[2]), posted)
            ev["end"] = md(posted.year, int(r[3]), int(r[4]), posted)
            ev["title"] = "Pokémon Center Online: " + re.sub(r"^.*?[～〜~\-]\s*\d{1,2}月\d{1,2}日（.）\s*", "", title)
        else:
            ev["note"] = "Ngày là ngày đăng tin; " + ev["note"]
        out.append(ev)
    return out


def one_piece(today: date) -> list[dict]:
    L = lines(get("https://www.onepiece-cardgame.com/products/"))
    out = []
    for i, x in enumerate(L):
        if x != "発売日" or i < 1 or i + 1 >= len(L):
            continue
        dm = re.match(r"(\d{4})\.(\d{2})\.(\d{2})", L[i + 1])
        if not dm:
            continue
        d = date(int(dm[1]), int(dm[2]), int(dm[3]))
        name, kind = L[i - 1], L[i - 2] if i >= 2 else ""
        code = re.search(r"【([A-Z]{2,3}-\d{2})】", name)
        if d < today or kind not in ("ブースター", "デッキ") or not code:
            continue
        price = ""
        if i + 3 < len(L) and L[i + 2].startswith("メーカー希望小売価格"):
            price = L[i + 3]
        unit = "1 gói" if kind == "ブースター" else "1 bộ"
        out.append({"kind": "release", "cat": "onepiece", "date": d.isoformat(), "title": f"One Piece {name}",
                    "where": "Toàn quốc (bốc thăm / đặt trước tuỳ tiệm)", "note": f"Giá lẻ đề nghị {unit}: {price}" if price else "",
                    "src": "https://www.onepiece-cardgame.com/products/", "confirmed": True, "auto": True,
                    "match": code[1]})
    return out


def main() -> None:
    today = datetime.now(JST).date()
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            old = {}
    res = {"updated": datetime.now(JST).strftime("%Y-%m-%d %H:%M"), "sources": {}, "events": []}
    for name, fn in (("pokemon_center", pokemon_center), ("one_piece", one_piece)):
        try:
            evs = fn(today)
            res["sources"][name] = "ok"
        except Exception as ex:  # nguồn lỗi → giữ mục cũ của nguồn đó
            print(f"{name}: lỗi {ex}", file=sys.stderr)
            res["sources"][name] = f"lỗi: {str(ex)[:80]}"
            evs = [e for e in old.get("events", []) if e.get("_src") == name]
        for e in evs:
            e["_src"] = name
        res["events"] += evs
    if "--show" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"events_auto: {len(res['events'])} mục · {res['sources']}")


if __name__ == "__main__":
    main()
