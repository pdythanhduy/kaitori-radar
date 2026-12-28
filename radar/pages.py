"""Sinh trang HTML tĩnh cho SEO từ site/data (chạy lúc deploy, không commit).

- /p/<slug>/      : 1 trang / sản phẩm có >= 2 tiệm (bảng giá các tiệm, lịch sử giá, món liên quan)
- /c/<cat>/       : 1 trang / nhóm hàng, liệt kê link tới các trang sản phẩm
- /sitemap.xml, /llms.txt

    python -m radar.pages
"""
from __future__ import annotations

import hashlib
import html
import json
import re
_jn = __import__("datetime").datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=9)))
YM = f"【{_jn.year}年{_jn.month}月】"  # 28/12: tháng trong title JA (Yahoo vào /guide/ & /c/; price-base ghi tháng vào tiêu đề)
import shutil
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import sell

SITE = Path(__file__).resolve().parent.parent / "site"
DATA = SITE / "data"
BASE = "https://kaitoriprice.com"
BRAND = "買取プライス"
MIN_SHOPS = 2  # trang 1 tiệm quá mỏng, không có gì để "so sánh"

CAT_JA = {
    "phone": "スマホ・iPhone", "tablet": "タブレット・iPad", "game": "ゲーム機", "card": "トレカ・ポケカBOX",
    "pc": "パソコン", "camera": "カメラ・レンズ", "audio": "オーディオ", "appliance": "家電",
    "watch": "時計", "hobby": "ホビー・フィギュア", "other": "その他",
}
CAT_ORDER = ["phone", "game", "camera", "card", "tablet", "audio", "watch", "pc", "hobby", "appliance", "other"]

e = lambda s: html.escape(str(s or ""), quote=True)
yen = lambda n: f"{int(n):,}円"


def slug(key: str, name: str) -> str:
    s = unicodedata.normalize("NFKC", name).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")
    h = hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]  # ổn định theo key, tránh trùng
    return f"{s}-{h}" if s else h


def series_of(name: str) -> str:
    """'iPhone 16 Pro 256GB' -> 'iPhone 16 Pro' (gom các dung lượng / màu cùng dòng)."""
    n = unicodedata.normalize("NFKC", name)
    n = re.split(r"\s*\d{2,4}\s*(?:GB|TB)\b", n, maxsplit=1, flags=re.I)[0]
    return n.strip()[:40]


