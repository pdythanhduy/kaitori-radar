"""Kiểm tra trang mua PS5 Pro công khai, xuất báo cáo cho KaitoriPrice."""
from __future__ import annotations

import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

PAGE = "/guide/ps5-pro-ton-kho/"
FILENAME = "ps5-stock.json"
RETAIL = 137_980
PRICE_LIMIT = 160_000
JST = timezone(timedelta(hours=9))
SOURCES = (
    ("Sony Store", "CFI-7100B01", "https://pur.store.sony.jp/ps5/products/ps5/CFI-7100B01_purchase/", "sony"),
    ("楽天ブックス", "CFI-7100B01", "https://books.rakuten.co.jp/rb/18470076/", "rakuten"),
    ("楽天ブックス", "CFI-7000B01", "https://books.rakuten.co.jp/rb/18004773/", "rakuten"),
    ("価格.com", "CFI-7100B01", "https://kakaku.com/item/K0001764045/", "kakaku"),
    ("価格.com", "CFI-7000B01", "https://kakaku.com/item/K0001652853/", "kakaku"),
)


def page_text(raw: str) -> str:
    text = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>|<[^>]+>", " ", raw, flags=re.I | re.S)
    return " ".join(html.unescape(text).split())


def parse_kakaku(text: str) -> tuple[str, int | None]:
    matched = re.search(r"最安価格\s*([\d,]+)\s*円", text)
    if not matched:
        return "unknown", None
    price = int(matched[1].replace(",", ""))
    # Anchor availability to the exact cheapest offer, not filter labels or another shop's row.
    offer = re.search(rf"(?<![\d,]){re.escape(matched[1])}\s*円\s*\(最安\)\s*"
                      r"(?:無料[～〜]?|送料別|送料込み|[\d,]+\s*円[～〜]?)\s+在庫あり(?:\s|$)", text[matched.end():])
    return ("listed_in_stock" if offer else "listed"), price


def parse(raw: str, model: str, kind: str) -> tuple[str, int | None]:
    text = page_text(raw)
    if kind == "kakaku":
        title = re.search(r"<(title|h1)\b[^>]*>(.*?)</\1>", raw, re.I | re.S)
        return parse_kakaku(text) if title and model in page_text(title[2]) else ("unknown", None)
    if kind == "sony":
        match = re.search(rf"\b{model}\s+(入荷待ち|入荷未定|販売終了|在庫あり|販売中)\s+([\d,]+)\s*円", text)
        if match:
            return ("available" if match[1] in ("在庫あり", "販売中") else "unavailable", int(match[2].replace(",", "")))
        return "unknown", None

    jan = {"CFI-7100B01": "4948872417075", "CFI-7000B01": "4948872416320"}[model]
    if jan not in raw or not re.search(r"PlayStation\s*5\s*Pro", text, flags=re.I):
        return "unknown", None
    # Read the order controls, skipping the related-product ranking that follows them.
    order = text.rsplit("楽天ブックスランキング情報", 1)[-1].split("ランキング：", 1)[0]
    if "ご注文できない商品" in order:
        return "unavailable", None
    # A nearby cart button alone can belong to a recommendation. Require a Product offer with the exact identifier.
    for script in re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', raw, re.I | re.S):
        try:
            product = json.loads(script)
        except ValueError:
            continue
        if not isinstance(product, dict) or product.get("@type") != "Product":
            continue
        if jan not in {str(product.get(key, "")) for key in ("gtin13", "gtin", "sku", "mpn")}:
            continue
        offer = product.get("offers")
        if not isinstance(offer, dict) or offer.get("priceCurrency") != "JPY":
            continue
        price = str(offer.get("price", ""))
        availability = str(offer.get("availability", "")).rsplit("/", 1)[-1]
        if availability in ("OutOfStock", "SoldOut", "Discontinued"):
            return "unavailable", int(price) if price.isdecimal() else None
        if availability == "InStock" and price.isdecimal():
            return "available", int(price)
    return "unknown", None


