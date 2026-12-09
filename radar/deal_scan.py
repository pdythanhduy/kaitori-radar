"""Quét món MUA rẻ hơn giá kai (01/12/2026, user: "thấy gì bán có lời thì tìm hiểu scan gửi link cho tôi mua, học hỏi mỗi ngày").

Cách làm: với mỗi món có mã máy (key "model:…") ở ≥3 tiệm kai, tìm trên 価格.com → "最安価格" (giá bán rẻ nhất
đang đăng) so với giá kai cao nhất. Chênh ≥ max(3.000円, 5%) → đưa vào danh sách, gửi Telegram kèm link 価格.com.
CHỈ ĐỌC trang công khai, chậm (2 giây/request), không đăng nhập/mua. Giá 価格.com có thể chưa gồm phí ship,
tiệm có thể hết hàng → user tự kiểm tra trước khi mua.

Chạy:  python -m radar.deal_scan            (quét + in + ghi marketing/ceo/deals.json)
       python -m radar.deal_scan --send     (thêm: gửi Telegram top 10)
       python -m radar.deal_scan --limit 40 (chỉ quét 40 món giá kai cao nhất)
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

import requests

from radar.stock_watch import JST, UA, page_text, notify

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(__file__).parent / "deal_ids.json"     # mã máy → K-id 価格.com ("" = không tìm thấy)
OUT = ROOT / "marketing" / "ceo" / "deals.json"
SKIP_CATS = {"phone", "card"}                       # iPhone đã có bảng lời/lỗ theo giá Apple; thẻ không có trên 価格.com
SHOP = {"toban": "当番", "rudeya": "ルデヤ", "keitaigod": "携帯ゴッド", "guestmobile": "ゲストモバイル", "panda": "パンダ",
        "morimori": "森森", "ichome": "1丁目", "mobile_ichiban": "モバイル一番", "homura": "ホムラ"}


def norm(s: str) -> str:
    return re.sub(r"[\s\-/()（）]", "", s).upper()


def candidates(limit: int) -> list[dict]:
    out, seen = [], set()
    for f in sorted((ROOT / "site" / "data" / "cat").glob("*.json")):
        if f.stem in SKIP_CATS:
            continue
        j = json.loads(f.read_text(encoding="utf-8"))
        for i in (j if isinstance(j, list) else j.get("items", [])):
            k = i.get("key", "")
            if not k.startswith("model:") or i.get("n_shops", 0) < 3 or i.get("best", 0) < 15000:
                continue
            model = k[6:]
            base = re.sub(r"-(?:[A-Z]{1,3}|[A-Z]\d)$", "", model)   # bỏ hậu tố màu (WH-1000XM6-TM → WH-1000XM6)
            model = base if len(norm(base)) >= 5 and not model.endswith("J/A") else model
            if norm(model) in seen or len(norm(model)) < 5 or re.fullmatch(r"[\d.\-]+MM", norm(model))                     or not re.search(r"\d", norm(model).replace("360", "")):   # 28-200MM, INSTA360 = quá chung

                continue
            seen.add(norm(model))
            # 06/12: 1 tiệm trả cao vượt hẳn tiệm thứ 2 (>8%) thường là tiệm ghép nhầm mẫu (森森 RRS-00015 89.600 = giá bản 1TB,
            # 4 tiệm khác ~80.000) → dùng giá tiệm thứ 2 cho chắc
            ps = sorted([(p["price"], s) for s, p in i.get("prices", {}).items() if p and p.get("price")], reverse=True)
            best, bshop = (ps[1] if len(ps) >= 2 and ps[0][0] > 1.08 * ps[1][0] else (i["best"], i.get("best_shop")))
            out.append({"model": model, "name": i["name"].strip(), "best": best, "shop": bshop,
                        "n": i["n_shops"], "cat": f.stem, "slug": i.get("_slug")})
    return sorted(out, key=lambda x: -x["best"])[:limit]


def kakaku_id(model: str) -> str:
    u = "https://kakaku.com/search_results/" + urllib.parse.quote(model.encode("shift_jis", "ignore")) + "/"
    s = requests.get(u, headers=UA, timeout=20).content.decode("shift_jis", "ignore")
    m = re.search(r"imp: '[^']*?#(K\d{10})#", s) or re.search(r"kakaku\.com/item/(K\d{10})/", s.split("<body", 1)[-1])
    return m[1] if m else ""


TOK = re.compile(r"\d+(?:\.\d+)?-\d+(?:\.\d+)?MM|[A-Z]+\d+[A-Z\d]*|\d+[A-Z]+[A-Z\d]*")
JUNK = re.compile(r"^\d+(?:GB|TB|K|W|MAH|CM|G|MM|TH|ND|RD|ST)$")


def name_tokens(name: str) -> set[str]:
    """Mã/tiêu cự trong tên tiệm ghi (A075, X5, 25-200MM…) — phải có trong tiêu đề 価格.com (02/12: 25-200 bị so với 28-200, X5 với X4)."""
    out = {x.replace("-", "") for x in TOK.findall(name.upper()) if not JUNK.match(x)}
    return {x for x in out if len(x) >= 2}


def kakaku_low(kid: str, model: str, name: str = "") -> dict | None:
    t = page_text(f"https://kakaku.com/item/{kid}/")
    title = t[:200]
    # đúng mã máy, có ranh giới 2 đầu (ILCE-1 ≠ ILCE-1M2, GFX100S ≠ KLP-FGFX100S)
    pat = r"(?<![A-Z0-9])" + r"[\s\-]?".join(map(re.escape, re.sub(r"[\s\-]", "", model.upper()))) + r"(?![A-Z0-9])"
    if not re.search(pat, title.upper()):
        return None
    tn = norm(title)
    tn += "PS5PLAYSTATION5" if "プレイステーション5" in title or "PLAYSTATION5" in tn else ""   # tên Nhật của PS5
    nm = norm(model)
    miss = [x for x in name_tokens(name) if x not in tn and not x.startswith(nm) and x not in nm]  # FZ55RD2A ~ FZ55RD
    if miss:
        print(f"  bỏ {model}: tên tiệm có {miss} nhưng 価格.com là '{title[:50]}'")
        return None
    m = re.search(r"最安価格\s*([\d,]+)\s*円", t)
    if not m:
        return None
    # 06/12 user: "link kakaku nhiều khi là đồ cũ chứ không phải mới" → dòng tiệm rẻ nhất ghi 中古/未使用/開封/アウトレット/
    # 海外版… thì bỏ (tiệm kai trả giá kai cho hàng MỚI chưa mở, mua bản nội địa)
    row = t[t.find("(最安)"):][:400].split("売り場へ行く")[0]
    # 07/12: câu quảng cáo chung của tiệm 「箱傷等の訳アリ商品も格安販売中！」 ("cũng bán…") không phải tình trạng món này → bỏ trước khi lọc
    row = re.sub(r"[^\s。！!]*商品も[^\s。！!]*(?:販売|取扱|取り扱い)中?[！!]?", " ", row)
    if re.search(r"中古|未使用|開封|アウトレット|展示|訳あり|ジャンク|再生品|整備済|海外|並行輸入|グローバル版|箱(?:潰れ|傷|ダメージ)|B級", row):
        print(f"  bỏ {model}: tiệm rẻ nhất không phải hàng mới nội địa ({row[:80]})")
        return None
    s = re.search(r"\(最安\)\s*(?:[\d,]+\s*円相当\s*)?\S+\s*(在庫あり|在庫なし|お取り寄せ|\S+)\s*(?:店頭販売あり\s*)?(\S+)", t)
    col = re.search(r"\[([^\]]{1,20})\]", title)
    return {"low": int(m[1].replace(",", "")), "stock": s[1] if s else "?", "seller": s[2] if s else "?",
            "title": re.sub(r"\s*価格比較.*", "", title).strip()[:80],
            # 04/12: màu trên 価格.com mà tên tiệm kai không ghi; 09/12: [1TB]/[2TB] là dung lượng, không phải màu
            "color": col[1] if col and col[1] not in name and not re.fullmatch(r"\d+(?:GB|TB)", col[1]) else ""}


def main() -> None:
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 150
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    try:   # 04/12: deal y hệt lần trước (cùng link, giá không rẻ hơn) → không gửi lại Telegram
        prev = {d["url"]: d["low"] for d in json.loads(OUT.read_text(encoding="utf-8")).get("deals", [])}
    except Exception:
        prev = {}
    deals, near, checked = [], [], 0
    for c in candidates(limit):
        try:
            if c["model"] not in cache:
                cache[c["model"]] = kakaku_id(c["model"])
                time.sleep(2)
            kid = cache[c["model"]]
            if not kid:
                continue
            r = kakaku_low(kid, c["model"], c["name"])
            time.sleep(2)
            checked += 1
            if not r:
                continue
            gain = c["best"] - r["low"]
            if r["low"] < 0.6 * c["best"]:          # giá rẻ vô lý (phụ kiện / sai máy / hàng cũ) → bỏ
                continue
            if gain > -0.03 * r["low"]:          # gần hoà vốn → ghi để theo dõi (CEO học)
                near.append({"name": c["name"][:50], "low": r["low"], "best": c["best"], "gain": gain, "url": f"https://kakaku.com/item/{kid}/"})
            if gain >= max(3000, 0.05 * r["low"]):
                deals.append({**c, **r, "gain": gain, "pct": round(100 * gain / r["low"], 1),
                              "url": f"https://kakaku.com/item/{kid}/", "check": gain > 0.2 * r["low"]})
                print(f"+{gain:,} ({deals[-1]['pct']}%) {c['name'][:40]} mua {r['low']:,} ({r['seller']}, {r['stock']}) → kai {c['best']:,}")
        except Exception as ex:
            print(f"lỗi {c['model']}: {str(ex)[:60]}")
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    deals.sort(key=lambda d: -d["gain"])
    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    OUT.write_text(json.dumps({"updated": now, "checked": checked, "deals": deals,
                               "near": sorted(near, key=lambda d: -d["gain"])[:30]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{now}: kiểm {checked} món, {len(deals)} món mua < kai")
    # 06/12: hiện công khai trên bản tin /tin/<ngày>/ (user không xem Telegram); bỏ món nghi sai mẫu/màu
    from radar.notes import put
    put("deals", [{"name": d["name"][:60], "low": d["low"], "best": d["best"], "gain": d["gain"], "pct": d["pct"],
                   "seller": d["seller"], "stock": d["stock"], "shop": SHOP.get(d["shop"], d["shop"]), "url": d["url"]}
                  for d in deals if not d.get("check") and not d.get("color")][:10])
    if "--send" in sys.argv:
        deals = [d for d in deals if d["url"] not in prev or d["low"] < prev[d["url"]]]
        if not deals:
            print("không có deal mới so với lần trước → không gửi")
            return
        lines = [f"💰 <b>Mua rẻ hơn giá kai</b> ({now[5:]}, kiểm {checked} món trên 価格.com)"]
        for d in deals[:10]:
            lines.append(f"• {d['name'][:45]}: mua {d['low']:,}円 ({d['seller']}, {d['stock']}) → kai {d['best']:,}円 "
                         f"({SHOP.get(d['shop'], d['shop'])}) = <b>+{d['gain']:,}</b> ({d['pct']}%)\n  {d['url']}"
                         + (f"\n  ⚠️ 価格.com là màu {d['color']} — hỏi tiệm kai có cùng giá không" if d.get("color") else "")
                         + ("\n  ⚠️ cần kiểm (chênh >20%: đúng mẫu/ngàm/màu?)" if d.get("check") and not d.get("color") else ""))
        lines.append("⚠️ Giá 価格.com có thể chưa gồm ship / hết hàng; kai là giá web tiệm cho hàng mới chưa mở — tự kiểm tra trước khi mua.")
        notify("\n".join(lines))


if __name__ == "__main__":
    main()
