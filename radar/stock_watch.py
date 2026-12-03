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


RB_URL = ("https://books.rakuten.co.jp/search?sitem=%E3%83%9D%E3%82%B1%E3%83%A2%E3%83%B3%E3%82%AB%E3%83%BC%E3%83%89"
          "%E3%82%B2%E3%83%BC%E3%83%A0%20%E6%8B%A1%E5%BC%B5%E3%83%91%E3%83%83%E3%82%AF&g=006&s=6")  # ポケモンカードゲーム 拡張パック, mới nhất
BAD = ("できない", "切れ", "終了", "売り切れ", "期間外", "停止")
GOOD = ("在庫あり", "予約受付中", "ご注文できます", "通常", "お取り寄せ", "残りわずか")  # 04/12: "販売期間外" bị báo nhầm → chỉ báo khi trạng thái rõ là mua được


def rakuten_pokemon() -> list[dict]:
    """楽天ブックス: box Pokémon (30 gói) + trạng thái. orderable=True khi có nút cho vào giỏ hoặc trạng thái bán được."""
    r = requests.get(RB_URL, headers=UA, timeout=20)
    r.raise_for_status()
    out = []
    for b in re.split(r"<h3", r.text)[1:]:
        a = re.search(r'href="(https://books\.rakuten\.co\.jp/rb/\d+/)[^"]*"[^>]*>(.*?)</a>', b, re.S)
        if not a:
            continue
        name = re.sub(r"<[^>]+>|\s+", " ", html.unescape(a[2])).strip()
        if "ポケモンカード" not in name:
            continue
        st = re.search(r'item__stock"><i[^>]*></i><em>(.*?)</em>', b)
        pr = re.search(r"item__price.*?<span>([\d,]+)</span>", b, re.S)
        status = st[1].strip("* ") if st else ""
        orderable = not any(x in status for x in BAD) and (("かごに入れる" in b) or any(x in status for x in GOOD))
        out.append({"url": a[1], "name": name, "status": status or "(không ghi)", "price": int(pr[1].replace(",", "")) if pr else None,
                    "orderable": orderable})
    return out


# gamenv.net: người dùng báo tiệm đang bán (Yodobashi chặn script nên đọc gián tiếp qua đây)
GAMENV = [("PS5 Pro ヨドバシ", "https://gamenv.net/ps5_yodobashi/"), ("PS5 Pro 販売", "https://gamenv.net/ps5pro_hanbai/"),
          ("PS5 エディオン", "https://gamenv.net/edion_ps5/"), ("PS5 ノジマ", "https://gamenv.net/nojima_ps5/"),
          ("PS5 ヤマダ", "https://gamenv.net/yamada_ps5/")]  # EDION/ノジマ chặn script (01/12) → đọc qua gamenv
# 01/12: user ở Osaka → chỉ báo tin có nhắc khu vực Kansai
OSAKA = r"梅田|大阪|なんば|難波|京都|神戸|三宮|関西|阪|堺|天王寺|あべの|吹田|豊中|枚方|高槻|茨木|守口|門真|東大阪|尼崎|西宮|伊丹|千里|競馬場"
TS = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日 (\d{1,2}):(\d{2})")


def gamenv(url: str) -> list[dict]:
    txt = page_text(url)
    ms = list(TS.finditer(txt))
    out = []
    for k, m in enumerate(ms):
        body = txt[m.end(): ms[k + 1].start() if k + 1 < len(ms) else m.end() + 300]
        body = re.split(r" 返信", body)[0].strip()[:200]
        when = datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), tzinfo=JST)
        out.append({"when": when, "text": body, "id": f"{m[0]}|{body[:40]}"})
    return out


def kai_best(match: str, cat: str = "game") -> int | None:
    try:
        p = Path(__file__).resolve().parent.parent / "site" / "data" / "cat" / f"{cat}.json"
        j = json.loads(p.read_text(encoding="utf-8"))
        items = j if isinstance(j, list) else j.get("items", [])
        hit = sorted([i for i in items if match and match in i["name"] and i.get("n_shops", 0) >= 2], key=lambda i: -i["best"])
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
    # gamenv: tin người dùng báo đang bán, mới trong 6 giờ, chưa báo
    seen = set(state.get("gamenv_seen", []))
    for label, url in GAMENV:
        try:
            cs = gamenv(url)
            fresh = [c for c in cs if datetime.now(JST) - c["when"] < timedelta(hours=6)
                     and re.search(r"販売|入荷|在庫|あり|売って|並", c["text"])
                     and re.search(OSAKA, c["text"]) and c["id"] not in seen
                     and not re.search(r"なし|無し|ない|売り切れ|完売|終了|ません|なかった", c["text"])]  # 04/12: tránh báo tin "không có hàng"
            print(f"{now} gamenv {label}: {len(cs)} tin, mới {len(fresh)}")
            for c in fresh:
                if alert:
                    notify(f"🚨 {label}: {c['when']:%m/%d %H:%M} người dùng báo:\n「{c['text'][:150]}」\n👉 {url}\n(tin cộng đồng, chưa xác minh — tự kiểm tra)")
                seen.add(c["id"])
        except Exception as ex:
            print(f"{now} gamenv {label}: lỗi {str(ex)[:80]} (bỏ qua)")
    state["gamenv_seen"] = sorted(seen)[-300:]
    # box Pokémon trên 楽天ブックス: báo khi món chuyển sang bán được
    try:
        rb = rakuten_pokemon()
        prev = state.get("rakuten_pokemon", {})
        ok = [x for x in rb if x["orderable"]]
        print(f"{now} 楽天ブックス Pokémon: {len(rb)} món, bán được {len(ok)}")
        for x in ok:
            if alert and not prev.get(x["url"]):
                key = re.sub(r"【.*?】|\(.*?\)|ポケモンカードゲーム|スカーレット＆バイオレット|MEGA|拡張パック|強化|ハイクラスパック", " ", x["name"]).split()
                kai = kai_best(key[0], "card") if key else None
                kai_s = f" · kai box cao nhất {kai:,}円" if kai else ""
                pr_s = f"{x['price']:,}円" if x["price"] else "?"
                notify(f"🚨 楽天ブックス CÓ THỂ ĐẶT: {x['name'][:80]}\n{pr_s} · {x['status']}{kai_s}\n👉 {x['url']}\n(bot chỉ báo — tự kiểm tra & tự mua)")
        state["rakuten_pokemon"] = {x["url"]: x["orderable"] for x in rb}
    except Exception as ex:
        print(f"{now} 楽天ブックス: lỗi {str(ex)[:80]} (bỏ qua)")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            run_once(alert=True)
            time.sleep(INTERVAL)
    else:
        run_once(alert=False)