def check(source: tuple[str, str, str, str]) -> dict:
    shop, model, url, kind = source
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; kaitori-radar/1.0; +https://kaitoriprice.com/)"})
        with urlopen(req, timeout=10) as response:
            encoding = "cp932" if kind == "kakaku" else response.headers.get_content_charset() or "utf-8"
            raw = response.read().decode(encoding, errors="replace")
        status, price = parse(raw, model, kind)
    except (OSError, ValueError, LookupError) as exc:
        print(f"{shop} {model}: {type(exc).__name__} ({getattr(exc, 'code', 'không đọc được')})")
        status, price = "unknown", None
    return {"shop": shop, "model": model, "url": url, "status": status, "price": price}


def refresh(data_dir: Path) -> None:
    with ThreadPoolExecutor(max_workers=3) as executor:
        rows = list(executor.map(check, SOURCES))
    snapshot = {"checked_at": datetime.now(JST).isoformat(timespec="minutes"), "sources": rows}
    print(json.dumps(snapshot, ensure_ascii=False))
    out = data_dir / FILENAME
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(out)


def section(data_dir: Path, e) -> str:
    try:
        snapshot = json.loads((data_dir / FILENAME).read_text(encoding="utf-8"))
        last = datetime.fromisoformat(snapshot["checked_at"])
        current = snapshot["sources"]
    except (OSError, ValueError, KeyError, TypeError):
        last, current = None, []
    by_url = {row["url"]: row for row in current}
    rows = []
    for shop, model, url, kind in SOURCES:
        row = by_url.get(url, {})
        price = row.get("price")
        status = {
            "available": "Trang bán báo còn hàng",
            "unavailable": "Đang chờ hàng / chưa đặt được",
            "listed": "Giá niêm yết trên bảng so sánh",
            "listed_in_stock": "Người bán trên 価格.com ghi còn hàng",
        }.get(row.get("status"), "Chưa xác minh được")
        if isinstance(price, int):
            displayed = f"{price:,}円"
            if price <= PRICE_LIMIT and row["status"] in ("listed", "listed_in_stock", "available"):
                status += " · <b>Trong ngưỡng theo dõi</b>"
        else:
            displayed = "—"
        link = "https://www.sony.jp/playstation/ps5/" if kind == "sony" and row.get("status", "unknown") == "unknown" else url
        rows.append(f'<tr><td><a href="{e(link)}" rel="noopener nofollow" target="_blank">{e(shop)} ↗</a><small>{model}</small></td>'
                    f'<td class="p">{displayed}</td><td>{status}</td></tr>')
    stamp = (f'<time datetime="{e(last.isoformat())}">{last.astimezone(JST):%d/%m/%Y %H:%M} JST</time>' if last else "Chưa có lượt kiểm tra")
    return f'''
<p class="lead">Theo dõi hai mẫu CFI-7100B01 và CFI-7000B01. Giá lẻ Sony <b>{RETAIL:,}円</b>, làm nổi bật giá từ <b>{PRICE_LIMIT:,}円</b> trở xuống.</p>
<section id="ps5-direct" class="ps5-direct" aria-labelledby="ps5-direct-title" hidden>
<h2 id="ps5-direct-title">PS5 Pro vừa xác nhận có hàng online</h2>
<ul></ul>
</section>
<script defer src="/ps5-direct.js?v=1"></script>
<p class="upd">Lần kiểm tra: {stamp}. Trang cập nhật cùng lịch lấy giá của KaitoriPrice.</p>
<div class="tw"><table class="pt"><thead><tr><th>Nơi mua</th><th>Giá</th><th>Trạng thái khi kiểm tra</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="small">Giá trên 価格.com là giá người bán đăng. Mở link để kiểm tra tồn kho, phí gửi và tình trạng hộp trước khi mua.</p>
<p><a href="https://www.biccamera.com/bc/item/14719703/" rel="noopener nofollow">Bic Camera</a> · <a href="https://www.yodobashi.com/product/100000001009586168/" rel="noopener nofollow">Yodobashi</a> · <a href="/guide/gia-kai-may-game/">Xem giá thu mua PS5 Pro →</a></p>'''


if __name__ == "__main__":
    refresh(Path(__file__).resolve().parent.parent / "site" / "data")
