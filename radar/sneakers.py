"""Giày bán lại có lời (06/12/2026, user: "lên web cho mọi người đều xem được, nhưng cần ghi cách mua hoặc chusen vào").

Đọc trang công khai スニダン (snkrdunk.com, robots.txt cho phép /calendars/ /articles/): lịch phát hành tháng này + tháng trước,
mỗi bài lấy 発売日, 定価, danh sách 抽選/販売 (tiệm + thời gian), giá rao rẻ nhất trên スニダン ("¥X〜") từng mẫu.
Chậm (1,5 giây/request), không đăng nhập. Ghi radar/sneakers.json → radar/guides.py dựng /guide/giay-san-loi/.

Chạy: python -m radar.sneakers            (tháng này + tháng trước)
"""
from __future__ import annotations

import html
import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests

from radar.stock_watch import JST, UA

OUT = Path(__file__).parent / "sneakers.json"
BASE = "https://snkrdunk.com"
# 06/12: trang sản phẩm hay hiện giá mặc định lạ (12.200 / 14.298 / 9.630 cho nhiều mẫu khác nhau) → chỉ dùng giá trong bài viết


def txt(raw: str) -> str:
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def get(path: str) -> str:
    r = requests.get(BASE + path, headers=UA, timeout=20)
    r.raise_for_status()
    time.sleep(1.5)
    return r.text


def calendar(month: str) -> list[dict]:
    out = []
    for b in get(f"/calendars/{month}/").split("<article")[1:]:
        a = re.search(r'href="(/articles/\d+/)"', b)
        ti = re.search(r'class="article-title">(.*?)</h3>', b, re.S)
        p = re.search(r"価格：¥([\d,]+)", b)
        d = re.search(r'class="date">([^<]+)<', b)
        if a and ti and p and "発売" in ti[1]:
            md = re.match(r"(\d{1,2})/(\d{1,2})", txt(d[1])) if d else None
            out.append({"url": a[1], "title": txt(ti[1]), "msrp": int(p[1].replace(",", "")),
                        "date": f"{month[:4]}-{int(md[1]):02d}-{int(md[2]):02d}" if md else ""})
    return out


def article(a: dict) -> dict:
    t = txt(get(a["url"]))
    rel = re.search(r"発売日\s*(\d{4})年(\d{1,2})月(\d{1,2})日", t)
    msrp = re.search(r"定価\s*¥([\d,]+)", t)
    # khối "…の抽選/販売店舗 抽選 … オンライン販売 … スニーカーダンクで購入"
    blk = ""
    m = re.search(r"の抽選/販売店舗\s*(.*?)\s*スニーカーダンクで購入", t)
    if m:
        blk = m[1].split("この記事")[0]
    shops = []
    for kind, body in re.findall(r"(抽選|先着|オンライン販売|店頭販売|販売)\s+(.*?)(?=\s(?:抽選|先着|オンライン販売|店頭販売)\s|$)", blk):
        body = re.sub(r"\s+\d{1,2}/\d{1,2}$", "", body.strip())   # tiêu đề ngày của mục kế tiếp dính vào cuối
        shops.append({"kind": kind, "text": body[:240] + ("…" if len(body) > 240 else "")})
    # các mẫu kèm giá rao rẻ nhất: "¥19,000〜 即購入可 出品99+ / オファー41 Nike Air Max 95 … "
    tail = t[t.find("スニーカーダンクで購入"):] if "スニーカーダンクで購入" in t else ""
    tail = tail.split("今日の人気記事")[0]
    models = []
    for low, name in re.findall(r"¥([\d,]+)〜\s*(?:即購入可\s*)?(?:出品[\d+]+\s*/\s*オファー[\d+]+\s*)?(.*?)(?=\s*¥[\d,]+〜|$)", tail):
        models.append({"name": name.strip()[:90], "low": int(low.replace(",", ""))})
    return {**a, "release": f"{rel[1]}-{int(rel[2]):02d}-{int(rel[3]):02d}" if rel else a.get("date", ""),
            "msrp": int(msrp[1].replace(",", "")) if msrp else a["msrp"], "shops": shops, "models": models}


def main() -> None:
    now = datetime.now(JST)
    prev = (now.replace(day=1) - __import__("datetime").timedelta(days=1)).strftime("%Y-%m")
    arts = []
    for mo in (prev, now.strftime("%Y-%m")):
        try:
            arts += calendar(mo)
        except Exception as ex:
            print(f"lịch {mo}: lỗi {str(ex)[:60]}")
    seen, items = set(), []
    for a in arts:
        if a["url"] in seen:
            continue
        seen.add(a["url"])
        try:
            items.append(article(a))
        except Exception as ex:
            print(f"bài {a['url']}: lỗi {str(ex)[:60]}")
    OUT.write_text(json.dumps({"updated": now.strftime("%Y-%m-%d %H:%M"), "items": items}, ensure_ascii=False, indent=0),
                   encoding="utf-8")
    n = sum(1 for i in items for m in i["models"])
    print(f"{now:%m/%d %H:%M}: {len(items)} bài, {n} mẫu có giá rao")


if __name__ == "__main__":
    main()