def spark_svg(pts: list) -> str:
    if len(pts) < 2:
        return ""
    v = [p[1] for p in pts]
    mn, mx = min(v), max(v)
    r = (mx - mn) or 1
    xy = " ".join(f"{i / (len(v) - 1) * 296 + 2:.1f},{58 - (y - mn) / r * 52:.1f}" for i, y in enumerate(v))
    col = "#16a34a" if v[-1] >= v[0] else "#dc2626"
    return (f'<svg class="hs" viewBox="0 0 300 62" preserveAspectRatio="none" role="img" aria-label="買取価格の推移">'
            f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{xy}"/></svg>')


def _ax(v: float) -> str:
    """Nhãn trục giá gọn: 586000 -> '58.6万', 6600 -> '6,600'."""
    return f"{v / 10000:.1f}万".replace(".0万", "万") if v >= 100000 else f"{int(round(v)):,}"


def chart_svg(pts: list, shops: dict | None = None) -> str:
    """Biểu đồ giá thu mua cao nhất theo ngày (kiểu 価格推移グラフ): trục giá, ngày, đánh dấu cao/thấp nhất."""
    if len(pts) < 2:
        return ""
    W, H, L, R, T, B = 640, 230, 74, 16, 16, 30
    v = [p[1] for p in pts]
    mn, mx = min(v), max(v)
    pad = (mx - mn) * 0.12 or max(mx * 0.01, 1)
    lo, hi = mn - pad, mx + pad
    X = lambda i: L + i / (len(v) - 1) * (W - L - R)
    Y = lambda y: T + (1 - (y - lo) / (hi - lo)) * (H - T - B)
    up = v[-1] >= v[0]
    col = "#16a34a" if up else "#dc2626"
    line = " ".join(f"{X(i):.1f},{Y(y):.1f}" for i, y in enumerate(v))
    area = f"M{X(0):.1f},{H - B} L" + line.replace(" ", " L") + f" L{X(len(v) - 1):.1f},{H - B} Z"
    g = []
    for y in (mx, (mx + mn) / 2, mn) if mx != mn else (mx,):
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(y):.1f}" y2="{Y(y):.1f}" class="gl"/>'
                 f'<text x="{L - 6}" y="{Y(y) + 4:.1f}" text-anchor="end" class="ax">{_ax(y)}</text>')
    md = lambda s: f"{int(s[5:7])}/{int(s[8:10])}"
    xs = sorted({0, (len(v) - 1) // 2, len(v) - 1})
    for i in xs:
        anc = "start" if i == 0 else "end" if i == len(v) - 1 else "middle"
        g.append(f'<text x="{X(i):.1f}" y="{H - 8}" text-anchor="{anc}" class="ax">{md(pts[i][0])}</text>')
    mk = []
    if mx != mn:
        for y, lab, dy in ((mx, "最高", -8), (mn, "最低", 16)):
            i = max(j for j, t in enumerate(v) if t == y)
            anc = "end" if X(i) > W - 90 else "start" if X(i) < L + 40 else "middle"
            mk.append(f'<circle cx="{X(i):.1f}" cy="{Y(y):.1f}" r="3.5" fill="{col}"/>'
                      f'<text x="{X(i):.1f}" y="{Y(y) + dy:.1f}" text-anchor="{anc}" class="mk">{lab} {y:,}円</text>')
    mk.append(f'<circle cx="{X(len(v) - 1):.1f}" cy="{Y(v[-1]):.1f}" r="4.5" fill="#fff" stroke="{col}" stroke-width="2.5"/>')
    tips = "".join(
        f'<circle cx="{X(i):.1f}" cy="{Y(y):.1f}" r="7" class="hp"><title>{p[0]}：{y:,}円'
        f'{"（" + (shops or {}).get(p[2], {}).get("name", p[2]) + "）" if len(p) > 2 and p[2] else ""}</title></circle>'
        for i, (p, y) in enumerate(zip(pts, v)))
    return (f'<svg class="hc" viewBox="0 0 {W} {H}" role="img" aria-label="買取価格の推移グラフ（{pts[0][0]}〜{pts[-1][0]}）">'
            f'{"".join(g)}<path d="{area}" fill="{col}" opacity=".10"/>'
            f'<polyline fill="none" stroke="{col}" stroke-width="2.5" stroke-linejoin="round" points="{line}"/>{"".join(mk)}{tips}</svg>')


def hist_table(pts: list, shops: dict) -> str:
    """Bảng giá từng ngày (mới nhất trước) — để người đọc và Google thấy số cụ thể."""
    rows, prev = [], None
    out = []
    for p in pts:
        d = p[1] - prev if prev is not None else None
        out.append((p, d))
        prev = p[1]
    for p, d in reversed(out[-14:]):
        sn = shops.get(p[2], {}).get("name", p[2]) if len(p) > 2 and p[2] else ""
        dc = "" if not d else f'<span class="{"up" if d > 0 else "dn"}">{"+" if d > 0 else "−"}{abs(d):,}</span>'
        rows.append(f"<tr><td>{p[0]}</td><td class=\"p\">{yen(p[1])}</td><td class=\"d\">{dc or '±0'}</td><td><small>{e(sn)}</small></td></tr>")
    return ('<details class="hd-t"><summary>日別の最高買取価格（直近14日）</summary><table class="pt"><thead><tr><th>日付</th>'
            f'<th>最高買取価格</th><th>前日比</th><th>最高値の店</th></tr></thead><tbody>{"".join(rows)}</tbody></table></details>')


def change_n(it: dict, hist: list, days: int = 7):
    """(chênh yên, %) giữa giá cao nhất hiện tại và ~N ngày trước; None nếu thiếu dữ liệu hoặc trông vô lý."""
    if len(hist) < 3:
        return None
    last = datetime.strptime(hist[-1][0], "%Y-%m-%d")
    cut = (last - timedelta(days=days)).strftime("%Y-%m-%d")
    old = [p for p in hist if p[0] <= cut]
    base = old[-1][1] if old else hist[0][1]
    if base <= 0:
        return None
    d = it["best"] - base
    pct = d / base * 100
    if abs(pct) > 40:  # nhảy quá mạnh thường là lỗi ghép tên/tiệm lạ — bỏ
        return None
    return d, pct


# 23/12: thử nghiệm GSC — 10 URL /p/ "đã thu thập – chưa lập chỉ mục" còn tồn tại, xen kẽ theo thứ tự GSC:
# 5 URL thêm đoạn tóm tắt biến động giá 7/30 ngày; 5 đối chứng giữ nguyên (ipad-pro-13…03f8db, iphone-7-plus-128gb-1ccfd4,
# iphone-11-256gb-8bca88, xperia-10-iv-sog07-3edece, iphone-se-128gb-d89a85). Xem lại GSC 05/01.
MOVE_TEST = {"30th-celebration-box-299b30", "xiaomi-pad-7-pro-8gb-128gb-vhu5388jp-60b67b", "iphone-12-pro-max-512gb-e29a34",
             "aquos-sense3-shv45-2ff497", "aquos-zero5g-basic-a002sh-abe4f3"}
MOVE_CONTROL = {"ipad-pro-13-wi-fi-256gb-mdyk4j-a-2025-03f8db", "iphone-7-plus-128gb-1ccfd4", "iphone-11-256gb-8bca88",
                "xperia-10-iv-sog07-3edece", "iphone-se-128gb-d89a85"}


def move_summary(it: dict, hist: list, shops: dict) -> str:
    """Đoạn văn ngắn, riêng cho từng món: giá 7/30 ngày trước, cao/thấp 30 ngày, số lần đổi tiệm dẫn đầu."""
    if len(hist) < 3:
        return ""
    last = datetime.strptime(hist[-1][0], "%Y-%m-%d")
    h30 = [p for p in hist if p[0] >= (last - timedelta(days=30)).strftime("%Y-%m-%d")]
    parts = []
    for days, lb in ((7, "7日前"), (30, "30日前")):
        c = change_n(it, hist, days)
        if c:
            d, pct = c
            parts.append(f"{lb}と比べて{'±0円' if d == 0 else f'{d:+,}円（{pct:+.1f}%）'}")
    hi = max(h30, key=lambda p: p[1]); lo = min(h30, key=lambda p: p[1])
    sw = sum(1 for a, b in zip(h30, h30[1:]) if len(a) > 2 and len(b) > 2 and a[2] and b[2] and a[2] != b[2])
    lead = sorted({p[2] for p in h30 if len(p) > 2 and p[2]})
    txt = (f"{e(it['name'])}の最高買取価格は現在{yen(it['best'])}で、" + ("、".join(parts) + "です。" if parts else "")
           + (f"直近30日の最高は{hi[0]}の{yen(hi[1])}、最低は{lo[0]}の{yen(lo[1])}。" if hi[1] != lo[1]
              else f"直近30日は{yen(hi[1])}で変動していません。"))
    if lead:
        names = "・".join(shops.get(x, {}).get("name", x) for x in lead[:4])
        txt += f"この期間に最高値をつけた店は{names}" + (f"で、首位は{sw}回入れ替わりました。" if sw else "です。")
    return f'<section><h2>価格の動き（7日・30日）</h2><p class="lead">{txt}</p></section>'


NO_SPREAD = {"keitaigod"}  # giá "新品上限"/lệch hẳn mặt bằng → làm sai bảng chênh lệch


def _spread(i: dict) -> int:
    ps = [p["price"] for s, p in i["prices"].items() if s not in NO_SPREAD]
    return max(ps) - min(ps) if len(ps) >= 2 else 0


def rankings(items: list, hist: dict, n: int = 10, overall: bool = False) -> dict:
    # chỉ món nhiều tiệm thu (= hàng được giao dịch nhiều), tránh món rẻ/lẻ 1–2 tiệm nhảy % ảo
    ms, mb = (4, 15000) if overall else (3, 5000)
    """4 bảng xếp hạng từ dữ liệu thật: giá cao, tăng/giảm 7 ngày (%), chênh lệch giữa các tiệm."""
    its = [i for i in items if i.get("n_shops", len(i["prices"])) >= MIN_SHOPS and i.get("_slug")]
    ch = []
    for i in its:
        if i["best"] < mb or i.get("n_shops", len(i["prices"])) < ms:
            continue
        c = change_n(i, hist.get(i["key"], []))
        if c and abs(c[0]) >= 500:
            ch.append((i, *c))
    return {
        "high": [] if overall else sorted(its, key=lambda i: -i["best"])[:n],
        "up": [x for x in sorted(ch, key=lambda x: -x[2]) if x[1] > 0][:n],
        "down": [x for x in sorted(ch, key=lambda x: x[2]) if x[1] < 0][:n],
        "spread": [i for i in sorted(its, key=lambda i: -_spread(i)) if _spread(i) > 0][:n],
    }


RK_LAB = {
    "ja": {"high": ("💰 高価買取ランキング", "最高買取価格が高い順"),
           "up": ("📈 値上がりランキング（7日間）", "最高買取価格の上昇率"),
           "down": ("📉 値下がりランキング（7日間）", "最高買取価格の下落率"),
           "spread": ("💡 店舗間の価格差ランキング", "売る店で差が大きい商品")},
    "vi": {"high": ("💰 Giá thu mua cao nhất", "món được tiệm trả giá cao nhất"),
           "up": ("📈 Tăng giá mạnh nhất 7 ngày", "% tăng của giá thu mua cao nhất"),
           "down": ("📉 Giảm giá mạnh nhất 7 ngày", "% giảm của giá thu mua cao nhất"),
           "spread": ("💡 Bán sai tiệm mất nhiều nhất", "chênh lệch giữa tiệm trả cao nhất và thấp nhất")},
}


def rank_html(rk: dict, shops: dict, lang: str = "ja", h: str = "h2") -> str:
    lab = RK_LAB[lang]
    href = (lambda i: f'/p/{i["_slug"]}/') if lang == "ja" else (lambda i: "/vi/?q=" + _q(i["name"]))
    sn = lambda i: e(shops.get(i["best_shop"], {}).get("name", i["best_shop"]))
    secs = []
    for k in ("high", "up", "down", "spread"):
        rows = rk.get(k) or []
        if not rows:
            continue
        lis = []
        for r, x in enumerate(rows, 1):
            i = x[0] if isinstance(x, tuple) else x
            if k in ("up", "down"):
                val = f'<b class="{"up" if x[1] > 0 else "dn"}">{"+" if x[1] > 0 else "−"}{abs(x[2]):.1f}%</b><small>{"+" if x[1] > 0 else "−"}{abs(x[1]):,}円 → {yen(i["best"])}</small>'
            elif k == "spread":
                val = f'<b>{yen(_spread(i))}</b><small>{"最高" if lang == "ja" else "cao nhất"} {yen(i["best"])}</small>'
            else:
                val = f'<b>{yen(i["best"])}</b><small>{sn(i)}</small>'
            lis.append(f'<li><span class="rn r{r}">{r}</span><a href="{e(href(i))}">{e(i["name"])}</a><span class="rv">{val}</span></li>')
        secs.append(f'<section class="rk"><{h}>{lab[k][0]}</{h}><p class="rks">{lab[k][1]}</p><ol class="rkl">{"".join(lis)}</ol></section>')
    return f'<div class="rkg">{"".join(secs)}</div>'


def ranking_pages(all_items: dict, all_hist: dict, shops: dict, updated: str) -> list:
    """/ranking/ (JA) và /vi/xep-hang/ (VI): bảng xếp hạng toàn bộ + theo danh mục."""
    flat = [i for c in CAT_ORDER for i in all_items.get(c, [])]
    hist = {k: v for c in CAT_ORDER for k, v in all_hist.get(c, {}).items()}
    rk_all = rankings(flat, hist, overall=True)
    cats = [c for c in CAT_ORDER if any(i.get("_slug") for i in all_items.get(c, []))]
    # JA
    per = "".join(f'<section class="rkc"><h2 id="{c}">{e(CAT_JA[c])}</h2>{rank_html(rankings(all_items[c], all_hist.get(c, {}), 5), shops, "ja", "h3")}'
                  f'<p class="cta"><a href="/c/{c}/">{e(CAT_JA[c])}の全商品を見る →</a></p></section>' for c in cats)
    toc = " ".join(f'<a href="#{c}">{e(CAT_JA[c])}</a>' for c in cats)
    body = f"""<nav class="bc"><a href="/">トップ</a> › 買取価格ランキング</nav>
<h1>買取価格ランキング</h1>
<p class="lead">大手買取店の新品・未開封の買取価格（毎時取得）から作成したランキングです。値上がり・値下がりは各商品の最高買取価格を約7日前と比較しています。</p>
<p class="upd">最終更新：{e(updated)} JST</p>
<h2>全カテゴリ</h2>{rank_html(rk_all, shops, "ja", "h3")}
<h2>カテゴリ別ランキング</h2><p class="toc">{toc}</p>{per}
<p class="cta"><a href="/vi/xep-hang/" hreflang="vi">ベトナム語版のランキングを見る →</a></p>"""
    ld = [crumbs([("トップ", "/"), ("買取価格ランキング", "/ranking/")])]
    out = SITE / "ranking"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "index.html").write_text(page("買取価格ランキング｜値上がり・値下がり・高価買取 - " + BRAND,
                                         "iPhone・ゲーム機・ポケカBOXなどの買取価格ランキング。高価買取、7日間の値上がり・値下がり、店舗間の価格差を毎時更新。",
                                         "/ranking/", body, ld, updated), encoding="utf-8")
    # VI
    CAT_VI = {"phone": "Điện thoại", "tablet": "Máy tính bảng", "game": "Máy game", "card": "Thẻ Pokémon / TCG",
              "pc": "Máy tính", "camera": "Máy ảnh", "audio": "Tai nghe / loa", "appliance": "Đồ điện tử",
              "watch": "Đồng hồ", "hobby": "Mô hình / đồ chơi", "other": "Khác"}
    per = "".join(f'<section class="rkc"><h2 id="{c}">{e(CAT_VI[c])}</h2>{rank_html(rankings(all_items[c], all_hist.get(c, {}), 5), shops, "vi", "h3")}</section>' for c in cats)
    toc = " ".join(f'<a href="#{c}">{e(CAT_VI[c])}</a>' for c in cats)
    body = f"""<nav class="bc"><a href="/vi/">Trang chủ</a> › Bảng xếp hạng</nav>
<article lang="vi"><h1>🏆 Bảng xếp hạng giá thu mua</h1>
<p class="lead">Lấy từ giá thu mua hàng mới (chưa mở hộp) của 9 tiệm kaitori, cập nhật mỗi giờ. "Tăng/giảm 7 ngày" là so giá cao nhất hiện tại với khoảng 7 ngày trước. Giá đã qua, không phải dự báo.</p>
<p class="upd">Cập nhật: {e(updated)} (giờ Nhật)</p>
<h2>Tất cả danh mục</h2>{rank_html(rk_all, shops, "vi", "h3")}
<h2>Theo danh mục</h2><p class="toc">{toc}</p>{per}
<p class="cta"><a href="/vi/">So giá 9 tiệm cho mọi món →</a></p></article>"""
    out = SITE / "vi" / "xep-hang"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    html_vi = page("Bảng xếp hạng giá thu mua ở Nhật｜tăng, giảm, cao nhất - Kaitori Price",
                   "Món nào đang được tiệm kaitori ở Nhật trả giá cao nhất, tăng/giảm mạnh nhất 7 ngày, bán sai tiệm mất nhiều nhất. Cập nhật mỗi giờ.",
                   "/vi/xep-hang/", body, [], updated).replace('<html lang="ja">', '<html lang="vi">', 1)
    (out / "index.html").write_text(html_vi, encoding="utf-8")
    return [("/ranking/", "hourly"), ("/vi/xep-hang/", "hourly")]


def page(title: str, desc: str, path: str, body: str, ld: list, updated: str, noindex: bool = False) -> str:
    url = BASE + path
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex,follow">' + chr(10) if noindex else ''}<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/icon-512.png">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon-96.png" sizes="96x96" type="image/png">
<link rel="icon" href="/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#334155">
<link rel="stylesheet" href="/page.css?v=15">
<script src="/ga.js?v=18"></script>
{lds}
</head>
<body>
<header class="hd"><a class="logo" href="/"><img src="/logo-64.png" alt="" width="28" height="28">{BRAND}</a><a class="hd-cta" href="/">全商品を比較 →</a></header>
<main>
{body}
</main>
<footer class="ft">
<nav>{" ".join(f'<a href="/c/{c}/">{e(CAT_JA[c])}</a>' for c in CAT_ORDER)} <a href="/ranking/">ランキング</a> <a href="/news/">毎日の買取価格</a> <a href="/guide/">買取ガイド</a> <a href="/vi/" hreflang="vi">ベトナム語版</a> <a href="/guide/vi/" hreflang="vi">ベトナム語ガイド</a> <a href="/tin/" hreflang="vi">ベトナム語の価格ニュース</a></nav>
<p>価格は各買取店の公開ページから自動取得（最終更新 {e(updated)} JST）。実際の買取額は状態・時期により変わります。必ず各店舗でご確認ください。</p>
<p>© {BRAND} · <a href="/">kaitoriprice.com</a></p>
</footer>
</body>
</html>
"""


def crumbs(items: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p}
                                for i, (n, p) in enumerate(items)]}


from urllib.parse import quote as _q
_MOSHIMO = {"楽天市場": (5876750, 54, 54, 616, "https://search.rakuten.co.jp/search/mall/{}/"),
            "Yahoo!ショッピング": (5876756, 1225, 1925, 18502, "https://shopping.yahoo.co.jp/search?p={}")}


def buy_html(it, name):
    """Nút mua hàng mới (もしもアフィリエイト), ghi rõ PR theo quy định ステマ."""
    q = re.sub(r"[【\[(（][^】\])）]*[】\])）]", " ", it["key"].split("|")[0] if it["key"].startswith("iPhone") else name)
    q = re.sub(r"\s+", " ", q).strip()[:60]
    links = []
    for label, (a, p, pc, pl, u) in _MOSHIMO.items():
        href = f"https://af.moshimo.com/af/c/click?a_id={a}&p_id={p}&pc_id={pc}&pl_id={pl}&url={_q(u.format(_q(q)), safe='')}"
        links.append(f'<a href="{e(href)}" target="_blank" rel="sponsored nofollow noopener">{label}</a>')
    return f'<p class="buy"><span class="pr">PR</span> 新品を探す：{" ".join(links)}</p>'


_AFF = None


def aff_html(it: dict) -> str:
    """26/12 (user: kiếm tiền): link A8 宅配買取 theo nhóm hàng trên trang /p/ (trước chỉ có trong app).
    Lấy từ site/promos.json → inline; nhiều chương trình thì chọn cố định theo key. Ghi rõ PR (ステマ規制)."""
    global _AFF
    if _AFF is None:
        try:
            _AFF = json.loads((SITE / "promos.json").read_text(encoding="utf-8")).get("inline", {})
        except Exception:
            _AFF = {}
    a = _AFF.get(it.get("cat"))
    if not a:
        return ""
    if isinstance(a, list):
        a = a[int(hashlib.md5(it["key"].encode()).hexdigest(), 16) % len(a)]
    if not a.get("a8mat"):
        return ""
    lead = "カメラは宅配買取でも：" if it.get("cat") == "camera" else "店に行けないなら宅配買取："
    return (f'<p class="aff"><span class="pr">PR</span> {lead}<a href="https://px.a8.net/svt/ejp?a8mat={e(a["a8mat"])}" '
            f'target="_blank" rel="sponsored nofollow noopener">{e(a["name"])} →</a>'
            f'<img src="{e(a["px"])}?a8mat={e(a["a8mat"])}" width="1" height="1" alt="" loading="lazy"></p>')


def indexable(it: dict) -> bool:
    """20/11: Search Console — 2.208 trang 'đã phát hiện, chưa lập chỉ mục', số trang được index giảm 112 → 59.
    Trang /p/ chỉ 2–3 tiệm na ná nhau → noindex (vẫn follow link), bỏ khỏi sitemap; Google dồn sức cho trang tốt.
    Giữ index: >= 4 tiệm, hoặc iPhone (Google vẫn có lượt hiển thị cho 'iphone11promax買取'…).
    26/12 (user duyệt "dọn trang mỏng"): iPhone chỉ 2 tiệm (60 trang, phần lớn đời 6–14) → noindex; iPhone cần ≥3 tiệm.
    10 URL thí nghiệm GSC (MOVE_TEST/MOVE_CONTROL) luôn giữ index để so sánh không lệch."""
    n = it.get("n_shops", len(it.get("prices", {})))
    if it.get("_slug") in MOVE_TEST | MOVE_CONTROL:
        return True
    return n >= 4 or ("iphone" in it["name"].lower() and n >= 3)


PRIORITY_GUIDES = {
    ("phone", "iPhone 18 Pro Max 256GB"): "iphone-18-kaitori",
    ("phone", "iPhone 18 Pro Max 512GB"): "iphone-18-kaitori",
    ("phone", "iPhone 18 Pro 256GB"): "iphone-18-kaitori",
    ("phone", "iPhone Duo 256GB"): "iphone-18-kaitori",
    ("phone", "iPhone 17 Pro Max 256GB"): "iphone-17-kaitori",
    ("audio", "model:MFHP4J/A"): "airpods-kaitori",
    ("game", "model:BEE-S-KB6AA"): "switch2-kaitori",
    ("game", "model:BEE-S-KB6CA"): "switch2-kaitori",
    ("tablet", "model:MD4G4J/A"): "ipad-kaitori",
    ("card", "box:30thcelebration"): "pokeca-box-kaitori",
}


def product_page(it: dict, shops: dict, hist: list, related: list, updated: str) -> str:
    cat, name = it["cat"], it["name"]
    rows = sorted(it["prices"].items(), key=lambda kv: -kv[1]["price"])
    best_name = shops.get(it["best_shop"], {}).get("name", it["best_shop"])
    low = rows[-1][1]["price"]
    gap = it["best"] - low
    title = f"{name} 買取価格比較｜最高{yen(it['best'])}（{best_name}）- {BRAND}"
    guide = PRIORITY_GUIDES.get((cat, it["key"]))
    if guide:
        title = f"{name} 買取価格比較｜新品・未開封を{it['n_shops']}店で比較 - {BRAND}"
    desc = (f"{name}の新品・未開封買取価格を{it['n_shops']}店で比較。最高は{best_name}の{yen(it['best'])}"
            + (f"、最安店との差は{yen(gap)}。" if gap > 0 else "。")
            + "毎時更新・価格推移グラフ付き。")
    trs = []
    quotes = []
    for i, (sid, p) in enumerate(rows):
        sn = shops.get(sid, {}).get("name", sid)
        note = p.get("note", "").strip()
        if p.get("min") and p["min"] != p["price"]:
            note = f"色により{yen(p['min'])}〜"
        href = p["url"] + ("#:~:text=" + _q(p["n"].strip(), safe="").replace("-", "%2D") if p.get("n") else "")
        quotes.append((sid, sn, p, href))
        trs.append(f'<tr class="{"top" if i == 0 else ""}"><td><a href="{e(href)}" target="_blank" rel="noopener nofollow">{e(sn)}</a>'
                   f'{f"<small>{e(note[:40])}</small>" if note else ""}</td><td class="p">{yen(p["price"])}</td>'
                   f'<td class="d">{"最高" if i == 0 else "−" + format(it["best"] - p["price"], ",")}</td></tr>')
    hpts = hist[-60:]
    hv = [p[1] for p in hpts]
    hist_html = ""
    chg_txt = f" / 前日比 {it['chg']:+,}円" if it.get("chg") else ""
    if len(hpts) >= 2:
        hist_html = (f'<section><h2>買取価格の推移グラフ</h2>{chart_svg(hpts, shops)}'
                     f'<p class="hm">{e(hpts[0][0])} 〜 {e(hpts[-1][0])}：最高 {yen(max(hv))} / 最低 {yen(min(hv))}'
                     f'{chg_txt}</p>{hist_table(hpts, shops)}</section>')
    move_html = move_summary(it, hist, shops) if it.get("_slug") in MOVE_TEST else ""
    # 24/12 (gợi ý cố vấn GPT): 1 câu tóm tắt dễ trích dẫn — ngày, khoảng giá, số tiệm, tiệm cao nhất.
    # Không áp cho 10 URL thí nghiệm GSC (MOVE_TEST + MOVE_CONTROL) để giữ đối chứng sạch.
    quote_line = ""
    if it.get("_slug") not in MOVE_TEST | MOVE_CONTROL and len(rows) >= 2:
        quote_line = (f"{e((updated or '')[:10])}時点の買取相場は{yen(low)}〜{yen(it['best'])}（{it['n_shops']}店）で、"
                      f"最高値は{e(best_name)}です。")
    rel_html = ""
    if related:
        rel_html = "<section><h2>関連商品の買取価格</h2><ul class=\"rel\">" + "".join(
            f'<li><a href="/p/{r["_slug"]}/">{e(r["name"])}</a><b>{yen(r["best"])}</b></li>' for r in related) + "</ul></section>"
    sell_panel = sell.render(it, quotes, e, yen)
    quick_shop = ""
    if guide:
        _, shop_name, offer, href = next(quote for quote in quotes if quote[0] == it["best_shop"])
        _, next_shop, next_offer, _ = next(quote for quote in quotes if quote[0] != it["best_shop"])
        difference = offer["price"] - next_offer["price"]
        next_label = f"最高値との差 {yen(difference)}" if difference else "同額の最高値"
        checked = offer.get("ts") or updated
        color_note = f"色により{yen(offer['min'])}〜" if 0 < (offer.get("min") or 0) < offer["price"] else ""
        quick_shop = f"""<div class="quick-shop">
<small>新品・未開封{f' · {color_note}' if color_note else ''}{f' · {e(checked)} JST 更新' if checked else ''}</small>
<a class="sbest" href="{e(href)}" target="_blank" rel="noopener nofollow"><span><b>{e(shop_name)}</b>で価格を確認</span> <span aria-hidden="true">↗</span></a>
<div class="quick-compare"><span>次の候補：{e(next_shop)} <b>{yen(next_offer['price'])}</b>（{next_label}）</span>
<a href="#shop-prices">全{it['n_shops']}店の買取価格</a></div>
</div>"""
    body = f"""<nav class="bc"><a href="/">トップ</a> › <a href="/c/{cat}/">{e(CAT_JA.get(cat, cat))}</a> › {e(name)}</nav>
<h1>{e(name)} 買取価格比較</h1>
<div class="sum"><div><span class="lb">最高買取価格</span><b class="big">{yen(it['best'])}</b><span class="sh">{e(best_name)}</span></div>
{f'<div class="gap">売る店で最大 <b>{yen(gap)}</b> の差</div>' if gap > 0 else ''}{quick_shop}</div>
<p class="lead">{e(name)}（新品・未開封）の買取価格を大手買取店{it['n_shops']}店で比較しました。価格は高い順です。{quote_line}</p>
<table class="pt" id="shop-prices"><thead><tr><th>買取店</th><th>買取価格</th><th>差額</th></tr></thead><tbody>{''.join(trs)}</tbody></table>
<p class="upd">最終更新：{e(updated)} JST（毎時自動更新）</p>
{sell_panel}
{aff_html(it)}
{move_html}{hist_html}
{buy_html(it, name)}
{f'<p><a href="/guide/{guide}/">関連モデル・仕様別の買取価格を見る →</a></p>' if guide else ''}
<p class="cta"><a href="/?q={e(series_of(name))}">「{e(series_of(name))}」の全モデルを比較する →</a></p>
{rel_html}
<section class="vi" lang="vi" data-vi-summary hidden><h2>Tiếng Việt</h2><p>Giá thu mua <b>{e(name)}</b> (hàng mới, chưa mở hộp) tại {it['n_shops']} tiệm kaitori ở Nhật. Cao nhất: <b>{yen(it['best'])}</b> tại {e(best_name)}{f", chênh lệch giữa các tiệm tới {yen(gap)}" if gap > 0 else ""}. Cập nhật mỗi giờ.</p></section>"""
    ld = [crumbs([("トップ", "/"), (CAT_JA.get(cat, cat), f"/c/{cat}/"), (name, f"/p/{it['_slug']}/")])]
    return page(title, desc, f"/p/{it['_slug']}/", body, ld, updated, noindex=not indexable(it))


def cat_page(cat: str, its: list, n_all: int, updated: str, rk_html: str = "") -> str:
    label = CAT_JA.get(cat, cat)
    title = f"{label}の買取価格比較{YM}｜大手買取店を毎時比較 - {BRAND}"  # 28/12 tháng trong title (Yahoo)
    top = its[0] if its else None
    desc = (f"{label}の新品買取価格を大手買取店で一括比較。{len(its)}商品の最高買取価格と店舗間の差額を毎時更新。"
            + (f"例：{top['name']} 最高{yen(top['best'])}。" if top else ""))
    groups: dict[str, list] = {}
    for it in its:
        groups.setdefault(series_of(it["name"]) or it["name"], []).append(it)
    secs = []
    for g, lst in groups.items():
        lis = "".join(f'<li><a href="/p/{i["_slug"]}/">{e(i["name"])}</a><b>{yen(i["best"])}</b><small>{i["n_shops"]}店</small></li>' for i in lst)
        secs.append(f"<section><h2>{e(g)}</h2><ul class=\"rel\">{lis}</ul></section>")
    card_links = ""
    if cat == "card" and any(i["key"].startswith("box:") and i["n_shops"] >= 3 for i in its):
        card_links = ('<nav class="toc" aria-label="ポケモンカードのガイド">'
                      '<a href="/guide/pokeca-box-kaitori/">ポケカBOXの買取価格・シュリンク条件</a>'
                      '<a href="/guide/pokemon-lottery/">ポケカの抽選・販売カレンダー</a></nav>')
    # 14/12: /c/game (12 lượt xem/7 ngày) và /c/phone chưa có link tới guide JP cùng chủ đề (chỉ /c/card có) → thêm link ngữ cảnh cho SEO
    GUIDE_LINKS = {
        "phone": [("iphone-18-kaitori", "iPhone 18 Pro・Pro Max・Duoを一番高く売る方法"), ("iphone-17-kaitori", "iPhone 17・Air・16 買取価格比較")],
        "game": [("switch2-kaitori", "Nintendo Switch 2 買取価格比較"), ("ps5-kaitori", "PS5・PS5 Pro 買取価格比較")],
        "tablet": [("ipad-kaitori", "iPad 買取価格比較")],
        "audio": [("airpods-kaitori", "AirPods Pro 3 買取価格比較")],
    }
    if cat in GUIDE_LINKS:
        card_links = (f'<nav class="toc" aria-label="{e(label)}のガイド">'
                      + "".join(f'<a href="/guide/{s}/">{e(t)}</a>' for s, t in GUIDE_LINKS[cat])
                      + '</nav>')
    body = f"""<nav class="bc"><a href="/">トップ</a> › {e(label)}</nav>
<h1>{e(label)}の買取価格比較</h1>
<p class="lead">{e(label)}（新品・未開封）{n_all:,}商品のうち、複数店で比較できる{len(its):,}商品の最高買取価格です。絞り込み・並び替えは<a href="/?c={cat}">比較ツール</a>で。</p>
<p class="upd">最終更新：{e(updated)} JST</p>
{card_links}
{f'<h2>{e(label)}の買取価格ランキング</h2>{rk_html}<p class="cta"><a href="/ranking/">全カテゴリのランキング →</a></p><h2>全商品一覧</h2>' if rk_html else ''}
{''.join(secs)}"""
    ld = [crumbs([("トップ", "/"), (label, f"/c/{cat}/")])]
    return page(title, desc, f"/c/{cat}/", body, ld, updated)



VI_TITLE = "Kaitori Price｜So sánh giá thu mua iPhone, máy game, thẻ Pokémon ở Nhật"
VI_DESC = ("So sánh giá thu mua hàng mới (chưa mở hộp) tại 9 tiệm kaitori lớn ở Nhật, cập nhật mỗi giờ: iPhone, PS5, Switch, "
           "hộp thẻ Pokémon, máy ảnh. Biết ngay tiệm nào trả cao nhất trước khi bán. Miễn phí.")


POP_QUOTA = {"phone": 10, "game": 5, "card": 6, "tablet": 3, "audio": 3, "camera": 3}


def pop_links(all_items: dict) -> int:
    """12/12 (cố vấn GPT): trang chủ không có link nào tới /p/ → Google ít crawl trang sản phẩm.
    Chèn ~30 link trang sản phẩm chủ lực (được index, nhiều tiệm nhất) vào chân trang chủ, giữa <!--pop--> và <!--/pop-->."""
    picks = []
    for cat, k in POP_QUOTA.items():
        its = [i for i in all_items.get(cat, []) if i.get("_slug") and indexable(i)]
        its.sort(key=lambda i: ((cat, i["key"]) not in PRIORITY_GUIDES, -(i.get("n_shops") or 0), -(i.get("best") or 0)))
        picks += its[:k]
    links = " · ".join(f'<a href="/p/{i["_slug"]}/">{e(i["name"])}</a>' for i in picks)
    fp = SITE / "index.html"
    s = fp.read_text(encoding="utf-8")
    s2 = re.sub(r"<!--pop-->.*?<!--/pop-->", lambda m: f"<!--pop-->{links}<!--/pop-->", s, count=1, flags=re.S)
    if s2 != s:
        fp.write_text(s2, encoding="utf-8")
    return len(picks)


def build_vi():
    """/vi/: bản trang chủ có tiêu đề/mô tả/ảnh xem trước tiếng Việt (Facebook, Zalo không chạy JS nên cần HTML riêng)."""
    s = (SITE / "index.html").read_text(encoding="utf-8")
    rep = [(r"<html lang=\"[a-z]+\">", '<html lang="vi">'),
           (r"<title>[^<]*</title>", f"<title>{e(VI_TITLE)}</title>"),
           (r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{BASE}/vi/">'),
           (r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{BASE}/vi/">'),
           (r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(VI_TITLE)}">'),
           (r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(VI_DESC)}">'),
           (r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(VI_DESC)}">')]
    for a, b in rep:
        s, n = re.subn(a, lambda m, b=b: b, s, count=1)
        assert n == 1, a
    # 10/11: hàng chip "🔥 Hay xem" (id="qpick") — nhãn tiếng Việt, link về /vi/?q= (vì <base href="/"> làm ./?q= thành trang JP)
    s = s.replace("🔥 よく見られる:", "🔥 Hay xem:", 1)
    s = re.sub(r'(<div class="wrap qpick" id="qpick">.*?</div>)',
               lambda m: m.group(1).replace('href="./?q=', 'href="/vi/?q='), s, count=1, flags=re.S)
    s = s.replace('<meta property="og:type" content="website">',
                  '<meta property="og:type" content="website">\n<meta property="og:locale" content="vi_VN">', 1)
    out = SITE / "vi"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(s, encoding="utf-8")


def today_json(all_items: dict, all_hist: dict, updated: str) -> dict:
    """site/data/today.json dùng chung cho trang chủ tiếng Việt và tiếng Nhật.

    Lịch sử giá chỉ có 1 điểm/ngày (điểm hôm nay = giá hiện tại) → so với điểm của ĐÚNG ngày hôm qua; món thiếu điểm
    hôm qua (mới có, ngày nghỉ quét…) thì bỏ, không coi là 0. File nhỏ (~vài KB) để trang chủ khỏi tải hist 1,5MB."""
    from .guides import ev_id, load_events, pokemon_event_ja
    today = (updated or "")[:10]
    try:
        yday = (datetime.fromisoformat(today) - timedelta(days=1)).date().isoformat()
    except ValueError:
        yday = ""
    hist = all_hist.get("phone", {})
    mv = []
    for it in all_items.get("phone", []):
        if not it["key"].startswith("iPhone") or it.get("n_shops", 0) < 3 or not it.get("best"):
            continue
        pts = hist.get(it["key"], [])
        prev = [p for p in pts if p[0] == yday]
        if not pts or pts[-1][0] != today or not prev:
            continue
        d = it["best"] - prev[-1][1]
        if abs(d) < 1000:
            continue
        p = it["prices"].get(it["best_shop"], {})
        mover = {"id": f"phone|{it['key']}", "name": it["name"].strip(), "best": it["best"], "d": d, "prev": prev[-1][1],
                 "shop": it["best_shop"], "ts": p.get("ts", updated), "n": it["n_shops"]}
        if it["key"] in sell.PILOT and it.get("_slug"):
            mover["sell_url"] = f"/p/{it['_slug']}/#sell-today"
        mv.append(mover)
    mv.sort(key=lambda x: (-abs(x["d"]), -x["best"]))
    evs = []
    for x in load_events(today):
        if (x.get("cat") or "pokemon") != "pokemon":
            continue
        evs.append({"id": ev_id(x), "kind": x.get("kind", ""), "date": x.get("date", ""), "end": x.get("end", ""),
                    "time": x.get("time", ""), "end_time": x.get("end_time", ""), "title": x.get("title", ""), "where": x.get("where", ""),
                    "title_ja": pokemon_event_ja(x), "where_ja": x.get("where_ja", ""),
                    "src": x.get("src", ""), "official": bool(x.get("confirmed", True))})
    return {"updated": updated, "today": today, "yday": yday, "movers": mv[:6], "events": evs[:20]}


def build() -> int:
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    shops, updated = idx.get("shops", {}), idx.get("updated", "")
    all_items: dict[str, list] = {}
    all_hist: dict[str, dict] = {}
    for d in ("p", "c", "guide", "tin", "news"):
        shutil.rmtree(SITE / d, ignore_errors=True)
    urls: list[tuple[str, str]] = []
    lastmod = (updated or datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d"))[:10]
    n_pages = 0
    cats_present = []
    seen: set[str] = set()
    for cat in CAT_ORDER:
        fp = DATA / "cat" / f"{cat}.json"
        if not fp.exists():
            continue
        items = json.loads(fp.read_text(encoding="utf-8"))
        all_items[cat] = items
        hp = DATA / "hist" / f"{cat}.json"
        hist = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {}
        all_hist[cat] = hist
        its = [i for i in items if i.get("n_shops", len(i["prices"])) >= MIN_SHOPS]
        for it in its:
            s = slug(it["key"], it["name"])
            while s in seen:
                s += "x"
            seen.add(s)
            it["_slug"] = s
        by_series: dict[str, list] = {}
        for it in its:
            by_series.setdefault(series_of(it["name"]), []).append(it)
        for it in its:
            rel = [r for r in by_series.get(series_of(it["name"]), []) if r is not it][:10]
            out = SITE / "p" / it["_slug"]
            out.mkdir(parents=True, exist_ok=True)
            (out / "index.html").write_text(product_page(it, shops, hist.get(it["key"], []), rel, updated), encoding="utf-8")
            if indexable(it):
                urls.append((f"/p/{it['_slug']}/", "daily"))
            n_pages += 1
        if its:
            cats_present.append((cat, len(its)))
            out = SITE / "c" / cat
            out.mkdir(parents=True, exist_ok=True)
            (out / "index.html").write_text(cat_page(cat, its, len(items), updated, rank_html(rankings(its, hist), shops, "ja", "h3")), encoding="utf-8")
    from . import guides
    try:  # ảnh giá + bài viết sẵn cho Facebook (/share/), cần Pillow + font
        from . import share
        print("share images:", share.build(all_items, SITE, updated))
    except Exception as exc:  # noqa: BLE001
        print("share skipped:", exc)
    urls += guides.build(all_items, shops, updated, page, e, SITE, BASE)
    from . import daily  # bài "giá hôm nay" mỗi ngày (VI /tin/, JA /news/) — user 22/11
    urls = daily.build(all_items, all_hist, shops, updated, page, e, SITE) + urls
    print("pop links:", pop_links(all_items))
    build_vi()
    try:  # mục "Hôm nay" /vi/ — lỗi thì trang vẫn chạy (app.js tự ẩn phần thiếu dữ liệu)
        (DATA / "today.json").write_text(json.dumps(today_json(all_items, all_hist, updated), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        print("today.json skipped:", exc)
    urls = ranking_pages(all_items, all_hist, shops, updated) + urls
    head = [("/", "hourly"), ("/vi/", "hourly")] + [(f"/c/{c}/", "hourly") for c, _ in cats_present] + [("/?v=deals", "daily")]
    nl = "\n"
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{html.escape(BASE + u)}</loc><lastmod>{lastmod}</lastmod><changefreq>{f}</changefreq></url>" for u, f in head + urls]
    sm.append("</urlset>")
    (SITE / "sitemap.xml").write_text(nl.join(sm) + nl, encoding="utf-8")
    llms = [f"# {BRAND} (kaitoriprice.com)", "",
            "> 日本の大手買取店（新品・未開封）の買取価格を毎時自動取得して比較するサイト。"
            "iPhone・スマホ、ゲーム機、カメラ、ポケカBOX、家電など。ベトナム語/日本語対応。", "",
            "Japanese buyback (kaitori) price comparison for new, sealed products across major shops in Japan, updated hourly.", "",
            "## カテゴリ別 買取価格比較", ""]
    llms += [f"- [{CAT_JA[c]}の買取価格比較]({BASE}/c/{c}/): {n:,}商品" for c, n in cats_present]
    # 15/12: ChatGPT bắt đầu dẫn khách (9 lượt 08–14/12, toàn vào trang chủ) → liệt kê guide JP để AI dẫn đúng trang chủ đề
    built = {u for u, _ in urls}
    LLMS_GUIDES = [("iphone-18-kaitori", "iPhone 18 Pro・Pro Max・Duoを一番高く売る方法"), ("iphone-17-kaitori", "iPhone 17・Air・16 買取価格比較"),
                   ("pokeca-box-kaitori", "ポケカBOXの買取価格比較"), ("switch2-kaitori", "Nintendo Switch 2 買取価格比較"),
                   ("ps5-kaitori", "PS5・PS5 Pro 買取価格比較"), ("ipad-kaitori", "iPad 買取価格比較"),
                   ("airpods-kaitori", "AirPods Pro 3 買取価格比較"), ("yoyaku-kaitori", "予約買取とは？")]
    g = [f"- [{t}]({BASE}/guide/{s}/)" for s, t in LLMS_GUIDES if f"/guide/{s}/" in built]
    if g:
        llms += ["", "## 買取ガイド（機種別）", ""] + g
    llms += ["", "## 注意", "", "- 価格は各店舗の公開ページから自動取得した参考値です。実際の買取額は各店舗でご確認ください。", ""]
    (SITE / "llms.txt").write_text(nl.join(llms), encoding="utf-8")
    print("pages:", n_pages, "categories:", len(cats_present), "sitemap urls:", len(head) + len(urls))
    return 0


if __name__ == "__main__":
    sys.exit(build())
