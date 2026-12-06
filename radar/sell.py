"""Bảng quyết định bán cho nhóm iPhone thử nghiệm trên trang /p/."""
from __future__ import annotations

import json


PILOT = frozenset(
    f"{series} {size}"
    for series, sizes in (
        ("iPhone Duo", ("256GB", "512GB", "1TB", "2TB")),
        ("iPhone 18 Pro Max", ("256GB", "512GB", "1TB", "2TB")),
        ("iPhone 18 Pro", ("256GB", "512GB")),
    )
    for size in sizes
)

# Trang chính thức xác nhận cả hai cách bán. URL giữ giá là trang hướng dẫn của tiệm.
SELL_GUIDES = {
    "morimori": ("https://www.morimori-kaitori.jp/flow", "https://www.morimori-kaitori.jp/inviting", True),
    "rudeya": ("https://kaitori-rudeya.com/guide/order/example", "https://kaitori-rudeya.com/accessmap", True),
    "ichome": ("https://www.1-chome.com/purchaseInStore", "", True),
    "panda": ("https://panda-kaitori.co.jp/flow.html", "https://panda-kaitori.co.jp/shop.html", True),
    "guestmobile": ("https://www.guestmobile.jp/%E9%83%B5%E9%80%81%E8%B2%B7%E5%8F%96/", "", True),
    "toban": ("https://tobansyoji.co.jp/purchase-flow/", "https://tobansyoji.co.jp/company/", True),
    "mobile_ichiban": ("https://www.mobile-ichiban.com/YusoFlow", "", False),
    "keitaigod": ("https://keitai-god.com/flow_yusou.php", "https://keitai-god.com/shop.php", False),
}

COLORS = {
    "white": "Trắng", "black": "Đen", "silver": "Bạc", "glacier": "Xanh Glacier", "blue": "Xanh dương",
    "orange": "Cam", "red": "Đỏ / Burgundy", "pink": "Hồng", "green": "Xanh lá", "purple": "Tím", "gold": "Vàng",
}


def render(it: dict, quotes: list, e, yen) -> str:
    """quotes giữ nguyên thứ tự, liên kết nguồn và tên tiệm của bảng SEO hiện tại."""
    if it["cat"] != "phone" or it["key"] not in PILOT:
        return ""

    rows = []
    color_options = set()
    for sid, name, price, href in quotes:
        high = price["price"]
        low = price.get("min") or high
        exact = {k: v for k, v in (price.get("c") or {}).items() if k in COLORS and 0 < v <= high}
        color_options.update(exact)
        displayed = yen(high) if low >= high else f"{yen(low)}–{yen(high)}"
        note = price.get("note", "").strip()
        detail = f'<small lang="ja" class="sell-note">{e(note)}</small>' if note else ""
        ts = price.get("ts")
        time = f'<time datetime="{e(ts.replace(" ", "T"))}+09:00">{e(ts)} JST</time>' if ts else "Chưa rõ giờ lấy giá"
        items = [(href, "shop", "Xem giá tại tiệm")]
        service = "Cách bán: xem trang tiệm"
        if sid in SELL_GUIDES:
            how, branches, reservation = SELL_GUIDES[sid]
            service = "Tại quầy · Gửi bưu điện"
            label = "Cách giữ giá" if reservation else "Cách gửi hàng"
            action = "reserve" if reservation else "methods"
            items.append((how, action, label))
            if branches:
                items.append((branches, "branches", "Chi nhánh"))
        links = "".join(f'<a href="{e(url)}" target="_blank" rel="noopener nofollow" data-sell-action="{action}">{label} ↗</a>'
                        for url, action, label in items)
        rows.append(f'''<li data-shop="{e(name)}" data-colors="{e(json.dumps(exact, separators=(',', ':')))}">
<div><strong lang="ja">{e(name)}</strong><small>{service}</small></div>
<div class="sell-quote"><b data-sell-price>{displayed}</b><small data-sell-status hidden></small><small>Lấy giá: {time}</small></div>
{detail}<div class="sell-actions">{links}</div></li>''')

    options = "".join(f'<option value="{k}">{label}</option>' for k, label in COLORS.items() if k in color_options)
    picker = (f'<label data-sell-picker hidden>Màu máy <select><option value="">Tất cả màu</option>{options}</select></label>' if options else "")
    return f'''<section class="sell-today" id="sell-today" lang="vi" aria-labelledby="sell-today-title" data-product="{e(it['name'])}">
<h2 id="sell-today-title">Bán ở đâu hôm nay?</h2>
<div class="sell-control">{picker}<a href="/guide/tiem-kaitori/">Bản đồ các tiệm →</a></div>
<p class="small">Giá tham khảo cho máy mới, chưa mở hộp. Kiểm tra lại theo màu và cách bán trước khi đi hoặc gửi hàng.</p>
<p class="small" data-sell-summary aria-live="polite" hidden></p>
<ol class="sell-list">{''.join(rows)}</ol>
<script defer src="/sell-today.js?v=1"></script>
</section>'''
