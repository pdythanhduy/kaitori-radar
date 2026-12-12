"""Bản nháp bài X tiếng Nhật 「本日の最高買取価格」 (user OK 12/12/2026).

KHÔNG tự đăng: chỉ in bản nháp + ghi marketing/ceo/x_drafts.md để user duyệt rồi tự đăng.
Số lấy thẳng từ site/data/cat/*.json (giá cao nhất hiện tại, tiệm trả cao nhất, đổi so hôm qua).
Chạy: PYTHONUTF8=1 python marketing/x_draft.py
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from radar.share import SHOP  # noqa: E402

JST = timezone(timedelta(hours=9))
# (nhóm, key, tên ngắn trên bài) — món được hỏi/vào nhiều nhất trên web
PICKS = [
    ("phone", "iPhone 18 Pro Max 256GB", "iPhone18ProMax 256G"),
    ("phone", "iPhone Duo 256GB", "iPhone Duo 256GB"),
    ("game", "model:BEE-S-KB6CA", "Switch2 国内版"),
    ("card", "box:30thcelebration", "ポケカ30th BOX"),
    ("card", "box:インフェルノx", "インフェルノX"),
]
URL = "https://kaitoriprice.com/?utm_source=x&utm_medium=social&utm_campaign=" + ("compare" if "--compare" in sys.argv else "daily_price")  # GPT cố vấn 12/12: gắn UTM để đo X
TAGS = "#買取 #買取価格"


def weight(s: str) -> int:
    """Độ dài theo X: ký tự CJK/全角 = 2, URL = 23."""
    s2 = s.replace(URL, "")
    return sum(2 if ord(c) > 0x2000 else 1 for c in s2) + (23 if URL in s else 0)


CATS = {}


def lines():
    cats, out = CATS, []
    for cat, key, label in PICKS:
        if cat not in cats:
            cats[cat] = {it["key"]: it for it in json.loads((ROOT / f"site/data/cat/{cat}.json").read_text(encoding="utf-8"))}
        it = cats[cat].get(key)
        if not it or not it.get("best"):
            continue
        chg = it.get("chg") or 0
        arrow = f"{'↑' if chg > 0 else '↓'}{abs(chg):,}" if chg else ""
        out.append(f"・{label} {it['best']:,}円{arrow} {SHOP.get(it['best_shop'], it['best_shop'])}")
    return out


def gap_line(cats):
    """GPT cố vấn 12/12: nói rõ 'so sánh thì được thêm bao nhiêu' — món có chênh giữa tiệm lớn nhất trong PICKS."""
    best = None
    for cat, key, label in PICKS:
        it = cats.get(cat, {}).get(key)
        if it and it.get("spread") and it.get("n_shops", 0) >= 3 and (not best or it["spread"] > best[0]):
            best = (it["spread"], label)
    return f"{best[1]}は店により{best[0]:,}円の差💡" if best else ""


def draft() -> str:
    now = datetime.now(JST)
    head = f"【本日の最高買取価格 {now.month}/{now.day} {now:%H}時】"
    body = lines()
    g = gap_line(CATS)
    tail = (g + "\n" if g else "") + f"買取9店を毎時比較👇\n{URL}\n{TAGS}"
    while body and weight("\n".join([head, *body, tail])) > 280:
        body.pop()
    return "\n".join([head, *body, tail])


def draft_compare() -> str:
    """20:30 (cố vấn GPT): so sánh giữa tiệm — món chủ lực có chênh cao nhất−thấp nhất lớn nhất."""
    now = datetime.now(JST)
    lines()  # nạp CATS
    rows = []
    for cat, key, label in PICKS:
        it = CATS.get(cat, {}).get(key)
        if not it or (it.get("n_shops") or 0) < 3:
            continue
        ps = sorted(((p["price"], s) for s, p in it["prices"].items() if p.get("price")), reverse=True)
        if len(ps) >= 3:
            rows.append((ps[0][0] - ps[-1][0], label, ps[0], ps[-1]))
    rows.sort(reverse=True)
    if not rows:
        return ""
    gap, label, hi, lo = rows[0]
    body = [f"【売る前に比較 {now.month}/{now.day}】", label,
            f"最高 {hi[0]:,}円 {SHOP.get(hi[1], hi[1])}", f"最低 {lo[0]:,}円 {SHOP.get(lo[1], lo[1])}",
            f"→ 店選びだけで {gap:,}円の差💡"]
    if len(rows) > 1:
        body.append(f"{rows[1][1]}も {rows[1][0]:,}円差")
    return "\n".join(body + [f"買取9店を毎時比較👇\n{URL}", "※価格は変動します", TAGS])


if __name__ == "__main__":
    d = draft_compare() if "--compare" in sys.argv else draft()
    print(d)
    print(f"\n(độ dài X: {weight(d)}/280)")
    log = ROOT / "marketing/ceo/x_drafts.md"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"\n### {datetime.now(JST):%d/%m %H:%M} (chờ user duyệt)\n```\n{d}\n```\n")
