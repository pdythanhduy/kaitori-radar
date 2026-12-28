"""Bài hướng dẫn tiếng Nhật (SEO) — bảng giá trong bài lấy từ dữ liệu mới nhất, sinh lại mỗi lần deploy.

/guide/                      danh sách bài
/guide/iphone-18-kaitori/    iPhone 18シリーズを一番高く売る方法
/guide/pokeca-box-kaitori/   ポケカBOXの買取価格比較
/guide/yoyaku-kaitori/       予約買取とは？
Nội dung chỉ nêu sự thật/lời khuyên chung, không bịa trải nghiệm cá nhân.
"""
from __future__ import annotations

import re
_jn = __import__("datetime").datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=9)))
YM = f"【{_jn.year}年{_jn.month}月】"  # 28/12: tháng trong title JA (Yahoo vào /guide/ & /c/; price-base ghi tháng vào tiêu đề)


def ev_id(x: dict) -> str:
    """ID ổn định cho 1 đợt bốc thăm/phát hành (anchor #ev-… trên trang lịch, link chia sẻ từ mục "Hôm nay" /vi/)."""
    import hashlib
    return "ev-" + hashlib.md5(f"{x.get('date', '')}|{x.get('title', '')}".encode("utf-8")).hexdigest()[:8]


def pokemon_event_ja(event: dict) -> str:
    return event.get("title_ja") or (event.get("title", "") if event.get("auto") else "")


def load_events(today: str) -> list:
    """Gộp radar/events.json (nhập tay, ưu tiên) + events_auto.json; bỏ đợt đã hết hạn (end/date < today, JST)."""
    import json as _json
    from pathlib import Path as _Path
    evs = []
    for fn in ("events.json", "events_auto.json"):
        try:
            evs += _json.loads((_Path(__file__).parent / fn).read_text(encoding="utf-8")).get("events", [])
        except Exception:
            pass
    seen, out = set(), []
    for x in evs:  # nhập tay đứng trước → trùng (cùng ngày + nguồn) thì giữ bản nhập tay
        k = (x.get("date"), x.get("title") if x.get("auto") else (x.get("src") or x.get("title")))
        if k not in seen:
            seen.add(k)
            out.append(x)
    return sorted([x for x in out if (x.get("end") or x.get("date", "")) >= today], key=lambda x: (x.get("date", ""), x.get("time", "")))


def _yen(n: int) -> str:
    return f"{n:,}円"


def _osaka_iphone(phones, branches, updated, e, quote):
    from .sell import COLORS

    model = "iPhone 18 Pro Max 256GB"
    item = next((it for it in phones if it["key"] == model), {})
    prices = item.get("prices", {})
    branch_ids = {"森森買取": "morimori", "買取1丁目": "ichome", "モバイル一番": "mobile_ichiban"}
    rows = []
    for _, name, branch, address, hours, store_url in branches:
        sid = branch_ids.get(name)
        if not sid:
            continue
        offer = prices.get(sid, {})
        price, stamp = offer.get("price"), offer.get("ts", "")
        current = price and stamp and stamp[:10] == (updated or "")[:10]
        details = ""
        if current:
            amount = f'<strong>{_yen(price)}</strong> <small>mức cao nhất niêm yết</small>'
            details = f'<p class="small">Lấy giá {e(stamp)} JST</p>'
            color_prices = offer.get("c") or {}
            colors = [f"{label} {_yen(color_prices[key])}" for key, label in COLORS.items() if color_prices.get(key)]
            if colors:
                details += f'<p class="small">Theo màu · {e(" · ".join(colors))}</p>'
            note = (offer.get("note") or "").strip()
            if note:
                details += f'<p class="small">Ghi chú của tiệm · <span lang="ja">{e(note)}</span></p>'
        else:
            amount = "Chưa có giá trong ngày từ nguồn này"
        price_url = offer.get("url")
        price_link = (f'<a href="{e(price_url)}" data-osaka-action="price" target="_blank" rel="noopener nofollow">Xác nhận giá ↗</a> · '
                      if price_url else "")
        maps = "https://www.google.com/maps/search/?api=1&query=" + quote(f"{name} {branch} {address}")
        rows.append(((price or 0) if current else 0,
                     f'<div class="store" data-osaka-shop="{e(sid)}"><b lang="ja">{e(name)} {e(branch)}</b>'
                     f'<p lang="ja">{e(address)}</p><p class="small">{e(hours)}</p><p>{amount}</p>{details}'
                     f'<p>{price_link}<a href="{e(maps)}" data-osaka-action="map" target="_blank" rel="noopener nofollow">Bản đồ ↗</a>'
                     f' · <a href="{e(store_url)}" target="_blank" rel="noopener nofollow">Thông tin chi nhánh ↗</a></p></div>'))
    cards = "".join(markup for _, markup in sorted(rows, key=lambda row: -row[0]))
    return f'''<section id="osaka-iphone-18-pro-max" aria-labelledby="osaka-iphone-title">
<h3 id="osaka-iphone-title">Bán {model} ở Osaka</h3>
<p>So giá máy mới, chưa mở hộp tại các hệ thống có quầy ở Namba và Nipponbashi. Đây là giá niêm yết chung của hệ thống. Xác nhận đúng màu máy, giá tại quầy và yêu cầu đặt lịch trước khi đi.</p>
<div class="stores">{cards}</div>
<p><a href="/guide/gia-kai-iphone-18-pro-max/">So thêm màu và dung lượng ở các tiệm trên toàn Nhật →</a></p>
</section>'''


def _osaka_boxes(items, branches, updated, e, quote):
    choices = (
        ("box:30thcelebration", "Pokémon 30th CELEBRATION", "M6a"),
        ("box:sv2a", "Pokémon 151", "SV2a"),
        ("box:op13", "One Piece 受け継がれる意志", "OP-13 · JAN 4582769865213"),
        ("box:eb02", "One Piece Anime 25th Collection", "EB-02 · JAN 4582769733727"),
    )
    listed = {it["key"]: it["prices"] for it in items}
    shop_ids = {"森森買取": "morimori", "買取1丁目": "ichome", "モバイル一番": "mobile_ichiban", "買取ホムラ": "homura"}
    cards = []
    for key, label, code in choices:
        offers = listed.get(key, {})
        rows = []
        for _, shop, branch, address, _, store_url in branches:
            sid = shop_ids.get(shop)
            offer = offers.get(sid, {})
            price, stamp, url = offer.get("price"), offer.get("ts", ""), offer.get("url")
            if not (price and url and stamp and stamp[:10] == (updated or "")[:10]):
                continue
            map_url = "https://www.google.com/maps/search/?api=1&query=" + quote(f"{shop} {branch} {address}")
            note = offer.get("note") or ""
            unwrapped = re.search(r"シュリンク無(?:し)?\s*([\d,]+)円", note)
            if unwrapped:
                detail = f'<p class="small">Đã tháo màng co: {_yen(int(unwrapped[1].replace(",", "")))}</p>'
            elif "シュリンク付き" in note:
                detail = '<p class="small">Chỉ box mới còn màng co</p>'
            else:
                detail = ""
            time_label = "Giờ nguồn cập nhật" if sid == "homura" and key in {"box:op13", "box:eb02"} else "Lấy giá"
            rows.append((price, f'''<li data-osaka-shop="{e(sid)}">
<b lang="ja">{e(shop)} {e(branch)}</b> · <strong>{_yen(price)}</strong>
<p class="small">{time_label} {e(stamp)} JST</p>{detail}
<p><a href="{e(url)}" target="_blank" rel="noopener nofollow" data-osaka-action="price">Xác nhận giá ↗</a> ·
<a href="{e(map_url)}" target="_blank" rel="noopener nofollow" data-osaka-action="map">Bản đồ ↗</a> ·
<a href="{e(store_url)}" target="_blank" rel="noopener nofollow">Chi nhánh ↗</a></p></li>'''))
        rows_html = "".join(row for _, row in sorted(rows, key=lambda x: -x[0]))
        prices = f'<ul class="tips">{rows_html}</ul>' if rows_html else '<p class="small">Chưa có giá trong ngày từ các tiệm theo dõi.</p>'
        cards.append(f'<div class="store" data-osaka-box="{e(key)}"><b>{e(label)}</b><p class="small">{e(code)}</p>{prices}</div>')
    return f'''<section id="osaka-card-boxes" aria-labelledby="osaka-card-title">
<h3 id="osaka-card-title">Bán box Pokémon và One Piece ở Osaka</h3>
<p>Giá niêm yết của hệ thống cho <b>một box mới, chưa mở</b>. Pokémon có thể được định giá theo màng co, One Piece theo niêm phong của nhà sản xuất. Hỏi chi nhánh về điều kiện box và đặt lịch trước khi đi.</p>
<div class="stores">{"".join(cards)}</div>
<p><a href="/guide/gia-kai-pokemon-box/">So thêm box Pokémon</a> · <a href="/guide/gia-kai-box-one-piece/">So thêm box One Piece</a></p>
</section>'''


def _table(rows: list, shops: dict, e) -> str:
    trs = []
    for it in rows:
        ps = sorted(it["prices"].items(), key=lambda kv: -kv[1]["price"])
        (s1, p1), second = ps[0], (ps[1] if len(ps) > 1 else None)
        name = e(it["name"])
        link = f'<a href="/p/{it["_slug"]}/">{name}</a>' if it.get("_slug") else name
        trs.append(
            f"<tr><td>{link}</td><td><b>{_yen(p1['price'])}</b><br><small>{e(shops.get(s1, {}).get('name', s1))}</small></td>"
            f"<td>{_yen(second[1]['price']) + '<br><small>' + e(shops.get(second[0], {}).get('name', second[0])) + '</small>' if second else '—'}</td>"
            f"<td>{_yen(it['spread']) if it.get('spread') else '—'}</td><td>{it['n_shops']}店</td></tr>")
    return ('<div class="tw"><table class="pt"><thead><tr><th>商品</th><th>最高買取価格</th><th>2番目</th><th>店舗間の差</th><th>比較店舗</th></tr></thead>'
            f"<tbody>{''.join(trs)}</tbody></table></div>")


def _iphone_order(it) -> tuple:
    k = it["key"].split("|")[0]
    m = re.match(r"iPhone (18|Duo|Air)(?: (Pro Max|Pro|Plus))?(?: (\d+)(GB|TB))?", k)
    if not m:
        return (9, 0, 0)
    model = {"Duo": 0, "18": 1, "Air": 2}[m.group(1)]
    sub = {"Pro Max": 0, "Pro": 1, "Plus": 2, None: 3}[m.group(2)]
    cap = int(m.group(3) or 0) * (1024 if m.group(4) == "TB" else 1)
    return (model, sub, cap)


def build(items: dict, shops: dict, updated: str, page, e, site, base: str) -> list:
    """items: {cat: [item,...]} (đã có _slug nếu có trang /p/). Trả về list (path, changefreq)."""
    phones = items.get("phone", [])
    ip18 = [i for i in phones if re.match(r"iPhone (18|Duo)\b", i["key"]) and i["n_shops"] >= 2]
    ip18.sort(key=_iphone_order)
    boxes = [i for i in items.get("card", []) if i["key"].startswith("box:") and i["n_shops"] >= 3]
    boxes.sort(key=lambda i: (-i["n_shops"], -i["best"]))
    boxes = boxes[:30]
    n_shops = len(shops)
    upd = e(updated)
    guides = []

    def write(path, title, desc, h1, body, faq=None):
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": h1, "dateModified": (updated or "")[:10],
               "author": {"@type": "Organization", "name": "買取プライス"}, "publisher": {"@type": "Organization", "name": "買取プライス"}}]
        if faq:
            ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
            body += "<section><h2>よくある質問</h2>" + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq) + "</section>"
        full = (f'<nav class="bc"><a href="/">トップ</a> › <a href="/guide/">買取ガイド</a> › {e(h1)}</nav>'
                f"<article class=\"guide\"><h1>{e(h1)}</h1><p class=\"upd\">価格データ最終更新：{upd} JST（毎時自動更新）</p>{body}</article>")
        out = site / path.strip("/")
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(page(title, desc, path, full, ld, updated), encoding="utf-8")
        guides.append((path, h1, desc))

    # ---------------------------------------------------------------- 1. iPhone 18
    if ip18:
        top = max(ip18, key=lambda i: i.get("spread") or 0)
        body = f"""
<p>iPhone 18シリーズ（iPhone 18 Pro・18 Pro Max・iPhone Duo）の新品・未開封品は、<b>同じモデルでも買取店によって買取価格が数千円〜数万円違います</b>。
下の表は大手買取店{n_shops}社の公開価格を毎時自動で集計した最新の比較です。</p>
<p class="pt-note">現在、店舗間の差が最も大きいのは <b>{e(top['name'])}</b>（最大 {_yen(top.get('spread') or 0)}）です。</p>
<h2>iPhone 18シリーズ 買取価格比較表（新品・未開封）</h2>
{_table(ip18, shops, e)}
<p class="small">※モデル名をタップすると、全店舗の価格と価格推移を確認できます。</p>
<h2>iPhoneを一番高く売るための5つのポイント</h2>
<ol class="tips">
<li><b>売る直前に複数店舗の価格を比べる</b><br>買取価格は在庫状況や相場で1日に何度も変わります。1店舗だけ見て決めず、直前に比較するのが基本です。</li>
<li><b>色による減額を確認する</b><br>同じモデルでも色によって「-5,000円」「-10,000円」などの減額がある店舗が多くあります。当サイトの各モデルのページでは、店舗が掲載している色別の減額も表示しています。</li>
<li><b>「未開封」の条件を守る</b><br>シュリンク（フィルム）が破れている・開封済みの場合は「開封済未使用品」扱いとなり、買取価格が大きく下がります。</li>
<li><b>店頭か郵送かで選ぶ</b><br>店頭買取は即日現金化できるのが利点です。郵送買取は店舗が近くになくても利用でき、送料無料の店舗もあります。郵送の場合は「到着日の価格」が適用されるなど、価格保証の条件を確認しましょう。</li>
<li><b>予約買取（価格の確保）を活用する</b><br>一部の店舗では、Webで予約するとその時点の価格で一定時間買い取ってもらえます。詳しくは<a href="/guide/yoyaku-kaitori/">予約買取とは？</a>をご覧ください。</li>
</ol>
<h2>必要なもの</h2>
<ul><li>本人確認書類（運転免許証・マイナンバーカード・在留カードなど）</li><li>商品本体（付属品・箱すべて）</li><li>18歳未満は保護者の同意書が必要な店舗が多いです</li></ul>
<p class="cta"><a href="/c/phone/">スマホ・iPhoneの買取価格をすべて見る →</a></p>"""
        write("/guide/iphone-18-kaitori/",
              "iPhone 18 Pro・Pro Max・Duoを一番高く売る方法｜買取価格を大手買取店で比較 - 買取プライス",
              f"iPhone 18 Pro／Pro Max／iPhone Duoの新品・未開封の買取価格を大手買取店{n_shops}社で毎時比較。最高価格の店舗、色による減額、高く売るコツを解説。",
              "iPhone 18シリーズを一番高く売る方法｜買取店比較",
              body,
              [("iPhone 18の買取価格はどこが一番高い？", "モデル・容量・時間帯によって最高値の店舗は変わります。本ページの比較表は大手買取店の公開価格を毎時更新しています。"),
               ("色によって買取価格は変わりますか？", "多くの買取店で色ごとの減額があります。各店舗の掲載情報で確認してください。"),
               ("開封済みのiPhoneも買い取ってもらえますか？", "多くの店舗で「開封済未使用品」として買取していますが、未開封より価格は下がります。")])

    # ---------------------------------------------------------------- 2. ポケカBOX
    if boxes:
        # 11/12 (playbook 10/12): 30th CELEBRATION và 151 lên đầu bài (Yahoo vào trang này); ghi điều kiện màng co khi tiệm có ghi
        feat = []
        qsum = []  # 26/12: câu tóm tắt dễ trích dẫn + FAQ có số
        for k in ("box:30thcelebration", "box:sv2a"):
            it = next((i for i in items.get("card", []) if i["key"] == k and i.get("prices")), None)
            if not it:
                continue
            ps = sorted(it["prices"].items(), key=lambda kv: -kv[1]["price"])
            s1, p1 = ps[0]
            name = e(it["name"])
            quotes = []
            for sid, offer in ps:
                shop = e(shops.get(sid, {}).get("name", sid))
                link = f'<a href="{e(offer["url"])}" target="_blank" rel="noopener nofollow">{shop}</a>' if offer.get("url") else shop
                note = " ".join((offer.get("note") or "").split())
                quotes.append(f"<tr><td>{link}</td><td>{_yen(offer['price'])}</td><td>{e(note) if note else '―'}</td></tr>")
            qsum.append((it["name"].strip(), ps[-1][1]["price"], p1["price"], shops.get(s1, {}).get("name", s1), len(ps)))
            detail = f'<p><a href="/p/{it["_slug"]}/">価格推移・商品詳細を見る →</a></p>' if it.get("_slug") else ""
            feat.append(f'<section id="{k.split(":")[1]}"><h3>{name}の買取価格</h3>'
                        f"<p>最高 <b>{_yen(p1['price'])}</b>（{e(shops.get(s1, {}).get('name', s1))}・{len(ps)}店比較）</p>"
                        '<div class="tw"><table class="pt"><thead><tr><th>買取店</th><th>買取価格</th><th>店舗の条件</th></tr></thead>'
                        f"<tbody>{''.join(quotes)}</tbody></table></div>{detail}</section>")
        feat_html = (f'<h2>30th CELEBRATION・ポケモンカード151（{e(updated)}時点）</h2>{"".join(feat)}' if feat else "")
        summ_html = ("<p class=\"pt-note\">" + "".join(f"{e(updated[:16])}時点、{e(n)}の買取相場は{_yen(lo)}〜{_yen(hi)}（{c}店）で、最高値は{e(sh)}です。" for n, lo, hi, sh, c in qsum) + "</p>") if qsum else ""
        body = f"""
<p>ポケモンカードの未開封BOXは、<b>同じBOXでも買取店によって買取価格が異なります</b>。
下の表は、複数の大手買取店が買取している人気BOXを、毎時自動で比較したものです（3店舗以上で価格がある商品）。</p>
{summ_html}{feat_html}
<h2>ポケカ・トレカBOX 買取価格比較表（未開封・シュリンク付き）</h2>
{_table(boxes, shops, e)}
<h2>BOXを高く売るためのポイント</h2>
<ol class="tips">
<li><b>シュリンク付き・未開封が前提</b><br>多くの買取店は「シュリンク付き未開封」を条件にしています。シュリンクなし・破れは大きく減額されるか、買取不可になることがあります。</li>
<li><b>BOXとカートンは別価格</b><br>カートン（BOXが複数入った輸送箱）単位で高く買い取る店舗もあります。複数BOXある場合は、カートン価格も確認しましょう。</li>
<li><b>発売直後と再販時は相場が動きやすい</b><br>新弾の発売直後や再販・再録の発表時は、買取価格が短期間で大きく変わることがあります。売る直前に比較するのが安全です。</li>
<li><b>状態の確認</b><br>箱のへこみ・傷・日焼けで減額される場合があります。保管時は直射日光と湿気を避けましょう。</li>
</ol>
<p class="cta"><a href="/c/card/">トレカ・ポケカBOXの買取価格をすべて見る →</a></p>"""
        write("/guide/pokeca-box-kaitori/",
              "ポケカBOX買取価格比較｜30th CELEBRATION・ポケモンカード151 - 買取プライス",
              "30th CELEBRATION・ポケモンカード151の未開封BOXを買取店ごとに比較。毎時更新の買取価格と、各店が公表するシュリンクなどの条件を確認できます。",
              "ポケカBOXの買取価格比較｜一番高く売れる店は？",
              body,
              [(f"{n}の買取価格はいくら？", f"{updated[:16]} JST時点で最高{_yen(hi)}（{sh}）、{c}店舗の範囲は{_yen(lo)}〜{_yen(hi)}です。価格は毎時更新されます。") for n, lo, hi, sh, c in qsum] +
              [("シュリンクなしのBOXも買い取ってもらえますか？", "店舗によっては買取可能ですが、多くの場合シュリンク付きより大きく減額されます。"),
               ("BOXの買取価格はいつ変わりますか？", "在庫状況や相場により毎日変動します。発売直後や再販の発表時は特に動きやすいです。")])

    # ---------------------------------------------------------------- 3. 予約買取
    body = """
<p>買取店の「予約買取」（店舗により「価格予約」「買取予約」などの名称）は、<b>Webや電話で予約した時点の買取価格を、一定時間確保してもらえる仕組み</b>です。
買取価格は1日に何度も変わるため、価格が下がる前に確保したいときに便利です。</p>
<h2>予約買取の一般的な流れ</h2>
<ol class="tips">
<li>買取店のWebサイトで商品・数量を選んで予約する</li>
<li>予約番号や確保された価格を確認する</li>
<li>期限内に店頭へ持ち込む（郵送の場合は期限内に発送・到着）</li>
<li>検品後、確保した価格で買取・支払い</li>
</ol>
<h2>利用前に確認したい注意点</h2>
<ul class="tips">
<li><b>有効期限</b>：当日中、数時間以内など、店舗ごとに異なります。</li>
<li><b>キャンセル・持ち込みなしの扱い</b>：キャンセル料や、今後の予約制限などの規定がある店舗もあります。必ず各店舗の規約を確認してください。</li>
<li><b>検品で条件を満たさない場合</b>：開封・傷・色の違いなどがあると、確保した価格から減額されることがあります。</li>
<li><b>数量制限</b>：1人あたりの上限が設定されていることがあります。</li>
</ul>
<h2>予約前に「どの店が一番高いか」を比べる</h2>
<p>予約買取は「その店の価格を確保する」仕組みなので、<b>予約する前に複数店舗の価格を比べておくこと</b>が大切です。
<a href="/">買取プライス</a>では大手買取店の新品・未開封品の買取価格を毎時比較しています。</p>
<p class="cta"><a href="/guide/iphone-18-kaitori/">iPhone 18シリーズの買取価格比較を見る →</a></p>"""
    write("/guide/yoyaku-kaitori/",
          "予約買取とは？価格を確保する仕組みと注意点（キャンセル・期限） - 買取プライス",
          "買取店の予約買取（価格予約）とは何か、流れ、有効期限・キャンセル規定・検品時の減額など利用前の注意点をわかりやすく解説。",
          "予約買取とは？仕組みと利用前の注意点",
          body,
          [("予約買取をキャンセルするとどうなりますか？", "店舗によって異なります。キャンセル料や今後の予約制限がある場合もあるため、各店舗の規約を確認してください。"),
           ("予約した価格は必ずもらえますか？", "期限内に持ち込み、検品で条件を満たした場合に適用されるのが一般的です。")])

    # ---------------------------------------------------------------- 3b. ソニー ヘッドホン/イヤホン (06/12: Yahoo検索から入る客が増加、WF-1000XM5 5PV/日 → 日本語の比較ページ)
    sony = sorted([i for i in items.get("audio", []) if re.match(r"model:(?:WH|WF)-", i.get("key", "")) and i["n_shops"] >= 3],
                  key=lambda i: -i["best"])[:24]
    if sony:
        top = sony[0]
        body = f"""
<p>ソニーのワイヤレスヘッドホン（WH-1000XMシリーズ）・完全ワイヤレスイヤホン（WF-1000XMシリーズ）の新品・未開封品は、
<b>同じ型番でも買取店によって買取価格が異なります</b>。下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある型番）。</p>
<p class="pt-note">現在の最高値は <b>{e(top['name'].strip())}</b> の {_yen(top['best'])}（{top['n_shops']}店舗で比較）です。</p>
<h2>ソニー ヘッドホン・イヤホン 買取価格比較表（新品・未開封）</h2>
{_table(sony, shops, e)}
<p class="small">※型番をタップすると、全店舗の価格と価格推移を確認できます。色によって価格が異なる店舗があります。</p>
<h2>高く売るためのポイント</h2>
<ol class="tips">
<li><b>型番の末尾（色コード）を確認</b><br>WH-1000XM6 BM（ブラック）、SM（プラチナシルバー）など、色で買取価格が変わる店舗があります。</li>
<li><b>未開封・付属品完備</b><br>開封済みは「中古」扱いとなり、新品買取価格より大きく下がるのが一般的です。</li>
<li><b>売る直前に比較</b><br>セールや新モデル発表の前後は相場が動きやすいため、直前に複数店舗を比べましょう。</li>
</ol>
<p class="cta"><a href="/c/audio/">オーディオの買取価格をすべて見る →</a></p>"""
        write("/guide/sony-headphone-kaitori/",
              "ソニー WH-1000XM6・WF-1000XM5 買取価格比較｜新品ヘッドホン・イヤホンを一番高く売る店 - 買取プライス",
              "ソニーWH-1000XM6／XM5／XM4、WF-1000XM6／XM5など新品・未開封ヘッドホン・イヤホンの買取価格を大手買取店で毎時比較。最高買取価格の店舗がすぐわかります。",
              "ソニー ヘッドホン・イヤホンの買取価格比較",
              body,
              [("WF-1000XM5の買取価格はどこが一番高い？", "時間帯によって最高値の店舗は変わります。本ページの比較表は大手買取店の公開価格を毎時更新しています。"),
               ("開封済みでも買い取ってもらえますか？", "多くの店舗で中古として買取していますが、新品・未開封より価格は下がります。")])

    # ---------------------------------------------------------------- 3c. AirPods (06/12: 7日間で最も店舗クリックが多い商品 = AirPods Pro 3 (12回))
    apj = sorted([i for i in items.get("audio", []) if "airpods" in i["name"].lower() and i["n_shops"] >= 3],
                 key=lambda i: (-i["n_shops"], -i["best"]))[:24]
    if apj:
        p3 = next((i for i in apj if "MFHP4J/A" in i["name"] or "Pro 3" in i["name"]), apj[0])
        body = f"""
<p>AirPods Pro 3・AirPods 4・AirPods Maxなどの新品・未開封品は、<b>同じ型番でも買取店によって買取価格が異なります</b>。
下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある型番）。</p>
<p class="pt-note">{e(p3['name'].strip())}：最高 <b>{_yen(p3['best'])}</b>（{p3['n_shops']}店舗で比較）。</p>
<h2>AirPods 買取価格比較表（新品・未開封）</h2>
{_table(apj, shops, e)}
<p class="small">※型番（例：MFHP4J/A＝AirPods Pro 3）は箱の裏面に記載されています。同じ名前でも型番が違うと価格が異なることがあります。</p>
<h2>高く売るためのポイント</h2>
<ol class="tips">
<li><b>型番で比較する</b><br>AirPodsは世代・充電ケース（USB-C／Lightning）で型番が分かれ、買取価格も異なります。</li>
<li><b>未開封・シュリンク付き</b><br>開封済みは中古扱いとなり、買取価格が大きく下がるのが一般的です。</li>
<li><b>売る直前に比較</b><br>セール時期（ブラックフライデー・初売りなど）は相場が動きやすいため、直前に複数店舗を比べましょう。</li>
</ol>
<p class="cta"><a href="/c/audio/">オーディオの買取価格をすべて見る →</a></p>"""
        write("/guide/airpods-kaitori/",
              f"AirPods Pro 3 買取価格比較{YM}｜新品AirPodsを一番高く売る店（毎時更新） - 買取プライス",
              "AirPods Pro 3（MFHP4J/A）・AirPods 4・AirPods Maxなど新品・未開封AirPodsの買取価格を大手買取店で毎時比較。最高買取価格の店舗がすぐわかります。",
              "AirPodsの買取価格比較（新品・未開封）",
              body,
              [("AirPods Pro 3の買取価格はどこが一番高い？", f"{upd} JST時点の最高値は{_yen(p3['best'])}です。時間帯で変わるため、本ページの比較表（毎時更新）で確認してください。"),
               ("開封済みのAirPodsも買い取ってもらえますか？", "多くの店舗で中古として買取していますが、新品・未開封より価格は下がります。")])

    # ---------------------------------------------------------------- 3d. Galaxy A25 (06/12: 05/12 店舗クリック4回・検索流入3回；キャリア別型番)
    a25j = sorted([i for i in phones if "Galaxy A25" in i["name"] and i["n_shops"] >= 1], key=lambda i: (-i["n_shops"], -i["best"]))[:20]
    if a25j:
        body = f"""
<p>Galaxy A25 5Gの新品・未使用品の買取価格を、大手買取店の公開価格から毎時自動で集計しています。
<b>キャリアごとに型番が異なり</b>（SC-53F、SCG33、A503SC、SM-A253など）、買取店も型番ごとに価格を掲載しているため、箱に記載の型番で比較してください。</p>
<h2>Galaxy A25 買取価格比較表（型番別）</h2>
{_table(a25j, shops, e)}
<h2>売る前の確認ポイント</h2>
<ol class="tips">
<li><b>型番（キャリア）を確認</b><br>docomo・au・ワイモバイル・楽天などで型番が異なり、買取価格も変わります。</li>
<li><b>SIMロック・ネットワーク利用制限</b><br>利用制限「○」でないと減額・買取不可になる店舗があります。</li>
<li><b>新品・未使用の条件</b><br>開封・初期設定済みは中古扱いになることがあります。</li>
</ol>
<p class="cta"><a href="/c/phone/">スマホの買取価格をすべて見る →</a></p>"""
        write("/guide/galaxy-a25-kaitori/",
              "Galaxy A25 買取価格比較｜型番別（SC-53F・SCG33・A503SC）一番高く売れる店 - 買取プライス",
              "Galaxy A25 5G（SC-53F／SCG33／A503SC／SM-A253）の新品・未使用買取価格を大手買取店で毎時比較。型番別の最高買取価格がすぐわかります。",
              "Galaxy A25の買取価格比較（型番別）",
              body,
              [("Galaxy A25はどこで一番高く売れる？", f"{upd} JST時点の最高値は{_yen(a25j[0]['best'])}（{a25j[0]['name'].strip()}）です。型番ごとに比較表で確認してください。")])

    # ---------------------------------------------------------------- 3e. 07/12: trang 「〇〇 買取価格比較」 JP cho các dòng khách Nhật bấm sang tiệm nhiều
    # (14 ngày: Switch2 7, iPhone 17 256GB 7, 17e 6, iPad 6, instax フィルム 5 lượt shop_click từ trang /p/) mà chưa có trang tổng hợp.
    # PS5: 08/12 đã kiểm, giá khớp nhiều tiệm → trang riêng /guide/ps5-kaitori/ (bên dưới).
    def hub(path, title, desc, h1, lead, rows, tips, cta, faq):
        top = max(rows, key=lambda i: i["best"])
        body = (f"<p>{lead}</p>"
                f'<p class="pt-note">現在の最高値：<b>{e(top["name"].strip())}</b> {_yen(top["best"])}（{top["n_shops"]}店舗で比較）。</p>'
                f"<h2>{e(h1)}表（新品・未開封）</h2>{_table(rows, shops, e)}"
                '<p class="small">※商品名をタップすると、全店舗の価格と価格推移を確認できます。価格は各店舗の公開価格（参考値）です。</p>'
                '<h2>高く売るためのポイント</h2><ol class="tips">' + "".join(f"<li><b>{e(a)}</b><br>{e(b)}</li>" for a, b in tips) + "</ol>"
                f'<p class="cta"><a href="{cta[0]}">{e(cta[1])} →</a></p>')
        # 26/12 (user duyệt "làm mạnh cho ChatGPT"): câu hỏi đầu có số thật, dễ trích dẫn
        shop_top = shops.get(top["best_shop"], {}).get("name", top["best_shop"])
        lo = min(p["price"] for p in top["prices"].values())
        faq = [(f"{h1.replace(' 買取価格比較', '')}の買取価格は今いくら？",
                f"{upd} JST時点で最高値は{top['name'].strip()}の{_yen(top['best'])}（{shop_top}）。同じ商品でも店舗により{_yen(lo)}〜{_yen(top['best'])}と差があります（{top['n_shops']}店舗の公開価格を比較）。")] + list(faq)
        write(path, title, desc, h1, body, faq)

    sw2 = sorted([i for i in items.get("game", []) if re.search(r"Switch\s*2(?!0)", i["name"], re.I) and i["n_shops"] >= 3
                  and not re.search(r"コントローラー|ケース|カメラ|amiibo|ソフト|カード|ドック|ACアダプター|Joy-Con|Switch 2 Edition", i["name"])],
                 key=lambda i: (-i["n_shops"], -i["best"]))[:20]
    if sw2:
        hub("/guide/switch2-kaitori/",
            "Nintendo Switch 2 買取価格比較｜新品・未開封を一番高く売る店（毎時更新） - 買取プライス",
            "Nintendo Switch 2（日本語・国内専用／多言語版／マリオカート ワールドセット等）の新品・未開封買取価格を大手買取店で毎時比較。最高買取価格の店舗がすぐわかります。",
            "Nintendo Switch 2 買取価格比較",
            "Nintendo Switch 2の新品・未開封品は、<b>日本語・国内専用版／多言語版／同梱セットで買取価格が大きく違い</b>、同じ商品でも買取店ごとに価格差があります。下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある商品）。",
            sw2,
            [("国内専用版か多言語版かを確認", "箱の表記（日本語・国内専用）で区別されます。多言語版は買取価格が高い傾向です。"),
             ("未開封・シュリンク付き", "開封・初期設定済みは中古扱いとなり、新品買取価格より下がるのが一般的です。"),
             ("店舗印・購入証明", "店舗印の有無で減額する店舗があります。売る前に各店の条件を確認しましょう。")],
            ("/c/game/", "ゲーム機の買取価格をすべて見る"),
            [("Switch 2はどこで一番高く売れる？", f"{upd} JST時点の比較表で最高値の店舗を確認できます。価格は毎時更新されます。"),
             ("開封済みのSwitch 2も買い取ってもらえますか？", "多くの店舗で中古として買取していますが、新品・未開封より価格は下がります。")])

    def _ip_ord(i):
        m = re.match(r"iPhone (17e|17|16e|16|Air)(?: (Pro Max|Pro|Plus))?(?: (\d+)(GB|TB))?", i["key"].split("|")[0])
        if not m:
            return (9, 9, 0)
        return ({"17": 0, "Air": 1, "17e": 2, "16": 3, "16e": 4}[m.group(1)], {"Pro Max": 0, "Pro": 1, "Plus": 2, None: 3}[m.group(2)],
                int(m.group(3) or 0) * (1024 if m.group(4) == "TB" else 1))
    ip17 = sorted([i for i in phones if re.match(r"iPhone (17e|17|16e|16|Air)\b", i["key"]) and i["n_shops"] >= 2], key=_ip_ord)  # ≥2: 17e chỉ có 2 tiệm
    if ip17:
        hub("/guide/iphone-17-kaitori/",
            "iPhone 17・17 Pro・Air・17e・16 買取価格比較｜新品・未開封を一番高く売る店 - 買取プライス",
            "iPhone 17／17 Pro／17 Pro Max／iPhone Air／17e／16シリーズの新品・未開封買取価格を大手買取店で毎時比較。容量別の最高買取価格がすぐわかります。",
            "iPhone 17・16シリーズ 買取価格比較",
            "iPhone 17シリーズ（17・17 Pro・17 Pro Max・Air・17e）と16シリーズの新品・未開封品の買取価格を、大手買取店の公開価格から毎時自動で集計しています。<b>同じ容量でも店舗によって数千円〜数万円の差</b>があります。最新のiPhone 18シリーズは<a href=\"/guide/iphone-18-kaitori/\">こちら</a>。",
            ip17,
            [("色による減額を確認", "一部の店舗は色ごとに買取価格が異なります（例：人気色以外は減額）。"),
             ("SIMフリー・利用制限", "ネットワーク利用制限が「○」でない場合、減額・買取不可になる店舗があります。"),
             ("未開封・付属品完備", "開封済みは中古扱いとなり、新品買取価格より大きく下がるのが一般的です。")],
            ("/c/phone/", "スマホの買取価格をすべて見る"),
            [("iPhone 17はどこで一番高く売れる？", f"容量・色によって最高値の店舗が変わります。比較表は{upd} JST時点の価格で、毎時更新しています。"),
             ("iPhone 16も買い取ってもらえますか？", "はい。新品・未開封の16シリーズも多くの買取店で価格が掲載されています。比較表で確認してください。")])

    ipads = sorted([i for i in items.get("tablet", []) if "iPad" in i["name"] and i["n_shops"] >= 3], key=lambda i: (-i["n_shops"], -i["best"]))[:30]
    if ipads:
        hub("/guide/ipad-kaitori/",
            f"iPad 買取価格比較{YM}｜iPad Pro・Air・mini・無印の新品を一番高く売る店（毎時更新） - 買取プライス",
            "iPad Pro（M5）・iPad Air・iPad mini・iPad（無印）の新品・未開封買取価格を大手買取店で毎時比較。型番別の最高買取価格がすぐわかります。",
            "iPad 買取価格比較",
            "iPadは<b>モデル・容量・色・Wi-Fi／Cellularで型番が分かれ</b>、買取価格も型番ごとに異なります。下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある型番）。",
            ipads,
            [("型番で比較する", "箱の裏面の型番（例：MD3Y4J/A）で比較しましょう。同じ容量でも色や通信方式で型番が違います。"),
             ("Cellularモデルの利用制限", "Cellularモデルはネットワーク利用制限の状態で減額されることがあります。"),
             ("未開封・シュリンク付き", "開封済みは中古扱いとなり、新品買取価格より下がるのが一般的です。")],
            ("/c/tablet/", "タブレットの買取価格をすべて見る"),
            [("iPadはどこで一番高く売れる？", f"型番ごとに最高値の店舗が異なります。比較表は{upd} JST時点の価格です（毎時更新）。")])

    insf = sorted([i for c in ("camera", "hobby", "other", "appliance") for i in items.get(c, [])
                   if re.search(r"instax.*フィルム|INSTAXフィルム|チェキ.*フィルム", i["name"], re.I) and i["n_shops"] >= 2],
                  key=lambda i: (-i["n_shops"], -i["best"]))[:20]
    if len(insf) >= 3:
        hub("/guide/instax-film-kaitori/",
            "チェキフィルム（instax）買取価格比較｜新品フィルムを一番高く売る店 - 買取プライス",
            "FUJIFILM instax mini・SQUARE・WIDEなどチェキ用フィルム（10枚入／20枚入）の新品買取価格を大手買取店で毎時比較。",
            "チェキフィルム（instax）買取価格比較",
            "チェキ用フィルム（instax mini・SQUARE・WIDE、デザインフィルム）の新品買取価格を、大手買取店の公開価格から毎時自動で集計しています。<b>同じフィルムでも店舗により買取価格が異なります</b>。",
            insf,
            [("種類（mini／SQUARE／WIDE）を確認", "サイズとデザインで買取価格が異なります。"),
             ("使用期限", "期限が近い・切れているフィルムは減額・買取不可になることがあります。"),
             ("まとめ売り", "数量が多い場合、まとめて査定すると条件が良くなる店舗があります。")],
            ("/c/camera/", "カメラ関連の買取価格をすべて見る"),
            [("チェキフィルムはどこで売れる？", f"比較表に掲載の買取店で新品フィルムの価格が公開されています（{upd} JST時点）。")])

    # 08/12: PS5 — kiểm lại giá "bất thường" 07/12: CFI-2000A01 127k / Pro 241k khớp ở 6–8 tiệm (không phải ghép nhầm) → làm trang.
    # Chỉ key model: (bỏ key name: như Pro 30周年 200k–405k lệch quá xa), bỏ phụ kiện/soft.
    ps5 = sorted([i for i in items.get("game", []) if i["key"].startswith("model:") and i["n_shops"] >= 3
                  and re.search(r"PS5|プレイステーション5|PlayStation\s*5", i["name"], re.I)
                  and not re.search(r"コントローラー|ディスクドライブ|【PS5】|\[PS5\]|ソフト|カバー|ヘッドセット|PULSE|ポータル|充電", i["name"])],
                 key=lambda i: -i["best"])[:20]
    def _ps5pro_ans(rows):
        pro = next((i for i in rows if re.search(r"Pro", i["name"]) and not re.search(r"30周年|リミテッド", i["name"])), None)
        if not pro:
            return f"{upd} JST時点の比較表で最高値の店舗を確認できます。価格は毎時更新されます。"
        sp = shops.get(pro["best_shop"], {}).get("name", pro["best_shop"])
        return (f"{upd} JST時点、{pro['name'].strip()}（新品・未開封）の最高買取価格は{sp}の{_yen(pro['best'])}"
                f"（{pro['n_shops']}店舗比較）。価格は毎時更新され、店舗により数千〜数万円の差があります。")

    if len(ps5) >= 3:
        hub("/guide/ps5-kaitori/",
            f"PS5 買取価格比較{YM}｜PS5 Pro・Slim・デジタル・エディションを一番高く売る店（毎時更新） - 買取プライス",
            "PlayStation 5 Pro（CFI-7100B01）・PS5 Slim（CFI-2000／CFI-2200 日本語専用）・デジタル・エディション・限定版の新品・未開封買取価格を大手買取店で毎時比較。",
            "PS5 買取価格比較",
            "PS5本体の新品・未開封品は、<b>型番によって買取価格が大きく異なります</b>。特に「日本語専用」モデル（CFI-2200系）は多言語版（CFI-2000系）より買取価格がかなり低くなっています。下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある型番）。",
            ps5,
            [("型番（CFI-2000／2200／7100）を確認", "箱の型番で比較しましょう。「日本語専用」表記の有無で買取価格が数万円変わります。"),
             ("未開封・シュリンク付き", "開封・初期設定済みは中古扱いとなり、新品買取価格より下がるのが一般的です。"),
             ("店舗印・購入証明", "店舗印の有無や購入日で減額する店舗があります。売る前に各店の条件を確認しましょう。")],
            ("/c/game/", "ゲーム機の買取価格をすべて見る"),
            [("PS5 Proはどこで一番高く売れる？", _ps5pro_ans(ps5)),
             ("日本語専用モデルの買取価格はなぜ安い？", "日本語専用モデル（CFI-2200系）は海外で使いにくく需要が限られるため、多言語版より買取価格が低いのが一般的です。比較表で型番ごとの差を確認してください。")])

    # 26/12 (user: "tăng view" + máy ảnh là nhóm A8 đầu tiên ra tiền): trang JP FUJIFILM Xシリーズ — X-T30 II / X-M5 hay được quét giá.
    fx = sorted([i for i in items.get("camera", []) if i["n_shops"] >= 3
                 and re.search(r"X-(?:T|M|E|S|H|Pro)\d|X100|GFX", i["name"])
                 and not re.search(r"instax|チェキ|フィルム|DSC-|フジノンレンズ|^\s*XF\d", i["name"], re.I)],
                key=lambda i: -i["best"])[:30]
    if len(fx) >= 5:
        hub("/guide/fujifilm-x-kaitori/",
            "富士フイルム Xシリーズ・GFX 買取価格比較｜X-T5・X-T30 II・X100V・X-E5を一番高く売る店（毎時更新） - 買取プライス",
            "FUJIFILM X-T5／X-T50／X-T30 II・III／X-S20／X-E5／X100V／X-H2／GFXの新品・未開封買取価格を大手買取店で毎時比較。モデル・レンズキット別の最高買取価格がすぐわかります。",
            "富士フイルム Xシリーズ・GFX 買取価格比較",
            "富士フイルムのミラーレスカメラ（Xシリーズ・GFX）は品薄が続くモデルも多く、<b>同じモデルでもボディ単体／レンズキット／日英2言語モデルで型番が分かれ</b>、買取価格も店舗ごとに差があります。下の表は大手買取店の公開価格を毎時自動で集計したものです（3店舗以上で価格がある商品）。",
            fx,
            [("ボディ・レンズキット・言語モデルを確認", "箱の表記（ボディ／レンズキット名／日英2言語モデル）で買取価格が異なります。比較表で同じ表記の商品を選びましょう。"),
             ("未開封・保証書", "開封済みや保証書の店舗印がない場合、新品買取価格から減額されることがあります。"),
             ("店頭に行けない場合", "宅配買取を利用できる店舗もあります。送料・振込日・減額条件を事前に確認しましょう。")],
            ("/c/camera/", "カメラの買取価格をすべて見る"),
            [("X-T30 IIの買取価格はいくら？", next((f"{upd} JST時点、{i['name'].strip()}の最高買取価格は{_yen(i['best'])}（{i['n_shops']}店舗比較）です。" for i in fx if re.search(r"X-T30\s*II(?!I)", i["name"])), "比較表でX-T30シリーズの最新価格を確認してください（毎時更新）。")),
             ("開封済みのカメラも買い取ってもらえますか？", "多くの店舗で中古として買取していますが、新品・未開封より価格は下がります。")])

    # ---------------------------------------------------------------- 4. 株主優待券 (JA + VI)
    src = ('<section><h2>参考 / Nguồn</h2><ul class="small">'
           '<li><a href="https://finance.yahoo.co.jp/quote/3048.T/incentive" rel="nofollow noopener" target="_blank">ビックカメラ 株主優待（Yahoo!ファイナンス）</a></li>'
           '<li><a href="https://finance.yahoo.co.jp/quote/2730.T/incentive" rel="nofollow noopener" target="_blank">エディオン 株主優待（Yahoo!ファイナンス）</a></li>'
           '<li><a href="https://finance.yahoo.co.jp/quote/9831.T/incentive" rel="nofollow noopener" target="_blank">ヤマダHD 株主優待（Yahoo!ファイナンス）</a></li>'
           '<li><a href="https://finance.matsui.co.jp/stock/7936/complimentary/index" rel="nofollow noopener" target="_blank">アシックス 株主優待（松井証券）</a></li>'
           '<li><a href="https://www.nojima.co.jp/ir/stockholder/" rel="nofollow noopener" target="_blank">ノジマ 株主優待（公式）</a></li></ul></section>')
    body = f"""
<p>株主優待券（株主優待割引券・買物券）は、企業が株主に贈る割引券です。使わない株主がヤフオク・メルカリなどで出品することがあり、
<b>家電・ゲーム機・スニーカーなどを割安に購入</b>する方法として注目されています。ここでは仕入れに使われることの多い優待券と、購入前の注意点をまとめます。</p>
<p class="pt-note">※優待の内容・利用条件は毎年変わることがあります。購入・利用前に必ず各社の最新の案内と券面の注意事項をご確認ください。</p>
<h2>よく使われる株主優待券</h2>
<div class="tw"><table class="pt"><thead><tr><th>企業</th><th>内容（目安）</th><th>使える場所</th></tr></thead><tbody>
<tr><td>ビックカメラ</td><td>1,000円の買物優待券</td><td>ビックカメラ・コジマ・ソフマップ（Apple Gift Cardの購入に使う人も）</td></tr>
<tr><td>エディオン</td><td>株主優待ギフトカード（3,000円相当〜）</td><td>エディオン・100満ボルト・エディオンネットショップ（1回10枚まで）</td></tr>
<tr><td>ヤマダHD</td><td>500円の優待券（1,000円ごとに1枚が目安）</td><td>ヤマダデンキ各店（有効期限あり）</td></tr>
<tr><td>アシックス</td><td>20〜40%割引の電子チケット（保有株数・期間による）</td><td>主にアシックス／オニツカタイガーのオンラインストア（登録に株主番号が必要）</td></tr>
</tbody></table></div>
<h2>購入前に必ず確認したい3つのポイント</h2>
<ol class="tips">
<li><b>「株主様ご本人のみ」の券は使えない</b><br>例えばノジマの割引券は株主本人の持参が必要と案内されています。譲渡できない券を買うと無駄になります。</li>
<li><b>有効期限・対象外商品</b><br>券面に有効期限や対象外の商品・支払い方法が書かれています。</li>
<li><b>電子チケットは信頼できる出品者から</b><br>登録に株主番号などが必要なものがあります。評価の多い出品者を選びましょう。</li>
</ol>
<h2>仕入れに使うなら：買取価格も比較</h2>
<p>優待券で安く買った商品を買取店に売る場合は、<b>店によって買取価格が数千円〜数万円違う</b>ことがあります。<a href="/">買取プライス</a>で大手買取店9社の価格を比較してから売りましょう。</p>
<p class="cta"><a href="/?v=deals">お得情報一覧を見る →</a></p>
{src}"""
    write("/guide/kabunushi-yutai/",
          "株主優待券で家電・ゲーム機・スニーカーを安く買う方法と注意点 - 買取プライス",
          "ビックカメラ・エディオン・ヤマダ・アシックス（オニツカタイガー）の株主優待券で安く購入する方法と、譲渡不可の券・有効期限など購入前の注意点を解説。",
          "株主優待券で安く買う方法と注意点（ビックカメラ・エディオン・アシックスほか）",
          body,
          [("株主優待券は誰でも使えますか？", "券によります。譲渡可能な券は誰でも使えますが、「株主様ご本人のみ」と案内されている券は第三者は使えません。"),
           ("オニツカタイガーで株主優待は使えますか？", "アシックスの株主優待はオニツカタイガーでも利用できる案内がありますが、現在は主にオンラインストア向けの電子チケットです。最新の案内をご確認ください。")])

    # bản tiếng Việt (link chia sẻ cho nhóm Facebook)
    body_vi = f"""
<p>Phiếu ưu đãi cổ đông (<b>株主優待券</b>) là phiếu giảm giá mà các công ty tặng cho người nắm cổ phiếu. Nhiều cổ đông không dùng đến nên bán lại trên
ヤフオク / メルカリ với giá rẻ. Người mua lại có thể dùng phiếu để <b>mua đồ điện máy, máy game, giày… rẻ hơn 20–30%</b>.
Đây là lý do gần đây nhiều người khoe mua Onitsuka Tiger "giảm giá", dù hãng gần như không bao giờ sale.</p>
<p class="pt-note">⚠️ Điều kiện của mỗi loại phiếu có thể thay đổi theo năm. Trước khi mua và dùng, luôn đọc kỹ thông báo mới nhất của công ty và phần lưu ý in trên phiếu.</p>
<h2>Các loại phiếu hay dùng</h2>
<div class="tw"><table class="pt"><thead><tr><th>Công ty</th><th>Nội dung</th><th>Dùng ở đâu</th></tr></thead><tbody>
<tr><td>ビックカメラ</td><td>Phiếu 1.000円</td><td>ビックカメラ・コジマ・ソフマップ. Không mua thẳng iPhone được, nhiều người dùng để mua Apple Gift Card</td></tr>
<tr><td>エディオン</td><td>Thẻ quà tặng nạp sẵn tiền (từ 3.000円)</td><td>エディオン・100満ボルト và エディオンネットショップ, tối đa 10 thẻ mỗi lần mua</td></tr>
<tr><td>ヤマダ電機</td><td>Phiếu 500円, thường cứ mua 1.000円 dùng 1 phiếu</td><td>Cửa hàng ヤマダデンキ (có hạn sử dụng)</td></tr>
<tr><td>ASICS / Onitsuka Tiger</td><td>Vé điện tử giảm 20–40% tuỳ số cổ phần</td><td>Hiện chủ yếu dùng ở cửa hàng online ASICS / Onitsuka Tiger, cần mã cổ đông để đăng ký</td></tr>
</tbody></table></div>
<h2>3 điều phải biết trước khi mua phiếu</h2>
<ol class="tips">
<li><b>Có loại CHỈ chính cổ đông dùng được.</b> Ví dụ phiếu ノジマ ghi rõ phải chính cổ đông mang tới cửa hàng (ご本人様のみ), mua lại là mất tiền.</li>
<li><b>Xem hạn sử dụng và hàng bị loại trừ</b> in trên phiếu. Có phiếu không dùng cho thẻ trả trước, sửa chữa…</li>
<li><b>Phiếu điện tử cần mã cổ đông để đăng ký</b>, nên chỉ mua của người bán uy tín, có nhiều đánh giá tốt.</li>
</ol>
<h2>Mua rẻ rồi bán kai: nhớ so giá</h2>
<p>Nếu mua hàng bằng phiếu để bán lại cho tiệm kaitori, các tiệm có thể trả chênh nhau vài nghìn đến vài man yên cho cùng một món.
So giá 9 tiệm lớn, cập nhật mỗi giờ: <a href="/vi/">kaitoriprice.com/vi</a></p>
<p class="cta"><a href="/vi/?v=deals">Xem các ưu đãi khác →</a></p>
<p><a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">👥 Nhóm Facebook "Săn Giá Kaitori Nhật Bản": hỏi đáp, chia sẻ kinh nghiệm →</a></p>
{src}"""
    out = site / "guide" / "phieu-co-dong"
    out.mkdir(parents=True, exist_ok=True)
    pv = page("Mua rẻ 20–30% bằng phiếu cổ đông (株主優待券): Onitsuka Tiger, ビックカメラ, エディオン | Kaitori Price",
              "Cách dùng phiếu ưu đãi cổ đông (株主優待券) mua đồ điện máy, giày Onitsuka Tiger rẻ hơn, và 3 điều phải biết để không mất tiền.",
              "/guide/phieu-co-dong/",
              f'<nav class="bc"><a href="/vi/">Trang chủ</a> › Mẹo mua rẻ</nav><article class="guide" lang="vi"><h1>Mua rẻ 20–30% bằng phiếu cổ đông (株主優待券)</h1>{body_vi}</article>',
              [], updated)
    pv = pv.replace('<html lang="ja">', '<html lang="vi">', 1).replace(
        '<a class="hd-cta" href="/">全商品を比較 →</a>', '<a class="hd-cta" href="/vi/">So giá 9 tiệm →</a>', 1)
    (out / "index.html").write_text(pv, encoding="utf-8")
    extra = [("/guide/phieu-co-dong/", "weekly")]

    # ---------------------------------------------------------------- 5. Mẹo mua hàng giảm giá (VI) — rà soát 01/11/2026
    body_tips = """
<p>Tổng hợp các cách mua hàng rẻ hơn ở Nhật: sale online, điểm thưởng, phiếu cổ đông, trang tích điểm… dùng được khi mua đồ cho mình
hoặc mua hàng để bán lại cho tiệm kaitori. <b>Thông tin rà soát ngày 01/11/2026</b>. Các sự kiện hay đổi điều kiện, nên luôn xem lại trang chính thức trước khi mua.</p>
<nav class="toc"><b>Mục lục</b><ol><li><a href="#rakuten">Rakuten</a></li><li><a href="#yahoo">Yahoo!ショッピング</a></li><li><a href="#amazon">Amazon</a></li>
<li><a href="#denki">Chuỗi điện máy</a></li><li><a href="#yutai">Phiếu cổ đông</a></li><li><a href="#pointsite">Trang tích điểm</a></li><li><a href="#phone">Điện thoại "1 yên"</a></li></ol></nav>

<h2 id="rakuten">1. 🛒 Rakuten (楽天市場)</h2>
<div class="tw"><table class="pt"><thead><tr><th>Sự kiện</th><th>Cách tính</th><th>Lưu ý</th></tr></thead><tbody>
<tr><td>お買い物マラソン / スーパーSALE</td><td>Mua ở càng nhiều shop khác nhau thì điểm thưởng càng cao (tối đa khoảng 10 shop)</td><td>Có giới hạn điểm mỗi đợt (5.000 / 7.000 / 10.000 điểm tuỳ đợt), xem trên trang sự kiện</td></tr>
<tr><td>Ngày 5 và 0 (5, 10, 15, 20, 25, 30)</td><td>Cộng thêm điểm khi trả bằng thẻ 楽天カード</td><td>Giới hạn khoảng 1.000 điểm/tháng</td></tr>
<tr><td>SPU</td><td>Dùng càng nhiều dịch vụ Rakuten thì nhân điểm càng cao</td><td>Trang chính thức ghi tối đa 18,5 lần, giới hạn theo tháng</td></tr>
</tbody></table></div>
<p>💡 <b>Mẹo:</b> gom đồ định mua vào đợt マラソン rơi trúng ngày 5 hoặc 0. ⚠️ Từ 10/2025, ふるさと納税 qua Rakuten không còn được tính điểm マラソン / SPU.</p>

<h2 id="yahoo">2. 🛒 Yahoo!ショッピング (PayPay)</h2>
<ul class="tips">
<li><b>Ngày 5, 15, 25:</b> +4% điểm PayPay (phải bấm đăng ký sự kiện trước). Từ 5/9/2026 giới hạn 2.000 điểm/người.</li>
<li><b>LYPプレミアム</b> (508円/tháng): thêm +2% mỗi ngày.</li>
<li>⚠️ <b>Ngày 25/11/2026 không có sự kiện ngày 5</b> vì trùng Black Friday. Khi có 超PayPay祭 thì các sự kiện thường hay tạm dừng.</li>
</ul>

<h2 id="amazon">3. 🛒 Amazon</h2>
<ul class="tips">
<li><b>Black Friday 2026:</b> sale trước (先行セール) 27–29/11, sale chính 30/11–7/12; danh sách hàng giảm có iPhone 17 Pro Max, AirPods Pro 3, PS5 (theo <a href="https://www.phileweb.com/sp/news/hobby/202611/19/8721.html" target="_blank" rel="noopener nofollow">PHILE WEB 19/11</a>). Mức giảm từng món chỉ biết khi sale mở.</li>
<li>Phải <b>bấm đăng ký nhận điểm</b> thì mới được cộng thêm. Mức cộng thêm giảm dần: năm 2023–24 là +2%, năm 2025 còn +1,5%.</li>
</ul>

<h2 id="denki">4. 🏬 Chuỗi điện máy (ヨドバシ / ビックカメラ)</h2>
<ul class="tips">
<li><b>ヨドバシ:</b> hoàn điểm cơ bản 10%, nhưng <b>hàng Apple (iPhone, iPad, Mac) chỉ 5%</b>. Thẻ ゴールドポイントカード・プラス được thêm điểm.</li>
<li>Trả bằng thẻ tín dụng hãng khác mà không mở app tích điểm thì bị giảm điểm.</li>
<li>Mức hoàn điểm của ビックカメラ hay thay đổi, nên hỏi tại quầy trước khi mua.</li>
</ul>

<h2 id="yutai">5. 🎟 Phiếu cổ đông (株主優待券)</h2>
<p>Phiếu ビックカメラ, エディオン, ヤマダ, ASICS / Onitsuka Tiger mua lại trên ヤフオク / メルカリ để giảm giá.
⚠️ Phiếu ノジマ chỉ chính chủ dùng được; phiếu ABCマート đã bỏ từ năm 2021. 👉 <a href="/guide/phieu-co-dong/">Xem bài chi tiết</a></p>

<h2 id="pointsite">6. 💳 Trang tích điểm (ポイントサイト)</h2>
<ul class="tips">
<li>Vào Rakuten / Yahoo… <b>thông qua trang tích điểm</b> như ハピタス, モッピー thì được hoàn thêm khoảng 1%.</li>
<li>⚠️ Không xoá cookie, không mở shop ở tab khác, không thoát giữa chừng khi đang mua, nếu không sẽ không được cộng điểm.</li>
<li>Mức hoàn thay đổi liên tục, xem trên chính trang tích điểm.</li>
</ul>

<h2 id="phone">7. 📱 Điện thoại "1 yên" (一括1円)</h2>
<ul class="tips">
<li><b>Từ 27/12/2023:</b> giảm giá máy tối đa <b>44.000円</b>, kể cả mua máy không kèm hợp đồng (白ロム). Kiểu "一括1円" gần như không còn, chỉ còn "実質1円" (phải ký hợp đồng và trả lại máy sau một thời gian).</li>
<li>Năm 2026 Bộ Nội vụ (総務省) đang xem xét lại các ưu đãi chuyển mạng, dự kiến có kết luận vào mùa thu 2026, chưa có quy định mới.</li>
</ul>

<h2>📅 Lịch mua gợi ý</h2>
<ul class="tips">
<li><b>Mua online:</b> chờ マラソン trùng ngày 5/0 (Rakuten) hoặc ngày 5 của Yahoo, và luôn vào qua trang tích điểm.</li>
<li><b>Đồ điện máy:</b> dùng phiếu cổ đông ビックカメラ / エディオン, cộng thẻ tích điểm của cửa hàng.</li>
<li><b>Tháng 11:</b> Black Friday (Amazon / Yahoo). Năm nay Yahoo không có ngày 25/11.</li>
<li><b>Mua để bán kai:</b> so giá 9 tiệm trước khi bán 👉 <a href="/vi/">kaitoriprice.com/vi</a></li>
</ul>
<p><a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">👥 Hỏi đáp trong nhóm Facebook "Săn Giá Kaitori Nhật Bản" →</a></p>
<section><h2>Nguồn tham khảo</h2><ul class="small">
<li><a href="https://event.rakuten.co.jp/campaign/point-up/everyday/point/" rel="nofollow noopener" target="_blank">楽天 SPU（公式）</a></li>
<li><a href="https://www.r-zyunin.com/rakuten-tools/maximum-point" rel="nofollow noopener" target="_blank">楽天ポイント上限一覧</a></li>
<li><a href="https://shopping.yahoo.co.jp/promotion/campaign/guide/" rel="nofollow noopener" target="_blank">Yahoo!ショッピング お得ガイド（公式）</a></li>
<li><a href="https://appllio.com/yahoo-shopping-paypay-matsuri-check-list" rel="nofollow noopener" target="_blank">Yahoo!ショッピング 2026年10・11月キャンペーン</a></li>
<li><a href="https://gori.me/amazon/amazon-sale/156809" rel="nofollow noopener" target="_blank">Amazonブラックフライデー2026 予想</a></li>
<li><a href="https://pricey.jp/web/articles/4181" rel="nofollow noopener" target="_blank">ヨドバシ ポイント還元</a></li>
<li><a href="https://pay-route.co.jp/article/?p=4884" rel="nofollow noopener" target="_blank">ポイントサイト経由の注意点</a></li>
<li><a href="https://k-tai.watch.impress.co.jp/docs/news/1544945.html" rel="nofollow noopener" target="_blank">スマホ割引 原則4万円上限・白ロム割規制（ケータイWatch）</a></li>
<li><a href="https://selectra.jp/telecom/news/mnp-restrictions" rel="nofollow noopener" target="_blank">MNP特典規制の見直し 2026</a></li>
</ul></section>"""
    out = site / "guide" / "meo-mua-re"
    out.mkdir(parents=True, exist_ok=True)
    pv = page("7 cách mua hàng giảm giá ở Nhật: Rakuten, Yahoo, Amazon, điện máy, phiếu cổ đông | Kaitori Price",
              "Rà soát 01/11/2026: lịch sale Rakuten, ngày 5 Yahoo, Black Friday Amazon, điểm ヨドバシ, phiếu cổ đông, trang tích điểm, quy định điện thoại 1 yên.",
              "/guide/meo-mua-re/",
              f'<nav class="bc"><a href="/vi/">Trang chủ</a> › <a href="/guide/vi/">Mẹo & Hướng dẫn</a> › Mua hàng giảm giá</nav><article class="guide" lang="vi"><h1>🛒 7 cách mua hàng giảm giá ở Nhật</h1>{body_tips}</article>',
              [], updated)
    pv = pv.replace('<html lang="ja">', '<html lang="vi">', 1).replace(
        '<a class="hd-cta" href="/">全商品を比較 →</a>', '<a class="hd-cta" href="/vi/">So giá 9 tiệm →</a>', 1)
    (out / "index.html").write_text(pv, encoding="utf-8")
    extra.append(("/guide/meo-mua-re/", "weekly"))

    # ---------------------------------------------------------------- 6. Danh sách tiệm (VI) — lấy từ web chính thức 01/11/2026
    from urllib.parse import quote as _qq
    STORES = [  # (khu vực, tiệm, chi nhánh, địa chỉ hoặc "", giờ / ghi chú, trang chính thức)
        ("Tokyo", "森森買取", "秋葉原駅前店", "東京都千代田区神田佐久間町1丁目13 チョムチョム秋葉原 1F", "JR秋葉原駅 中央改札 徒歩1分", "https://www.morimori-kaitori.jp/inviting"),
        ("Tokyo", "森森買取", "新宿店", "東京都新宿区新宿2-7-4 アリサビル1F", "新宿三丁目駅 C5出口 徒歩3分", "https://www.morimori-kaitori.jp/inviting"),
        ("Tokyo", "森森買取", "高田馬場店", "東京都新宿区高田馬場2-14-6 アライビル1階", "高田馬場駅 徒歩2〜3分・不定休", "https://www.morimori-kaitori.jp/inviting"),
        ("Tokyo", "買取ルデヤ", "池袋・秋葉原・新宿・赤羽店", "", "10:00〜19:00（月〜土・祝）・日曜休み", "https://kaitori-rudeya.com/accessmap"),
        ("Tokyo", "ケータイゴッド", "新宿店", "東京都新宿区西新宿1-18-17 ラウンドクロス西新宿7階", "11:00〜20:00・不定休", "https://keitai-god.com/shop.php"),
        ("Tokyo", "ケータイゴッド", "池袋PARCO店", "東京都豊島区南池袋1-28-2 池袋PARCO 本館7F", "11:00〜21:00（買取受付20:00まで）・不定休", "https://keitai-god.com/shop.php"),
        ("Tokyo", "モバイル一番", "池袋駅前店", "東京都豊島区西池袋1-29-5 山の手ビル1F", "TEL 03-6912-6085", "https://www.mobile-ichiban.com/"),
        ("Tokyo", "モバイル一番", "赤羽店", "東京都北区赤羽南1-21-9", "TEL 03-5939-6588", "https://www.mobile-ichiban.com/"),
        ("Tokyo", "モバイル一番", "浮間舟渡店", "東京都北区浮間2-13-10", "TEL 03-6454-5032", "https://www.mobile-ichiban.com/"),
        ("Tokyo", "買取当番", "秋葉原支店", "東京都千代田区外神田1-2-9 ラオックス秋葉原本店 5階", "11:00〜19:00（最終受付18:45）・年中無休", "https://tobansyoji.co.jp/company/"),
        ("Tokyo", "PANDA買取", "日暮里", "東京都荒川区東日暮里1-17-11", "Giờ mở cửa: xem trang tiệm", "http://panda-kaitori.co.jp/shop.html"),
        ("Kanagawa / Saitama", "買取ルデヤ", "川崎店・大宮店", "", "10:00〜19:00（月〜土・祝）・日曜休み", "https://kaitori-rudeya.com/accessmap"),
        ("Kanagawa / Saitama", "買取当番", "川崎支店", "神奈川県川崎市川崎区砂子2-7-5 サン・ラビル1階", "11:00〜19:00（最終受付18:45）・年中無休", "https://tobansyoji.co.jp/company/"),
        ("Kanagawa / Saitama", "ゲストモバイル", "橋本・町田・八王子・相模原", "", "11:30〜19:00", "https://www.guestmobile.jp/%e5%ba%97%e9%a0%ad%e8%b2%b7%e5%8f%96/"),
        ("Osaka", "森森買取", "大阪なんば店", "大阪府大阪市浪速区難波中1-3-15 シャトー中山 1F", "11:00〜20:00・TEL 06-6964-8839", "https://www.morimori-kaitori.jp/inviting"),
        ("Osaka", "買取1丁目", "大阪難波店", "大阪府大阪市浪速区難波中1-13-8 なんばアリーナビル1F", "Kiểm tra giờ và đặt lịch trước", "https://www.1-chome.com/purchaseInStore"),
        ("Osaka", "モバイル一番", "大阪日本橋店", "大阪府大阪市浪速区日本橋4-10-6", "10:00〜19:00・TEL 06-7507-2600", "https://www.mobile-ichiban.com/kaitori_dyn_Content/HtmlParts/HtmlParts_TenpoNavi.html"),
        ("Osaka", "買取ホムラ", "なんば店", "大阪府大阪市浪速区難波中3-6-17 クリスタルコート NAMBA1F", "Đăng ký và chờ xác nhận trước khi đến", "https://kaitori-homura.com/how-to-sell?tab=store"),
        ("Nagoya", "買取1丁目", "名古屋店（2026/10/19 OPEN）", "愛知県名古屋市中区栄2-15-12 大橋ビル1F", "10:00〜19:00", "https://www.1-chome.com/"),
        ("Nagoya", "モバイル一番", "名古屋大須店", "愛知県名古屋市中区大須4丁目1-9 菱水ビル1F", "TEL 052-212-7981", "https://www.mobile-ichiban.com/"),
        ("Fukuoka", "森森買取", "福岡店", "", "天神駅 徒歩6分", "https://www.morimori-kaitori.jp/inviting"),
    ]
    regions = list(dict.fromkeys(r[0] for r in STORES))
    rows_html = []
    for reg in regions:
        branches = [r for r in STORES if r[0] == reg]
        rows_html.append(f'<h2 id="{e(reg.split()[0].lower())}">{e(reg)}</h2>')
        if reg != "Osaka":
            cards_ = []
            for _, shop, br, addr, info, url in branches:
                mp = f'<a href="https://www.google.com/maps/search/?api=1&query={_qq(shop + " " + (addr or br))}" target="_blank" rel="noopener nofollow">📍 Bản đồ</a>'
                cards_.append(f'<div class="store"><b>{e(shop)}</b> <span class="br">{e(br)}</span>'
                              f'{f"<p>{e(addr)}</p>" if addr else ""}<p class="small">🕘 {e(info)}</p>'
                              f'<p class="small">{mp} · <a href="{e(url)}" target="_blank" rel="noopener nofollow">Trang tiệm ↗</a></p></div>')
            rows_html.append(f'<div class="stores">{"".join(cards_)}</div>')
        if reg == "Osaka":
            rows_html.append(_osaka_iphone(phones, branches, updated, e, _qq))
            rows_html.append(_osaka_boxes(items.get("card", []), branches, updated, e, _qq))
        if reg == "Osaka":  # tiệm khác ở Osaka (chưa so giá) — theo trang tổng hợp, cần kiểm tra trước khi đi
            OSAKA_MORE = [
                ("イオシス", "大阪買取センター", "大阪府大阪市浪速区難波中2-5-14", "なんば・恵美須町 徒歩6分・11:00〜19:30"),
                ("じゃんぱら", "大阪本店", "大阪府大阪市浪速区難波中2-1-21 じゃんぱら難波ビル1F", "南海なんば 徒歩3分・11:30〜20:00"),
                ("モバックス", "日本橋4丁目本店", "大阪府大阪市浪速区日本橋4-11-10 大南ビル1F", "恵美須町 徒歩約4分・10:30〜20:00"),
                ("モバステ", "大阪店", "大阪府大阪市浪速区日本橋4-11-6", "南海なんば 徒歩6分・11:30〜20:00"),
                ("JCKA", "大阪日本橋店", "大阪府大阪市浪速区日本橋5-13-7 上田ビル", "11:00〜19:00"),
                ("フォンサルドットコム", "大阪なんば日本橋店", "大阪府大阪市浪速区日本橋5-9-12 日本橋総合案内所内", "恵美須町 徒歩3分・11:00〜19:30"),
                ("ODAモバイル", "日本橋三丁目店", "大阪府大阪市浪速区日本橋3-6-1 本田ビル2F", "10:30〜20:00"),
                ("ゲオモバイル", "大阪なんば店", "大阪府大阪市中央区難波千日前7-8", "11:00〜20:00"),
                ("スマートバイヤー", "梅田店", "大阪府大阪市北区梅田1-3-1 大阪駅前第1ビル1F", "梅田 徒歩約5分・12:00〜20:00"),
                ("アメモバ", "大阪・梅田店", "大阪府大阪市北区梅田1-1-3 大阪駅前第3ビル地下2F", "大阪駅 徒歩約3分・11:00〜19:30"),
                ("カウモバイル", "大阪梅田本店", "大阪府大阪市北区角田町1-10 黒船ビル2F", "阪急梅田 徒歩2分・11:30〜14:00 / 15:00〜19:00"),
                ("ゲオモバイル", "大阪駅前第3ビル店", "大阪府大阪市北区梅田1-1-3 B2F", "11:00〜20:00"),
            ]
            more = "".join(
                f'<div class="store"><b>{e(sh)}</b> <span class="br">{e(br)}</span><p>{e(ad)}</p><p class="small">🕘 {e(info)}</p>'
                f'<p class="small"><a href="https://www.google.com/maps/search/?api=1&query={_qq(sh + " " + ad)}" target="_blank" rel="noopener nofollow">📍 Bản đồ</a></p></div>'
                for sh, br, ad, info in OSAKA_MORE)
            rows_html.append('<h3>Osaka: các tiệm khác (web chưa so giá)</h3>'
                             '<p class="small">Khu 日本橋・なんば và 梅田 có rất nhiều tiệm thu mua iPhone, máy game. Thông tin lấy từ '
                             '<a href="https://linx-as.co.jp/buyshops/osaka-city/" target="_blank" rel="noopener nofollow">trang tổng hợp</a> (01/11/2026), '
                             'chưa đối chiếu với web từng tiệm, nên kiểm tra giờ mở cửa và việc tiệm có nhận hàng mới hay không trước khi đi.</p>'
                             f'<div class="stores">{more}</div>')
    toc = " · ".join(f'<a href="#{e(r.split()[0].lower())}">{e(r)}</a>' for r in regions)
    body_st = f"""
<p>Địa chỉ, giờ mở cửa và ga gần nhất của các tiệm kaitori mà web đang so giá. <b>Lấy từ trang chính thức của từng tiệm ngày 01/11/2026.</b>
Giờ mở cửa và ngày nghỉ có thể thay đổi, nên kiểm tra trang tiệm hoặc gọi trước khi đi.</p>
<p class="pt-note">💡 Ở xa tiệm? Hầu hết các tiệm có <b>gửi bưu điện (郵送買取)</b>: gửi hàng đi, tiệm chuyển khoản. Trước khi đi hoặc gửi, so giá 9 tiệm ở <a href="/vi/">kaitoriprice.com/vi</a>.</p>
<nav class="toc"><b>Khu vực:</b> {toc}</nav>
<p>Osaka · <a href="#osaka-iphone-18-pro-max">Giá iPhone 18 Pro Max 256GB</a> · <a href="#osaka-card-boxes">Giá box Pokémon và One Piece</a></p>
{"".join(rows_html)}
<h2>Ngày lễ (lịch đỏ) và Chủ nhật: tiệm nào ở Tokyo/Kanagawa mở?</h2>
<p>23/11: nhiều người hỏi trong nhóm "lịch đỏ có tiệm nào mở thu 18 Pro Max không". Theo giờ mở cửa ghi trên trang chính thức (01/11/2026):</p>
<ul class="tips">
<li><b>買取当番</b> (秋葉原・川崎): <b>mở cả năm (年中無休)</b>, 11:00–19:00, nhận hàng tới 18:45.</li>
<li><b>買取ルデヤ</b> (池袋・秋葉原・新宿・赤羽・川崎・大宮): <b>mở ngày lễ</b> (月〜土・祝 10:00–19:00), <b>nghỉ Chủ nhật</b>.</li>
<li><b>ケータイゴッド</b> và <b>森森買取</b>: nghỉ không cố định (不定休) — xem lịch trên trang tiệm trước khi đi.</li>
</ul>
<p class="small">Giờ có thể đổi dịp lễ/Tết; gọi hoặc xem trang tiệm trước khi đi. Không đi được thì nhiều tiệm nhận gửi bưu điện.</p>
<h2>Mang gì khi đi bán?</h2>
<ul class="tips"><li>Thẻ cư trú (在留カード) hoặc bằng lái xe: bắt buộc</li><li>Máy còn nguyên seal, đủ hộp và phụ kiện</li><li>Nhiều tiệm cần đăng ký thành viên online trước (ví dụ 森森買取)</li></ul>
<p><a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">👥 Hỏi kinh nghiệm bán ở từng tiệm trong nhóm Facebook →</a></p>"""
    out = site / "guide" / "tiem-kaitori"
    out.mkdir(parents=True, exist_ok=True)
    pv = page("Danh sách tiệm kaitori ở Tokyo, Osaka, Nagoya: địa chỉ, giờ mở cửa | Kaitori Price",
              "So giá iPhone 18 Pro Max 256GB, box Pokémon và One Piece ở Namba và Nipponbashi. Xem nguồn giá, bản đồ và danh sách tiệm tại Tokyo, Osaka, Nagoya.",
              "/guide/tiem-kaitori/",
              f'<nav class="bc"><a href="/vi/">Trang chủ</a> › <a href="/guide/vi/">Mẹo & Hướng dẫn</a> › Danh sách tiệm</nav><article class="guide" lang="vi"><h1>📍 Danh sách tiệm kaitori (Tokyo, Osaka, Nagoya)</h1>{body_st}</article>',
              [], updated)
    pv = pv.replace('<html lang="ja">', '<html lang="vi">', 1).replace(
        '<a class="hd-cta" href="/">全商品を比較 →</a>', '<a class="hd-cta" href="/vi/">So giá 9 tiệm →</a>', 1)
    (out / "index.html").write_text(pv, encoding="utf-8")
    extra.append(("/guide/tiem-kaitori/", "weekly"))

    # ---------------------------------------------------------------- 7. Huỷ / trả iPhone (VI) — rà soát 02/11/2026
    def vi_page(path, title, desc, crumb, h1, body):
        out = site / path.strip("/")
        out.mkdir(parents=True, exist_ok=True)
        pv = page(title, desc, path,
                  f'<nav class="bc"><a href="/vi/">Trang chủ</a> › <a href="/guide/vi/">Mẹo & Hướng dẫn</a> › {e(crumb)}</nav>'
                  f'<article class="guide" lang="vi"><h1>{e(h1)}</h1>{body}</article>', [], updated)
        pv = pv.replace('<html lang="ja">', '<html lang="vi">', 1).replace(
            '<a class="hd-cta" href="/">全商品を比較 →</a>', '<a class="hd-cta" href="/vi/">So giá 9 tiệm →</a>', 1)
        (out / "index.html").write_text(pv, encoding="utf-8")
        extra.append((path, "daily"))

    from . import ps5_stock
    vi_page(ps5_stock.PAGE, "Mua PS5 Pro ở đâu tại Nhật? Theo dõi giá và tồn kho | Kaitori Price",
            "Kiểm tra các nguồn bán PS5 Pro CFI-7100B01 và CFI-7000B01 ở Nhật, giá mới nhất và link trang bán.",
            "Tồn kho PS5 Pro", "Mua PS5 Pro ở đâu tại Nhật?", ps5_stock.section(site / "data", e))

    SRC = ('<p class="small">Nguồn: <a href="https://www.apple.com/jp/shop/help/returns_refund" target="_blank" rel="noopener nofollow">Apple 返品・返金</a> · '
           '<a href="https://www.softbank.jp/support/faq/view/12278" target="_blank" rel="noopener nofollow">SoftBank FAQ</a> · '
           '<a href="https://www.showcase-tv.com/mobile/iphone-duo-cancel/" target="_blank" rel="noopener nofollow">bài tổng hợp cách huỷ đặt trước (16/10/2026)</a> · '
           '<a href="https://www.soumu.go.jp/main_content/000877865.pdf" target="_blank" rel="noopener nofollow">tài liệu 総務省</a>. '
           'Rà soát ngày 02/11/2026. Quy định có thể thay đổi, nên xem lại trang chính thức trước khi làm.</p>')
    CTA = '<p class="cta"><a href="/vi/?q=iPhone">Xem giá kai iPhone ở 9 tiệm (cập nhật mỗi giờ) →</a></p>'

    body_huy = f"""
<p>Giá kai iPhone giảm, nhiều người muốn <b>huỷ đơn đã đặt</b> để khỏi bán lỗ. Bài này tóm tắt cách huỷ ở Apple Store và các nhà mạng
sao cho <b>không mất phí</b>. Nguyên tắc quan trọng nhất: <b>huỷ trước khi hàng được gửi đi</b>. Sau khi đã giao hàng, việc huỷ sẽ thành
<b>trả hàng</b>, khó hơn nhiều, và ở một số nơi iPhone không được trả.</p>
<nav class="toc"><b>Mục lục</b><ol><li><a href="#apple">Apple Store</a></li><li><a href="#docomo">docomo</a></li><li><a href="#au">au</a></li>
<li><a href="#sb">SoftBank</a></li><li><a href="#rakuten">Rakuten Mobile</a></li><li><a href="#hopdong">Hợp đồng sim đi kèm</a></li><li><a href="#ruiro">Rủi ro huỷ nhiều lần</a></li></ol></nav>

<h2 id="apple">🍎 Apple Store (online)</h2>
<ul class="tips">
<li><b>Chưa gửi hàng:</b> đăng nhập Apple Account → trang <b>ご注文状況</b> → chọn đơn → <b>商品のキャンセル</b>. Đã trả tiền thì Apple hoàn lại số tiền đã thanh toán.</li>
<li>Khi đơn đã chuyển sang <b>出荷準備中</b> hoặc <b>出荷完了</b> thì không tự huỷ được nữa. Lúc đó dùng cách <a href="/guide/tra-iphone-apple/">trả máy trong 14 ngày</a>.</li>
<li>Thanh toán ở konbini hoặc chuyển khoản mà <b>không trả tiền trong 2 tuần</b> thì đơn tự huỷ (theo bài tổng hợp, trang trợ giúp của Apple không ghi rõ).</li>
<li>Apple không công bố hạn chót cụ thể. Muốn huỷ thì <b>huỷ càng sớm càng tốt</b>, đừng đợi tới ngày giao.</li>
</ul>
<h3 id="hoantien">💳 Huỷ rồi mà tiền chưa về, hoặc thấy bị trừ 2 lần?</h3>
<ul class="tips">
<li>Theo hướng dẫn của Apple (được trích lại trên Apple Community): thẻ tín dụng <b>bị tính tiền khi máy xuất kho</b>. Huỷ trước khi xuất kho thì thường chỉ là <b>tạm giữ hạn mức (与信)</b>, chưa phải trừ tiền thật, và việc mở lại hạn mức "có thể mất một thời gian".</li>
<li>Mở lại hạn mức nhanh hay chậm <b>tuỳ công ty thẻ</b>. Người dùng kể từ vài ngày tới vài tuần, có trường hợp lâu hơn; đây là trải nghiệm cá nhân, không phải cam kết của Apple.</li>
<li>Nếu đã bị tính tiền thật, tiền hoàn thường hiện thành <b>dòng âm (マイナス)</b> trên sao kê tháng sau hoặc tháng sau nữa.</li>
<li><b>Thẻ debit (デビットカード)</b>: khác thẻ tín dụng, khoản tạm giữ lúc đặt hàng thường bị <b>trừ thẳng khỏi tài khoản</b>. Apple ghi tiền hoàn có thể mất <b>tới khoảng 30 ngày</b> mới hiện; người dùng debit trên Apple Community kể có ngân hàng mất <b>45–60 ngày</b> (tuỳ quy định từng ngân hàng). Quá 30 ngày chưa thấy thì hỏi cả Apple và ngân hàng phát hành thẻ. Nguồn: <a href="https://discussionsjapan.apple.com/thread/255794218" target="_blank" rel="noopener nofollow">Apple Community</a>.</li>
<li>Thấy "trừ 2 lần": xem trong app thẻ khoản đó là <b>tạm giữ</b> hay <b>đã chốt</b>. Lâu không thấy thay đổi thì hỏi công ty thẻ và Apple (0120-993-993). Nguồn: <a href="https://discussionsjapan.apple.com/thread/255794218" target="_blank" rel="noopener nofollow">Apple Community</a>.</li>
</ul>

<h2 id="docomo">📶 docomo</h2>
<ul class="tips">
<li>Huỷ đặt trước: đăng nhập <b>dアカウント</b> → trang <b>予約状況の確認</b> → huỷ.</li>
<li>⚠️ Theo bài tổng hợp, chế độ trả hàng (返品保証) của docomo Online Shop <b>chỉ áp dụng cho Android, iPhone không được trả</b>. Vì vậy iPhone đặt ở docomo phải huỷ trước khi gửi hàng.</li>
</ul>

<h2 id="au">📶 au</h2>
<ul class="tips">
<li>Tự huỷ được <b>tới trước khi bắt đầu chuẩn bị gửi hàng</b>.</li>
<li>Đổi máy (機種変更): đăng nhập bằng <b>au ID</b>. Mở số mới hoặc chuyển mạng (新規・のりかえ): cần <b>số đặt trước (予約番号) và mật khẩu</b> trong email xác nhận. Giữ lại email này tới khi xong việc.</li>
</ul>

<h2 id="sb">📶 SoftBank</h2>
<ul class="tips">
<li>Sau khi đặt, <b>gần như không đổi được</b> màu, dung lượng, số lần trả góp. Muốn đổi thì phải <b>huỷ rồi đặt lại</b>.</li>
<li>Cách huỷ khác nhau tuỳ tình trạng đơn, xem ở trang FAQ của SoftBank Online Shop (cần <b>số tiếp nhận 受付番号</b>). Đặt ở cửa hàng thì liên hệ chính cửa hàng đó.</li>
<li>SoftBank không ghi hạn chót huỷ, nên làm sớm.</li>
</ul>

<h2 id="rakuten">📶 Rakuten Mobile</h2>
<ul class="tips"><li>Chỉ huỷ được <b>trước khi đơn đăng ký được tiếp nhận xong</b>.</li></ul>

<h2 id="hopdong">📄 Hợp đồng sim đi kèm</h2>
<ul class="tips">
<li><b>Trả máy cho Apple không tự huỷ hợp đồng nhà mạng.</b> Hợp đồng sim phải tự huỷ với nhà mạng.</li>
<li><b>初期契約解除 (huỷ trong 8 ngày):</b> là chế độ huỷ <b>hợp đồng sim</b> (ví dụ sóng yếu, giải thích không đủ). Phí tháng tính theo ngày, phí gọi và dữ liệu đã dùng vẫn phải trả. Chế độ này <b>không phải</b> là trả máy.</li>
</ul>

<h2 id="ruiro">⚠️ Rủi ro khi mở rồi huỷ hợp đồng nhiều lần</h2>
<ul class="tips">
<li>Tài liệu của 総務省 (2023) ghi nhận có đại lý nói rằng huỷ sớm (ví dụ trong 3 hoặc 6 tháng) sẽ bị đưa vào <b>danh sách đen</b>. Mở rồi huỷ liên tục có rủi ro bị từ chối hợp đồng sau này.</li>
<li>Theo tin tổng hợp, Y!mobile thu <b>phí huỷ hợp đồng tối đa 1.100円</b> với hợp đồng đăng ký từ 01/07/2026. Xu hướng là các nhà mạng siết chuyện mở rồi huỷ nhanh.</li>
<li>Huỷ <b>đơn đặt trước khi chưa giao</b> đơn giản hơn nhiều so với huỷ hợp đồng sau khi đã nhận máy.</li>
</ul>

<p class="pt-note">💡 Chưa chắc nên huỷ? Đọc <a href="/guide/gia-iphone-giam/">Giá kai iPhone giảm: huỷ, bán ngay hay giữ?</a> và so giá 9 tiệm trước khi quyết định.</p>
{CTA}{SRC}"""
    vi_page("/guide/huy-iphone/", "Cách huỷ đơn iPhone không mất phí: Apple Store, docomo, au, SoftBank | Kaitori Price",
            "Huỷ đơn đặt iPhone trước khi gửi hàng ở Apple Store, docomo, au, SoftBank, Rakuten Mobile. Điều cần biết về hợp đồng sim và rủi ro danh sách đen.",
            "Huỷ đơn iPhone", "❌ Cách huỷ đơn iPhone không mất phí", body_huy)

    body_tra = f"""
<p>Nếu đơn Apple Store đã gửi đi, không huỷ được nữa, vẫn có thể <b>trả máy trong 14 ngày</b>. Đây là điều kiện ghi trên trang chính thức của Apple Nhật.</p>
<h2>Điều kiện trả máy</h2>
<ul class="tips">
<li><b>Trong 14 ngày</b> kể từ khi nhận hàng, iPhone <b>không hư hại</b>, kèm phụ kiện đi kèm.</li>
<li>Phải ở <b>tình trạng ban đầu, đủ linh kiện, phụ kiện và hộp</b>. Giữ lại hộp, giấy, cáp, đừng vứt đi.</li>
<li>Chỉ trả <b>tại Nhật</b> (nước đã mua).</li>
<li>Hoàn tiền qua ngân hàng thì <b>chỉ vào tài khoản đứng tên người mua</b>. Apple có thể kiểm tra máy trước khi hoàn tiền.</li>
</ul>
<h2>Các bước trước khi gửi trả</h2>
<ul class="tips">
<li><b>Tắt "Tìm iPhone" (アクティベーションロック)</b> nếu đã bật. Apple có thể từ chối nhận máy còn khoá.</li>
<li>Nếu có hợp đồng sim đi kèm: <b>tự huỷ hợp đồng với nhà mạng</b>. Trả máy không tự huỷ hợp đồng.</li>
<li>Bắt đầu trả hàng từ trang <b>ご注文状況</b> trên Apple Store online.</li>
</ul>
<h2>⚠️ Khi nào bị trừ phí 15%</h2>
<p>Bình thường trả máy trong 14 ngày không có phí. Nhưng Apple ghi rõ sẽ thu <b>phí trả hàng 15% mỗi sản phẩm</b> với
<b>đơn mua số lượng lớn</b> hoặc khi nghi ngờ trả hàng, huỷ đơn bất thường. Mua nhiều máy để bán lại rồi trả hàng loạt dễ bị phí này.</p>
<h2>Ở nhà mạng thì sao?</h2>
<p>Quy định trả máy của nhà mạng khác Apple. Ví dụ docomo Online Shop không nhận trả iPhone (xem <a href="/guide/huy-iphone/#docomo">bài huỷ đơn</a>).
Với máy mua ở nhà mạng, hãy huỷ trước khi gửi hàng.</p>
{CTA}{SRC}"""
    vi_page("/guide/tra-iphone-apple/", "Trả iPhone cho Apple trong 14 ngày: điều kiện, phí 15% | Kaitori Price",
            "Điều kiện trả iPhone mua ở Apple Store Nhật trong 14 ngày, cần tắt Tìm iPhone, huỷ hợp đồng sim, khi nào bị phí 15%.",
            "Trả iPhone cho Apple", "↩️ Trả iPhone cho Apple trong 14 ngày", body_tra)

    trs = []
    for it in ip18:
        ps = sorted(it["prices"].items(), key=lambda kv: -kv[1]["price"])
        (s1, p1), low = ps[0], ps[-1]
        link = f'<a href="/p/{it["_slug"]}/">{e(it["name"])}</a>' if it.get("_slug") else e(it["name"])
        trs.append(f"<tr><td>{link}</td><td><b>{_yen(p1['price'])}</b><br><small>{e(shops.get(s1, {}).get('name', s1))}</small></td>"
                   f"<td>{_yen(p1['price'] - low[1]['price']) if len(ps) > 1 else '—'}</td><td>{it['n_shops']}</td></tr>")
    tbl = ('<div class="tw"><table class="pt"><thead><tr><th>Mẫu</th><th>Giá kai cao nhất</th><th>Chênh cao–thấp</th><th>Số tiệm</th></tr></thead>'
           f"<tbody>{''.join(trs)}</tbody></table></div>") if trs else ""
    body_gia = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá kai iPhone giảm thì có 3 lựa chọn: <b>huỷ đơn</b>, <b>bán ngay</b> hoặc <b>giữ chờ giá</b>. Không có cách nào chắc chắn đúng,
nhưng tính đúng con số thì quyết định dễ hơn.</p>
<h2>Giá kai iPhone 18 / Duo mới nhất (máy mới, chưa mở)</h2>
{tbl}
<p class="small">Bấm tên mẫu để xem giá từng tiệm và biểu đồ giá.</p>
<h2>Cách tính nhanh</h2>
<ul class="tips">
<li><b>Lời / lỗ = giá kai cao nhất − (giá mua − điểm thưởng nhận được)</b>. Nhớ trừ cả phí đi lại hoặc phí gửi bưu điện.</li>
<li>Các tiệm lệch nhau có khi vài nghìn tới vài chục nghìn yên, đừng chỉ hỏi 1 tiệm.</li>
<li>Màu, dung lượng có thể bị trừ tiền khác nhau giữa các tiệm, xem ghi chú trên trang giá.</li>
</ul>
<h2>Khi nào nên làm gì?</h2>
<ul class="tips">
<li><b>Huỷ:</b> khi tính ra lỗ và đơn <b>chưa gửi hàng</b>, huỷ được miễn phí. Xem <a href="/guide/huy-iphone/">cách huỷ từng nơi</a>.</li>
<li><b>Trả máy:</b> đã nhận máy ở Apple Store, còn trong 14 ngày, chưa hư hại. Xem <a href="/guide/tra-iphone-apple/">điều kiện trả</a>. Mua số lượng lớn có thể bị phí 15%.</li>
<li><b>Bán ngay:</b> khi vẫn còn lời, hoặc lỗ ít hơn chi phí huỷ. Chọn tiệm giá cao nhất, có thể <a href="/guide/yoyaku-kaitori/">đặt giữ giá (予約買取)</a> trước khi máy về.</li>
<li><b>Giữ chờ giá:</b> là đánh cược. Máy mới thường mất giá theo thời gian, và khi đã mở hộp hoặc kích hoạt thì không còn bán được giá "mới chưa mở".</li>
</ul>
<p class="pt-note">📈 Giá 9 tiệm cập nhật mỗi giờ, theo dõi trước khi quyết định: <a href="/vi/?q=iPhone">kaitoriprice.com/vi</a></p>
<p class="small">Bài chỉ để tham khảo, không phải lời khuyên đầu tư. Giá trong bảng là giá công khai trên web các tiệm, giá thực tế khi bán có thể khác.</p>"""
    vi_page("/guide/gia-iphone-giam/", "Giá kai iPhone giảm: nên huỷ, bán ngay hay giữ? | Kaitori Price",
            "Bảng giá kai iPhone 18 / Duo mới nhất ở 9 tiệm, cách tính lời lỗ và khi nào nên huỷ đơn, trả máy, bán ngay.",
            "Giá iPhone giảm", "📉 Giá kai iPhone giảm: huỷ, bán ngay hay giữ?", body_gia)

    # ---------------------------------------------------------------- 8. Lừa đảo khi giao dịch trực tiếp (VI) — 03/11/2026
    body_lua = f"""
<p>Các nhóm mua bán iPhone giữa người Việt ở Nhật rất tiện, nhưng cũng là chỗ kẻ gian nhắm tới. Dưới đây là những kiểu lừa hay gặp
và cách tự bảo vệ, cho cả <b>người mua</b> lẫn <b>người bán</b>.</p>

<h2 id="vat-la">📦 Hộp còn seal nhưng bên trong là vật lạ, không phải iPhone</h2>
<p>Kiểu lừa nguy hiểm nhất với hàng "nguyên seal": hộp thật, màng co trông như mới, nhưng bên trong là cục đá, xà phòng, hộp giấy
hoặc máy rẻ tiền. Người mua không dám bóc vì sợ mất giá "chưa mở", về nhà mới phát hiện.</p>
<ul class="tips">
<li><b>Hẹn giao dịch ngay tại quầy tiệm kaitori</b> (hoặc gần đó): nhờ tiệm kiểm tra / định giá, hoặc bán thẳng cho tiệm. Kẻ gian thường từ chối đi tiệm.</li>
<li><b>Xem kỹ màng co (シュリンク):</b> màng bị nhăn, có vết keo, mép dán lại bằng nhiệt không đều, dải xé bị lệch là dấu hiệu đã bóc ra dán lại.</li>
<li><b>Đối chiếu số trên nhãn hộp:</b> chụp lại số serial / IMEI in trên nhãn, kiểm tra trên trang của Apple (checkcoverage.apple.com) xem số có thật và đúng mẫu không. Số không tồn tại hoặc sai mẫu → không mua.</li>
<li><b>So cảm giác cầm:</b> hộp quá nhẹ, quá nặng, hoặc lắc nghe tiếng lạ thì dừng lại.</li>
<li><b>Mua nhiều máy:</b> đừng để người bán "cho xem 1 hộp, giao hộp khác". Kiểm tra từng hộp và cầm luôn hộp đã kiểm.</li>
<li><b>Giá rẻ bất thường</b> (thấp hơn giá kai cao nhất nhiều) là dấu hiệu nguy hiểm. Xem giá kai thật trước: <a href="/vi/?q=iPhone">bảng giá 9 tiệm</a>.</li>
</ul>

<h2>💸 Chuyển khoản / PayPay giả</h2>
<ul class="tips">
<li>Ảnh chụp màn hình "đã chuyển khoản" rất dễ làm giả. <b>Chỉ giao máy khi tiền đã vào tài khoản của bạn</b> (mở app ngân hàng của chính bạn để xem).</li>
<li>Người mua hối thúc "chuyển rồi, ngân hàng chậm" → không giao, chờ tiền vào.</li>
<li>Giá trị lớn thì ưu tiên tiền mặt, đếm tại chỗ ở nơi đông người.</li>
</ul>

<h2>🎁 "Bạn trúng iPhone, chuyển phí để nhận máy"</h2>
<ul class="tips">
<li>Tin nhắn / cuộc gọi báo "trúng thưởng iPhone 18 Pro Max", rồi đòi chuyển trước "phí ship", "thuế", "phí nhận thưởng" là kiểu lừa quen thuộc. <b>Giải thưởng thật không bắt bạn trả tiền trước để nhận.</b></li>
<li>Không chuyển tiền, không gửi ảnh thẻ cư trú, mã OTP hay thông tin thẻ cho bên "trao giải". Muốn chắc thì tự tìm số điện thoại chính thức của bên tổ chức để hỏi, đừng gọi lại số trong tin nhắn.</li>
<li>Đã lỡ chuyển: giữ lại tin nhắn và biên lai, báo ngân hàng ngay và gọi cảnh sát <b>#9110</b>.</li>
</ul>

<h2>🔒 Máy bị khoá hoặc bị chặn mạng</h2>
<ul class="tips">
<li><b>Khoá kích hoạt (Tìm iPhone / iCloud):</b> máy đã kích hoạt mà người bán không đăng xuất được iCloud thì máy gần như vô dụng.</li>
<li><b>利用制限 (hạn chế sử dụng):</b> máy mua trả góp ở nhà mạng chưa trả hết có thể bị đánh dấu △, nếu không trả tiếp sẽ thành × và bị chặn sóng.
Nhiều tiệm kai <b>không mua máy △</b>. Kiểm tra IMEI trên trang 利用制限確認 của docomo / au / SoftBank trước khi mua máy mạng.</li>
</ul>

<h2>🧾 Với người bán</h2>
<ul class="tips">
<li>Người mua "kiểm tra máy" rồi tráo máy khác trả lại: không rời mắt khỏi máy, giao máy cuối cùng sau khi đã nhận đủ tiền.</li>
<li>Không nhận bán hộ máy của người lạ: máy có thể là đồ trộm cắp hoặc mua bằng thẻ gian lận, người bán có thể bị liên luỵ.</li>
<li>Tiệm kaitori luôn yêu cầu giấy tờ (thẻ cư trú…) và ghi lại thông tin người bán. Bán cho tiệm thường an toàn hơn bán cho người lạ.</li>
</ul>

<h2>Bị lừa rồi thì làm gì?</h2>
<ul class="tips">
<li>Giữ lại toàn bộ tin nhắn, ảnh, số tài khoản, ảnh hộp và nhãn hộp.</li>
<li>Báo cảnh sát: gọi <b>110</b> nếu khẩn cấp, hoặc <b>#9110</b> (đường dây tư vấn của cảnh sát) để hỏi cách trình báo.</li>
<li>Báo admin nhóm Facebook để cảnh báo người khác.</li>
</ul>
<p class="pt-note">💡 Cách an toàn nhất để biết giá đúng và tránh bị ép giá: <a href="/vi/">so giá 9 tiệm cập nhật mỗi giờ</a>, rồi bán thẳng cho tiệm trả cao nhất.</p>
<p class="small">Bài tổng hợp kinh nghiệm chung để tham khảo, không phải tư vấn pháp lý. Gặp tình huống cụ thể hãy hỏi cảnh sát (#9110).</p>"""
    vi_page("/guide/lua-dao-iphone/", "Cảnh giác lừa đảo khi mua bán iPhone trực tiếp ở Nhật: hộp seal có vật lạ, chuyển khoản giả | Kaitori Price",
            "Các kiểu lừa khi gặp trực tiếp mua bán iPhone giữa người Việt ở Nhật: hộp nguyên seal bên trong là vật lạ, ảnh chuyển khoản giả, máy bị khoá iCloud hoặc 利用制限. Cách kiểm tra và xử lý.",
            "Cảnh giác lừa đảo", "⚠️ Cảnh giác lừa đảo khi mua bán iPhone trực tiếp", body_lua)

    # ---------------------------------------------------------------- 9. Bán cho người dùng hay bán kai (VI, số liệu thật)
    rows_u = []
    for it in ip18:
        msrp = it.get("msrp")
        if not msrp:
            continue
        ps = sorted(it["prices"].items(), key=lambda kv: -kv[1]["price"])
        s1, p1 = ps[0]
        user = msrp - 5000
        d = p1["price"] - user
        link = f'<a href="/p/{it["_slug"]}/">{e(it["name"])}</a>' if it.get("_slug") else e(it["name"])
        verdict = "Kai cao hơn" if d > 0 else ("Ngang nhau" if d == 0 else "Bán người dùng cao hơn")
        rows_u.append(f"<tr><td>{link}</td><td>{_yen(msrp)}</td><td>{_yen(user)}</td><td><b>{_yen(p1['price'])}</b><br><small>{e(shops.get(s1, {}).get('name', s1))}</small></td>"
                      f"<td>{'+' if d > 0 else ''}{d:,}円<br><small>{verdict}</small></td></tr>")
    tbl_u = ('<div class="tw"><table class="pt"><thead><tr><th>Mẫu</th><th>Giá Apple</th><th>Apple −5.000</th><th>Kai cao nhất</th><th>Kai − (Apple−5.000)</th></tr></thead>'
             f"<tbody>{''.join(rows_u)}</tbody></table></div>") if rows_u else "<p>Chưa có số liệu.</p>"
    body_u = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Trong các nhóm hay thấy giá <b>"app −5s"</b> (giá Apple trừ 5.000円) khi bán cho người dùng. Bảng dưới so mức đó với
<b>giá kai cao nhất</b> trong 9 tiệm, để biết bán cho ai lợi hơn.</p>
{tbl_u}
<h2>Đọc bảng thế nào?</h2>
<ul class="tips">
<li><b>Số dương</b>: tiệm kai đang trả cao hơn mức app −5s → bán kai lợi hơn, lại nhanh và an toàn hơn gặp người lạ.</li>
<li><b>Số âm</b>: bán cho người dùng ở mức app −5s được nhiều hơn. Nhưng nhớ rủi ro khi gặp trực tiếp: <a href="/guide/lua-dao-iphone/">cảnh giác lừa đảo</a>.</li>
<li>Giá kai là máy <b>mới, chưa mở</b>. Một số màu bị tiệm trừ tiền, xem <a href="/guide/tru-mau-iphone/">bảng trừ màu</a>.</li>
<li>Giá Apple lấy theo giá niêm yết các tiệm ghi (có thể khác giá Apple Store theo màu).</li>
</ul>
<p class="pt-note">📈 Giá đổi nhiều lần mỗi ngày, xem trước khi chốt: <a href="/vi/?q=iPhone">kaitoriprice.com/vi</a></p>
<p class="small">Chỉ để tham khảo, không phải lời khuyên mua bán.</p>"""
    vi_page("/guide/ban-nguoi-dung-hay-kai/", "Bán iPhone cho người dùng (app −5s) hay bán kai? Bảng so sánh hôm nay | Kaitori Price",
            "So sánh giá Apple −5.000円 với giá kai cao nhất 9 tiệm cho từng mẫu iPhone 18 / Duo, cập nhật mỗi giờ.",
            "Bán người dùng hay kai", "⚖️ Bán cho người dùng (app −5s) hay bán kai?", body_u)

    # ---------------------------------------------------------------- 10. Bảng trừ màu từng tiệm (VI, từ ghi chú của tiệm)
    def _cnote(t):  # chỉ giữ phần trừ màu, bỏ câu điều kiện phía sau (店頭… / 郵送… / △…)
        t = re.sub(r"色減額[:：]?", "", t or "")
        return re.split(r"\s*(?:店頭|郵送|△|※)", t)[0].strip()[:90]
    COLOR = re.compile(r"ブラック|シルバー|グレイシャー|ホワイト|オレンジ|ブルー|ディープ|コズミック|ピンク|グリーン|パープル|レッド|色減額|White|Black|Silver|Blue", re.I)
    rows_c = []
    for it in ip18:
        notes = [(shops.get(s, {}).get("name", s), p.get("note", "")) for s, p in it["prices"].items()
                 if COLOR.search(p.get("note", "") or "") and re.search(r"-\s?[\d,]+", p.get("note", "") or "")]
        if not notes:
            continue
        link = f'<a href="/p/{it["_slug"]}/">{e(it["name"])}</a>' if it.get("_slug") else e(it["name"])
        cell = "<br>".join(f"<b>{e(n)}</b>: {e(_cnote(t))}" for n, t in notes)
        rows_c.append(f"<tr><td>{link}</td><td>{cell}</td></tr>")
    tbl_c = ('<div class="tw"><table class="pt"><thead><tr><th>Mẫu</th><th>Tiệm trừ tiền theo màu (đúng như tiệm ghi)</th></tr></thead>'
             f"<tbody>{''.join(rows_c)}</tbody></table></div>") if rows_c else "<p>Hiện chưa tiệm nào ghi trừ màu.</p>"
    body_c = f"""
<p class="upd">Cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Cùng một mẫu iPhone, nhiều tiệm kai <b>trừ tiền theo màu</b> (ví dụ ブラック −9.000円). Màu không có trong ghi chú của tiệm thường được
mua đủ giá. Bảng dưới lấy <b>đúng ghi chú các tiệm đăng trên web</b>; tiệm không có trong bảng là tiệm không ghi trừ màu.</p>
{tbl_c}
<h2>Mẹo</h2>
<ul class="tips">
<li>Máy màu bị trừ ở tiệm A có thể <b>không bị trừ ở tiệm B</b>, nên với màu bị trừ càng phải so nhiều tiệm.</li>
<li>Tên màu tiếng Nhật: ブラック = đen, シルバー = bạc, ホワイト = trắng, ブルー = xanh dương, オレンジ = cam, グレイシャー = xanh băng.</li>
<li>Mức trừ có thể đổi trong ngày, xem lại ngay trước khi mang máy đi bán.</li>
</ul>
<p class="pt-note">📈 Giá và ghi chú từng tiệm: <a href="/vi/?q=iPhone">kaitoriprice.com/vi</a> · So bán người dùng hay kai: <a href="/guide/ban-nguoi-dung-hay-kai/">bảng so sánh</a></p>"""
    vi_page("/guide/tru-mau-iphone/", "Màu iPhone nào bị trừ tiền khi bán kai? Bảng trừ màu từng tiệm | Kaitori Price",
            "Bảng mức trừ tiền theo màu (ブラック, シルバー, グレイシャー, ホワイト…) của từng tiệm kaitori cho iPhone 18 / Duo, lấy từ ghi chú của tiệm, cập nhật mỗi giờ.",
            "Bảng trừ màu", "🎨 Màu iPhone nào bị trừ tiền? Bảng từng tiệm", body_c)

    # ---------------------------------------------------------------- 9. Trang giá hôm nay cho Google (VI) — 05/11/2026
    # Người Việt hay tìm "giá kai iPhone 18 Pro Max hôm nay", "giá kai Duo", "giá box Pokémon"; bảng tự cập nhật mỗi giờ.
    COL_VI = {"red": "Đỏ", "glacier": "Xanh băng", "black": "Đen", "silver": "Bạc", "nightsky": "Đen (ナイトスカイ)", "white": "Trắng",
              "blue": "Xanh", "orange": "Cam", "pink": "Hồng", "green": "Xanh lá", "purple": "Tím", "gold": "Vàng"}
    sname = lambda sid: shops.get(sid, {}).get("name", sid)
    FB = ('<p class="cta"><a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">'
          '👥 Nhận giá mỗi ngày trong nhóm Facebook "Săn Giá Kaitori Nhật Bản" →</a></p>')

    def color_rows(models):
        """1 dòng / dung lượng: giá cao nhất (mọi tiệm) + giá cao nhất từng màu ở các tiệm có bảng giá theo màu."""
        cols, rows = [], []
        for it in models:
            ps = [(sid, pr) for sid, pr in it["prices"].items() if pr and pr.get("price")]
            if not ps:
                continue
            best_sid, best = max(ps, key=lambda kv: kv[1]["price"])
            per = {}
            for sid, pr in ps:
                for ck, v in (pr.get("c") or {}).items():
                    if v and (ck not in per or v > per[ck][1]):
                        per[ck] = (sid, v)
            for ck in per:
                if ck not in cols:
                    cols.append(ck)
            rows.append((it, best_sid, best["price"], per))
        cols.sort(key=lambda k: list(COL_VI).index(k) if k in COL_VI else 99)
        return cols, rows

    def color_table(models, apple=True):
        cols, rows = color_rows(models)
        if not rows:
            return ""
        head = "".join(f"<th>{e(COL_VI.get(c, c))}</th>" for c in cols)
        trs = []
        # 01/12: trang gộp nhiều mẫu (đời 16) → ghi cả tên mẫu, không chỉ dung lượng
        mixed = len({re.sub(r"\s*\d+(GB|TB).*", "", it["name"]) for it, *_ in rows}) > 1
        for it, bsid, bp, per in rows:
            cap = (re.search(r"(\d+(GB|TB))", it["name"]) or [None, it["name"]])[1]
            if mixed:
                cap = it["name"].replace("iPhone ", "").strip()
            link = f'<a href="/p/{it["_slug"]}/">{e(cap)}</a>' if it.get("_slug") else e(cap)
            msrp = it.get("msrp")
            cells = "".join(f"<td>{_yen(per[c][1])}<br><small>{e(sname(per[c][0]))}</small></td>" if c in per else "<td>—</td>" for c in cols)
            trs.append(f"<tr><td>{link}</td><td><b>{_yen(bp)}</b><br><small>{e(sname(bsid))}</small></td>{cells}"
                       + (f"<td>{_yen(msrp) if msrp else '—'}</td>" if apple else "") + "</tr>")
        return ('<div class="tw"><table class="pt"><thead><tr><th>Dung lượng</th><th>Cao nhất (mọi tiệm)</th>'
                f"{head}{'<th>Giá Apple</th>' if apple else ''}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>")

    def vi_faq(faq):
        return "<section><h2>Câu hỏi thường gặp</h2>" + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq) + "</section>"

    for slug, label, rx, ask in [
        ("gia-kai-iphone-18-pro-max", "iPhone 18 Pro Max", r"iPhone 18 Pro Max \d", "18 Pro Max (hay gọi 18 PRM)"),
        ("gia-kai-iphone-duo", "iPhone Duo", r"iPhone Duo \d", "iPhone Duo"),
        ("gia-kai-iphone-18-pro", "iPhone 18 Pro", r"iPhone 18 Pro \d", "18 Pro (bản thường, không phải Pro Max)"),
        # 07/11: nhóm 85K/32K hỏi nhiều 17PM; giá Apple của đời 17 trong data có thể là giá cũ → ẩn cột Giá Apple
        ("gia-kai-iphone-17-pro-max", "iPhone 17 Pro Max", r"iPhone 17 Pro Max \d", "17 Pro Max (17 PRM)"),
        # 08/11: 17 Pro (bản thường) được hỏi/rao ở 109K, 85K
        ("gia-kai-iphone-17-pro", "iPhone 17 Pro", r"iPhone 17 Pro \d", "17 Pro (bản thường, không phải Pro Max)"),
        # 10/11: 17 bản thường (hàng 1円/MNP hay đem bán), 8 tiệm có giá
        ("gia-kai-iphone-17", "iPhone 17", r"iPhone 17 \d", "iPhone 17 (bản thường, không phải Pro / Air)"),
        # 14/11: 17e được tìm/bấm (search "17e", 17e 256 → tiệm), hay là máy MNP; 6 tiệm có giá
        ("gia-kai-iphone-17e", "iPhone 17e", r"iPhone 17e \d", "iPhone 17e (bản giá rẻ, ra 3/2026)"),
        # 01/12: 30/11 có 9 lượt vào từ link "iPhone16"; đời 16 (16/Plus/Pro/Pro Max/16e) 5–7 tiệm có giá, chưa có trang VI
        ("gia-kai-iphone-16", "iPhone 16", r"iPhone 16(e| Plus| Pro Max| Pro)? \d", "iPhone 16, 16 Plus, 16 Pro, 16 Pro Max, 16e"),
    ]:
        models = sorted([i for i in phones if re.match(rx, i["key"]) and i["n_shops"] >= 2], key=_iphone_order)
        if slug == "gia-kai-iphone-16":  # _iphone_order chỉ hiểu 18/Duo/Air → xếp theo mẫu rồi dung lượng
            _v = lambda n: 0 if "Pro Max" in n else 1 if " Pro " in n else 2 if "Plus" in n else 4 if "16e" in n else 3
            _c = lambda n: int((re.search(r"(\d+)(GB|TB)", n) or [0, 0, ""])[1]) * (1024 if "TB" in n else 1)
            models.sort(key=lambda i: (_v(i["name"]), _c(i["name"])))
        if not models:
            continue
        cols, rows = color_rows(models)
        top = rows[0] if rows else None
        top_cap = (re.search(r"(\d+(GB|TB))", top[0]["name"]) or [None, ""])[1] if top else ""
        if top and slug == "gia-kai-iphone-16":
            top_cap = top[0]["name"].replace("iPhone ", "").strip()
        top_txt = (f"Bản {e(top_cap)} đang được trả cao nhất "
                   f"<b>{_yen(top[2])}</b> ở {e(sname(top[1]))}.") if top else ""
        faq = [
            (f"Giá kai {label} hôm nay bao nhiêu?", f"Xem bảng trên: giá cao nhất từng dung lượng ở {n_shops} tiệm kaitori lớn ở Nhật, cập nhật mỗi giờ (lần cuối {updated} JST)."),
            ("Màu nào bị trừ tiền?", "Mỗi tiệm trừ khác nhau. Cột theo màu là giá đã trừ ở các tiệm có bảng giá riêng từng màu; tiệm khác ghi số trừ trong ghi chú. Xem thêm bài 'Màu iPhone nào bị trừ tiền?'."),
            ("Bán ở tiệm hay bán cho người dùng?", "Bán tiệm nhanh, an toàn, không lo lừa đảo; bán người dùng (thường giá Apple trừ vài nghìn) được hơn nhưng phải tự tìm người và cẩn thận khi giao dịch."),
            ("Cần mang gì khi bán?", "Máy mới chưa mở (còn màng co), giấy tờ tuỳ thân có địa chỉ (thẻ ngoại kiều 在留カード). Một số tiệm cần đặt trước hoặc giới hạn số máy mỗi người."),
        ]
        # 19/11: Duo 512/2TB vừa chuyển từ lời sang lỗ so với giá Apple → câu hỏi "mua Apple bán kai còn lời không" (số tự cập nhật)
        pl = [((re.search(r"(\d+(GB|TB))", m["name"]) or [None, m["name"]])[1], m["best"] - m["msrp"])
              for m in models if m.get("msrp") and m.get("best")]
        if pl and not slug.startswith(("gia-kai-iphone-17", "gia-kai-iphone-16")):
            faq.insert(1, (f"Mua {label} giá Apple rồi bán kai còn lời không?",
                           "Theo giá lúc " + updated + " JST (giá kai cao nhất trừ giá Apple, chưa tính điểm thẻ/phí gửi): "
                           + ", ".join(f"{c} {'lời' if d >= 0 else 'lỗ'} {abs(d):,}円".replace(",", ".") for c, d in pl)
                           + ". Giá kai đổi theo giờ; đây chỉ là số đã qua, không phải dự đoán."))
        body = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Bảng giá thu mua (kai, 買取) <b>{e(ask)}</b> máy mới chưa mở ở <b>{n_shops} tiệm kaitori</b> lớn ở Nhật. {top_txt}
Cùng một máy mà các tiệm trả lệch nhau vài nghìn tới hơn chục nghìn yên, nên so giá trước khi bán.</p>
<h2>Giá kai {e(label)} hôm nay theo dung lượng và màu</h2>
{color_table(models, apple=not slug.startswith(("gia-kai-iphone-17", "gia-kai-iphone-16")))}
<p class="small">Cột theo màu: giá cao nhất của màu đó ở các tiệm có bảng giá riêng từng màu (đã trừ màu). "—" là chưa có tiệm nào ghi giá riêng cho màu đó.
Bấm dung lượng để xem giá cả {n_shops} tiệm và biểu đồ giá.</p>
{'<p><a href="/guide/tiem-kaitori/#osaka-iphone-18-pro-max">Bán bản 256GB tại Osaka: so giá 3 tiệm ở Namba và Nipponbashi →</a></p>' if slug == 'gia-kai-iphone-18-pro-max' else ''}
<h2>Mẹo bán được giá cao</h2>
<ul class="tips">
<li><b>Chọn đúng màu:</b> màu bị trừ ít nhất thường có giá cao nhất; xem <a href="/guide/tru-mau-iphone/">bảng trừ màu từng tiệm</a>.</li>
<li><b>Giữ máy nguyên seal:</b> mở hộp hoặc kích hoạt là mất giá "mới chưa mở".</li>
<li><b>Bán xa tiệm:</b> nhiều tiệm nhận gửi bưu điện (郵送買取); để ý điều kiện giữ giá theo ngày hàng tới.</li>
<li><b>Giá kai đang giảm?</b> Xem <a href="/guide/gia-iphone-giam/">nên huỷ, bán ngay hay giữ</a> và <a href="/guide/huy-iphone/">cách huỷ đơn</a>.</li>
<li><b>Giao dịch trực tiếp trong nhóm:</b> đọc <a href="/guide/lua-dao-iphone/">các kiểu lừa hay gặp</a> trước khi gặp.</li>
</ul>
<p class="cta"><a href="/vi/?q={e(label)}">Xem giá {e(label)} ở {n_shops} tiệm, chọn màu để thấy giá đã trừ →</a></p>
{FB}
{vi_faq(faq)}
<p class="small">Giá là giá công khai trên web các tiệm, chưa tính điểm thưởng và phí gửi; giá thực tế khi bán có thể khác. Bài chỉ để tham khảo, không phải lời khuyên đầu tư.</p>"""
        vi_page(f"/guide/{slug}/", f"Giá kai {label} hôm nay ở {n_shops} tiệm (cập nhật mỗi giờ) | Kaitori Price",
                f"Giá thu mua {label} mới chưa mở hôm nay ở {n_shops} tiệm kaitori Nhật: từng dung lượng, từng màu{'' if slug.startswith('gia-kai-iphone-17') else ', so với giá Apple'}. Tự cập nhật mỗi giờ.",
                f"Giá kai {label}", f"📱 Giá kai {label} hôm nay", body)

    # hộp thẻ Pokémon: tên gọi trong nhóm FB → tên tiệm ghi
    NICK = [("Box 30th", "30th CELEBRATION", r"【M6a】"), ("Futuristic (30th)", "FUTURISTIC", None), ("set 9", "9種セット", None), ("dekki mèo", "エーフィ・ブラッキー", None),
            ("Dream", "メガドリームex", None), ("Inferno X", "インフェルノX", None), ("Ninja Spinner", "ニンジャスピナー", None),
            ("Mega Brave", "メガブレイブ", None), ("Mega Symphonia", "メガシンフォニア", None), ("Hadou Seeker (M7)", "ハドウシーカー", None)]
    cards = items.get("card", [])
    nick_rows = []
    for nick, frag, must in NICK:
        hit = [i for i in cards if frag in i["name"] and (not must or must in i["name"]) and not i["name"].startswith("PSA") and i["n_shops"] >= 2]
        if hit:
            it = max(hit, key=lambda i: (i["n_shops"], i["best"]))
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            nick_rows.append(f"<tr><td><b>{e(nick)}</b></td><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                             f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
    box_rows = []
    for it in boxes[:30]:
        ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
        link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
        box_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                        f"<td>{_yen(ps[0][1]['price'] - ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
    # 20/11: ハドウシーカー ra 27/11 — tự hiện giá khi tiệm bắt đầu thu
    hd = sorted([i for i in cards if "ハドウシーカー" in i["name"] and not i["name"].startswith("PSA")], key=lambda i: (-i["n_shops"], -i["best"]))
    HD_A = ((f"Lúc {upd} JST giá cao nhất {_yen(hd[0]['best'])} ({sname(hd[0]['best_shop'])}, {hd[0]['n_shops']} tiệm) cho {hd[0]['name'].strip()}. Giá hàng mới ra đổi theo giờ.")
            if hd else f"Lúc {upd} JST chưa tiệm nào trong danh sách công bố giá thu box ハドウシーカー; bảng trên tự hiện dòng 'Hadou Seeker (M7)' khi có từ 2 tiệm thu.") +            " Theo price-base, 4 đợt gần nhất giá ngày phát hành cao hơn giá niêm yết rồi phần lớn giảm sau khoảng 1 tháng — đó là chuyện đã qua, không phải dự đoán."
    if nick_rows or box_rows:
        th = "<thead><tr><th>Tên trong nhóm</th><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead>"
        th2 = "<thead><tr><th>Hộp</th><th>Cao nhất</th><th>Chênh cao–thấp</th><th>Số tiệm</th></tr></thead>"
        body_box = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>hộp thẻ Pokémon (ポケカ BOX)</b> mới, còn màng co, ở các tiệm kaitori lớn ở Nhật. Tên hộp trên web tiệm toàn tiếng Nhật,
nên bảng đầu ghép <b>tên anh em hay gọi trong nhóm</b> với tên tiệm ghi để dễ tìm.</p>
<h2>Hộp đang hot: tên gọi trong nhóm → giá</h2>
{'<div class="tw"><table class="pt">' + th + '<tbody>' + ''.join(nick_rows) + '</tbody></table></div>' if nick_rows else ''}
<h2>30 hộp được nhiều tiệm thu nhất</h2>
{'<div class="tw"><table class="pt">' + th2 + '<tbody>' + ''.join(box_rows) + '</tbody></table></div>' if box_rows else ''}
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Còn màng co (シュリンク付き):</b> đa số tiệm chỉ thu box chưa bóc, còn nguyên màng. Bóc màng hoặc màng rách là giá thấp hơn nhiều hoặc không thu.</li>
<li><b>Hộp móp, hư:</b> có tiệm trừ tiền tuỳ mức. Mua online thì chụp ảnh hộp lúc mở thùng; móp nặng thì hỏi tiệm trước.</li>
<li><b>Giá đổi rất nhanh</b> theo đợt phát hành và tin bán lại (再販), xem giá ngay trước khi mang đi.</li>
</ul>
<p class="cta"><a href="/vi/?c=card">Xem giá tất cả hộp thẻ ở các tiệm →</a></p>
<p><a href="/guide/tiem-kaitori/#osaka-card-boxes">So giá box Pokémon tại các tiệm ở Osaka →</a></p>
{FB}
{vi_faq([("Box ハドウシーカー (ra 27/11) bán kai được bao nhiêu?", HD_A),
         ("Box Pokémon nào đang được giá nhất?", "Xem bảng trên, sắp theo số tiệm thu và giá cao nhất, cập nhật mỗi giờ."),
         ("Box mất màng co có bán được không?", "Đa số tiệm chỉ thu box còn màng co; vài tiệm có bảng giá riêng cho box không màng co, thấp hơn hàng còn màng."),
         ("Bán thẻ lẻ PSA ở đâu?", "Một số tiệm thu thẻ đã chấm điểm PSA; tìm tên thẻ trên web để so giá các tiệm.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho box mới còn màng co; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-pokemon-box/", "Giá thu mua hộp thẻ Pokémon (box ポケカ) hôm nay | Kaitori Price",
                "Giá kai box Pokémon mới nhất ở các tiệm Nhật, ghép tên gọi trong nhóm (Box 30th, set 9, dekki mèo…) với tên tiệm ghi. Cập nhật mỗi giờ.",
                "Giá box Pokémon", "🃏 Giá thu mua hộp thẻ Pokémon hôm nay", body_box)

    # máy game (20/11: người dùng tìm "ps5", "ps"; Black Friday 27/11) — tên gọi → tên tiệm ghi → giá
    import re as _re
    GAME = [("Switch 2 bản Nhật + Mario Kart", r"Switch ?2.*マリオカート"), ("Switch 2 bản Nhật + Pokémon Z-A", r"Switch ?2.*LEGENDS Z-A"),
            ("Switch 2 bản đa ngôn ngữ", r"Switch ?2.*多言語"), ("Switch OLED (有機EL) trắng", r"有機EL.*ホワイト"),
            ("Switch Lite", r"Switch Lite"), ("PS5 Pro", r"CFI-7[01]00B01"), ("PS5 Slim có ổ đĩa", r"CFI-2000A01"),
            ("PS5 Slim Digital", r"CFI-2000B01"), ("PS5 bản tiếng Nhật", r"CFI-2200B01"), ("PlayStation Portal", r"Portal リモート"),
            ("Steam Machine 2TB", r"^Steam Machine 2TB$"), ("Xbox Series X", r"Series X")]
    games = items.get("game", [])
    g_rows = []
    for nick, pat in GAME:
        hit = [i for i in games if _re.search(pat, i["name"]) and i["n_shops"] >= 2 and "30周年" not in i["name"]]
        if not hit:
            continue
        it = max(hit, key=lambda i: (i["n_shops"], i["best"]))
        ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
        link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
        g_rows.append(f"<tr><td><b>{e(nick)}</b></td><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                      f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
    if len(g_rows) >= 4:
        th = "<thead><tr><th>Máy</th><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead>"
        body_game = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>máy game mới chưa mở</b> (Switch 2, PS5, PS5 Pro, Steam Machine…) ở các tiệm kaitori lớn ở Nhật.
Tên máy trên web tiệm ghi bằng tiếng Nhật và mã máy, nên bảng ghép tên thường gọi với tên tiệm ghi. Bấm tên để xem giá từng tiệm.</p>
<h2>Máy game: tên thường gọi → giá</h2>
<div class="tw"><table class="pt">{th}<tbody>{''.join(g_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Bản Nhật (日本語・国内専用) và bản đa ngôn ngữ (多言語)</b> là hai mã khác nhau, giá thu khác nhau. Xem đúng chữ trên hộp.</li>
<li><b>Mới chưa mở (未開封)</b>: bảng trên là giá hàng mới. Máy đã mở hộp, đã dùng thì giá thấp hơn, tuỳ tiệm.</li>
<li><b>Phiếu bảo hành / hoá đơn:</b> vài tiệm yêu cầu hộp có dấu cửa hàng hoặc hoá đơn; thiếu thì có thể bị trừ tiền.</li>
<li>Dịp giảm giá (Black Friday 27/11, cuối năm) giá thu có thể đổi nhanh, xem giá ngay trước khi mang đi.</li>
</ul>
<p class="cta"><a href="/vi/?c=game">Xem giá tất cả máy game ở các tiệm →</a></p>
{FB}
{vi_faq([("Switch 2 bản Nhật và bản đa ngôn ngữ bán kai khác gì?", "Hai bản có mã khác nhau và tiệm thu giá khác nhau; xem dòng tương ứng trong bảng (nếu tiệm đang thu)."),
         ("PS5 Pro bán kai được bao nhiêu?", "Xem dòng PS5 Pro trong bảng, cập nhật mỗi giờ từ giá công khai của các tiệm."),
         ("Máy đã mở hộp có bán được không?", "Được ở nhiều tiệm nhưng giá thấp hơn hàng mới; bảng trên chỉ là giá hàng mới chưa mở."),
         ("Black Friday (27/11) có giảm giá PS5, Switch 2 không?", "Amazon Black Friday 2026: sale trước 27–29/11, sale chính 30/11–7/12, PS5 có trong danh sách hàng giảm (PHILE WEB 19/11), mức giảm chưa công bố. PS5 tăng giá 4/2026, Switch 2 tăng 5/2026. Theo selectra.jp, đợt sale thường giảm phụ kiện, bộ combo và game, ít khi giảm thân máy. Ở Mỹ, Sony giảm phụ kiện/game nhưng không giảm PS5 (tomsguide). Bạn xem giá từng tiệm ở bảng trên, chúng tôi không đoán giá.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho máy mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-may-game/", "Giá thu mua Switch 2, PS5, PS5 Pro hôm nay | Kaitori Price",
                "Giá kai máy game mới ở các tiệm Nhật: Switch 2 bản Nhật / đa ngôn ngữ, PS5 Slim, PS5 Pro, Portal, Steam Machine. Cập nhật mỗi giờ.",
                "Giá máy game", "🎮 Giá thu mua máy game hôm nay",
                body_game + f'<p><a href="{ps5_stock.PAGE}">Xem chỗ mua và tồn kho PS5 Pro →</a></p>')

    # Galaxy A25 (23/11: món được tìm/vào nhiều nhất 22/11 — "galaxy a25", "galaxy a25 ymobile"; máy hay có giá rẻ khi chuyển mạng)
    a25 = sorted([i for i in phones if "Galaxy A25" in i["name"] and i["n_shops"] >= 1], key=lambda i: (-i["n_shops"], -i["best"]))
    if a25:
        a_rows = []
        for it in a25[:12]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            a_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = a25[0]
        body_a25 = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>Galaxy A25 5G</b> mới chưa dùng ở các tiệm kaitori Nhật. Mỗi nhà mạng bán một mã máy khác nhau, và tiệm ghi giá theo
<b>mã máy in trên hộp</b> (ví dụ SC-53F, SCG33, SM-A253…), nên hãy đối chiếu mã trên hộp với tên trong bảng.</p>
<h2>Giá Galaxy A25 từng mã máy</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(a_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Máy mới chưa kích hoạt</b> được giá nhất; đã dùng hoặc mất hộp/phụ kiện thì thấp hơn hoặc tiệm báo giá riêng.</li>
<li><b>利用制限 (hạn chế nhà mạng):</b> máy mua trả góp còn nợ thường bị ghi △ — nhiều tiệm thu thấp hơn hoặc không thu, xem ghi chú từng tiệm.</li>
<li><b>Khoá SIM:</b> máy nhà mạng bán từ 10/2021 đều không khoá SIM; máy cũ hơn nên mở khoá trước khi bán.</li>
</ul>
<p class="cta"><a href="/vi/?q=galaxy%20a25">Xem giá Galaxy A25 ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("Galaxy A25 bán kai được bao nhiêu?", f"Lúc {upd} JST giá cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}) cho {top['name'].strip()}, {top['n_shops']} tiệm có giá. Bảng trên có từng mã máy."),
         ("Máy Y!mobile / docomo / au / 楽天 có giá khác nhau không?", "Có thể khác vì tiệm ghi giá theo mã máy. Tìm đúng mã in trên hộp trong bảng trên, hoặc gõ 'galaxy a25' vào ô tìm trên web."),
         ("Máy còn trả góp (利用制限 △) có bán được không?", "Một số tiệm vẫn thu nhưng trừ tiền hoặc chỉ thu máy ○; xem ghi chú trên trang từng sản phẩm.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho máy mới; giá thực tế có thể khác theo tình trạng máy. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-galaxy-a25/", "Giá kai Galaxy A25 hôm nay ở các tiệm Nhật (cập nhật mỗi giờ) | Kaitori Price",
                "Giá thu mua Galaxy A25 5G mới ở các tiệm kaitori Nhật theo từng mã máy (SC-53F, SCG33, SM-A253…). Tự cập nhật mỗi giờ.",
                "Giá Galaxy A25", "📱 Giá thu mua Galaxy A25 hôm nay", body_a25)

    # instax / チェキ (24/11: 23/11 tối có tìm "instax mini" ×2, "ちぇき", quét mã vạch phim instax, bấm 1丁目/ルデヤ; ~80 món chưa có trang)
    chk = sorted([i for i in items.get("camera", []) if ("instax" in i["name"].lower() or "チェキ" in i["name"]) and i["n_shops"] >= 1],
                 key=lambda i: (-i["n_shops"], -i["best"]))
    if chk:
        c_rows = []
        for it in chk[:20]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            c_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = chk[0]
        body_chk = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>máy ảnh lấy liền チェキ (FUJIFILM instax)</b> và phim instax mới chưa mở ở các tiệm kaitori Nhật:
instax mini Evo, mini 12, mini 99, WIDE, SQUARE… Tiệm ghi tên tiếng Nhật kèm màu, mỗi màu có thể một giá. Bảng xếp theo số tiệm có giá.</p>
<h2>Giá チェキ / instax từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(c_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; hộp đã mở, đã dùng thì thấp hơn hoặc tiệm báo giá riêng.</li>
<li><b>Màu khác giá:</b> cùng một mẫu (vd mini Evo) màu hồng, nâu, đen có thể chênh nhau nhiều — xem đúng dòng màu của bạn.</li>
<li><b>Phim instax</b> (フィルム) cũng có tiệm thu; gõ "instax フィルム" vào ô tìm hoặc quét mã vạch trên hộp.</li>
</ul>
<p class="cta"><a href="/vi/?q=instax">Xem giá チェキ / instax ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("Máy チェキ / instax bán kai được bao nhiêu?", f"Lúc {upd} JST mẫu có nhiều tiệm giá nhất là {top['name'].strip()}: cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}), {top['n_shops']} tiệm có giá. Bảng trên có từng mẫu và màu."),
         ("Gõ tìm チェキ thế nào?", "Gõ 'instax', 'チェキ' hoặc 'ちぇき', kèm tên mẫu (mini evo, wide…) vào ô tìm trên web; hoặc bấm nút quét mã vạch trên hộp."),
         ("Máy đã dùng có bán được không?", "Nhiều tiệm vẫn thu nhưng giá thấp hơn hàng mới; bảng trên chỉ là giá hàng mới chưa mở.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-instax-cheki/", "Giá kai máy チェキ instax hôm nay ở các tiệm Nhật (cập nhật mỗi giờ) | Kaitori Price",
                "Giá thu mua máy ảnh チェキ FUJIFILM instax (mini Evo, mini 12, mini 99, WIDE…) và phim instax mới ở các tiệm kaitori Nhật. Tự cập nhật mỗi giờ.",
                "Giá チェキ instax", "📸 Giá thu mua チェキ (instax) hôm nay", body_chk)

    # Canon PowerShot (26/11: 25/11 có tìm "g7", "g7 mark3", "power sho", "poư", "psv1", vào từ link G7 mark3, /c/camera/ 3 lượt; chưa có trang VI)
    pws = sorted([i for i in items.get("camera", []) if "powershot" in i["name"].lower() and i["n_shops"] >= 1],
                 key=lambda i: (-i["n_shops"], -i["best"]))
    if pws:
        w_rows = []
        for it in pws[:20]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            w_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = pws[0]
        hi = max(pws, key=lambda i: i["best"])
        body_pws = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>máy ảnh Canon PowerShot</b> mới chưa mở ở các tiệm kaitori Nhật: G7 X Mark III (cả bản kỷ niệm 30th), V1, V10, SX740 HS, ZOOM…
Tiệm ghi tên tiếng Nhật/Anh kèm màu, mỗi màu hoặc bản kit có thể một giá. Bảng xếp theo số tiệm có giá.</p>
<h2>Giá PowerShot từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(w_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; đã mở hộp, đã dùng thì thấp hơn hoặc tiệm báo giá riêng.</li>
<li><b>Bản thường và bản 30th khác giá:</b> G7 X Mark III bản kỷ niệm 30 năm (30th Anniversary) giá khác bản thường — xem đúng dòng.</li>
<li><b>Màu / bộ kit:</b> bản đen, bạc, bộ kèm tay cầm (トライポッドグリップキット) có thể chênh nhau.</li>
</ul>
<p class="cta"><a href="/vi/?q=powershot">Xem giá PowerShot ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("Máy ảnh PowerShot bán kai được bao nhiêu?", f"Lúc {upd} JST mẫu có giá cao nhất là {hi['name'].strip()}: {_yen(hi['best'])} ({sname(hi['best_shop'])}). Mẫu nhiều tiệm báo giá nhất là {top['name'].strip()} ({top['n_shops']} tiệm). Bảng trên có từng mẫu."),
         ("Gõ tìm G7 X Mark III thế nào?", "Gõ 'g7x mark3', 'g7 mark iii' hoặc 'powershot g7' vào ô tìm trên web; PowerShot V1 gõ 'psv1' hoặc 'powershot v1' cũng ra."),
         ("Máy đã dùng có bán được không?", "Nhiều tiệm vẫn thu nhưng giá thấp hơn hàng mới; bảng trên chỉ là giá hàng mới chưa mở.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-may-anh-powershot/", "Giá kai máy ảnh Canon PowerShot (G7 X Mark III, V1) hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua máy ảnh Canon PowerShot mới (G7 X Mark III, bản 30th, V1, V10, SX740 HS…) ở các tiệm kaitori Nhật. Tự cập nhật mỗi giờ.",
                "Giá PowerShot", "📷 Giá thu mua máy ảnh Canon PowerShot hôm nay", body_pws)

    # AirPods (30/11: 29/11 AirPods Pro 3 được bấm sang tiệm 5 lần, 3 lượt xem trang; Black Friday có AirPods Pro 3; chưa có trang VI)
    aps = sorted([i for i in items.get("audio", []) if "airpods" in i["name"].lower() and i["n_shops"] >= 2],
                 key=lambda i: (-i["n_shops"], -i["best"]))
    if aps:
        p_rows = []
        for it in aps[:20]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            if not ps:
                continue
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            p_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = aps[0]
        pro3 = next((i for i in aps if "pro 3" in i["name"].lower()), None)
        pro3_txt = (f"Lúc {upd} JST AirPods Pro 3 cao nhất {_yen(pro3['best'])} ({sname(pro3['best_shop'])}), {pro3['n_shops']} tiệm có giá."
                    if pro3 else "Hiện chưa đủ tiệm báo giá AirPods Pro 3; gõ 'airpods pro 3' vào ô tìm để xem.")
        body_aps = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>AirPods mới chưa mở</b> ở các tiệm kaitori Nhật: AirPods Pro 3, Pro 2 (USB-C), AirPods 4 / 5, AirPods Max…
Tiệm ghi theo <b>mã máy</b> in trên hộp (vd MFHP4J/A = AirPods Pro 3); cùng tên nhưng khác mã có thể khác giá. Bảng xếp theo số tiệm có giá.</p>
<h2>Giá AirPods từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(p_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; đã mở hộp hoặc đã ghép nối thì thấp hơn hoặc tiệm báo giá riêng.</li>
<li><b>Xem mã trên hộp:</b> mã kết thúc J/A là hàng Nhật; ZA/A là hàng HK/quốc tế, có tiệm ghi giá riêng.</li>
<li><b>Mua sale rồi bán lại:</b> giá kai thường thấp hơn giá bán lẻ; xem giá ngay trước khi mua, chưa tính phí đi lại/gửi hàng.</li>
</ul>
<p class="cta"><a href="/vi/?q=airpods">Xem giá AirPods ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("AirPods Pro 3 bán kai được bao nhiêu?", pro3_txt),
         ("AirPods mẫu nào nhiều tiệm thu nhất?", f"{top['name'].strip()}: {top['n_shops']} tiệm có giá, cao nhất {_yen(top['best'])} ({sname(top['best_shop'])})."),
         ("Gõ tìm AirPods thế nào?", "Gõ 'airpods pro 3', 'airpods 4', 'airpods max' hoặc mã máy (MFHP4J/A…) vào ô tìm trên web; hoặc quét mã vạch trên hộp.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-airpods/", "Giá kai AirPods Pro 3, AirPods 4, Max hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua AirPods mới (AirPods Pro 3, Pro 2 USB-C, AirPods 4/5, AirPods Max) ở các tiệm kaitori Nhật theo từng mã máy. Tự cập nhật mỗi giờ.",
                "Giá AirPods", "🎧 Giá thu mua AirPods hôm nay", body_aps)

    # iPad (03/12: 02/12 trang iPad 256GB MD4G4J/A 10 lượt xem + 6 lượt bấm sang tiệm — nhiều nhất ngày; chưa có trang VI)
    ipads = sorted([i for i in items.get("tablet", []) if "ipad" in i["name"].lower() and i["n_shops"] >= 3],
                   key=lambda i: (-i["n_shops"], -i["best"]))
    if ipads:
        i_rows = []
        for it in ipads[:30]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            if not ps:
                continue
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            i_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = ipads[0]
        hi = max(ipads, key=lambda i: i["best"])
        body_ip = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>iPad mới chưa mở</b> ở các tiệm kaitori Nhật: iPad (A16), iPad Air M4, iPad Pro M5, iPad mini…
Chỉ gồm mẫu có <b>từ 3 tiệm</b> báo giá; xếp theo số tiệm có giá. Tiệm ghi theo <b>mã máy</b> trên hộp (vd MD4G4J/A); bản Wi-Fi và Cellular khác giá.</p>
<h2>Giá iPad từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(i_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; đã mở hộp/kích hoạt thì thấp hơn.</li>
<li><b>Xem mã trên hộp:</b> J/A là hàng Nhật; Wi-Fi và Cellular (SIM) là 2 mã khác nhau, giá khác nhau.</li>
<li><b>Màu:</b> đa số tiệm cùng giá mọi màu, vài tiệm trừ màu — xem trang từng mẫu.</li>
</ul>
<p class="cta"><a href="/vi/?q=ipad">Xem giá iPad ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("iPad nào nhiều tiệm thu nhất?", f"{top['name'].strip()}: {top['n_shops']} tiệm có giá, cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}), lúc {upd} JST."),
         ("iPad nào giá kai cao nhất?", f"{hi['name'].strip()}: cao nhất {_yen(hi['best'])} ({sname(hi['best_shop'])})."),
         ("Gõ tìm iPad thế nào?", "Gõ 'ipad', 'ipad air', 'ipad pro m5' hoặc mã máy (MD4G4J/A…) vào ô tìm trên web; hoặc quét mã vạch trên hộp.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-ipad/", "Giá kai iPad, iPad Air, iPad Pro hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua iPad mới (iPad, iPad Air M4, iPad Pro M5, iPad mini) ở các tiệm kaitori Nhật theo từng mã máy. Tự cập nhật mỗi giờ.",
                "Giá iPad", "📱 Giá thu mua iPad hôm nay", body_ip)

    # Android (04/12: 03/12 có tìm "oppo reno 13a"; 87 mẫu Pixel/Galaxy/OPPO/AQUOS/Xperia có ≥3 tiệm, chưa có trang VI)
    ands = sorted([i for i in items.get("phone", []) if "iphone" not in i["name"].lower() and i["n_shops"] >= 3
                   and re.search(r"pixel|galaxy|oppo|aquos|xperia|xiaomi|redmi|motorola|moto ", i["name"].lower())
                   and "fitbit" not in i["name"].lower()],
                  key=lambda i: (-i["n_shops"], -i["best"]))
    if ands:
        a_rows = []
        for it in ands[:40]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            if not ps:
                continue
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            a_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = ands[0]
        hi = max(ands, key=lambda i: i["best"])
        body_an = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>điện thoại Android mới chưa mở</b> ở các tiệm kaitori Nhật: Google Pixel, Galaxy, OPPO Reno A, AQUOS, Xperia…
Chỉ gồm mẫu có <b>từ 3 tiệm</b> báo giá; xếp theo số tiệm có giá. Máy nhà mạng (docomo/au/SoftBank/楽天) và bản SIM-free có thể khác giá.</p>
<h2>Giá Android từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(a_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; đã mở hộp/kích hoạt thì thấp hơn.</li>
<li><b>Máy nhà mạng:</b> cần 残債なし / 判定○ (không còn nợ trả góp); nhiều tiệm yêu cầu đã mở khoá SIM.</li>
<li><b>Mã máy:</b> cùng tên nhưng mã khác (vd OPG08, SHG15, SM-S942Q) theo nhà mạng — đối chiếu mã trên hộp.</li>
</ul>
<p class="cta"><a href="/vi/?q=pixel">Xem giá Pixel ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("Điện thoại Android nào nhiều tiệm thu nhất?", f"{top['name'].strip()}: {top['n_shops']} tiệm có giá, cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}), lúc {upd} JST."),
         ("Android nào giá kai cao nhất?", f"{hi['name'].strip()}: cao nhất {_yen(hi['best'])} ({sname(hi['best_shop'])})."),
         ("Gõ tìm Android thế nào?", "Gõ tên máy ('pixel 10a', 'reno 13a', 'galaxy s26') hoặc mã máy (OPG08, SHG15…) vào ô tìm trên web; hoặc quét mã vạch trên hộp.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-dien-thoai-android/", "Giá kai điện thoại Android (Pixel, Galaxy, OPPO) hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua điện thoại Android mới (Google Pixel, Galaxy, OPPO Reno A, AQUOS, Xperia) ở các tiệm kaitori Nhật. Tự cập nhật mỗi giờ.",
                "Giá Android", "🤖 Giá thu mua điện thoại Android hôm nay", body_an)

    # 30th CELEBRATION (05/12: 04/12 món được bấm sang tiệm nhiều nhất (5), vào từ link "30" ×4, nhiều đợt bốc thăm; chưa có trang VI)
    c30 = sorted([i for i in items.get("card", []) if re.search(r"30th", i["name"], re.I) and not i["name"].startswith("PSA")
                  and i["n_shops"] >= 2], key=lambda i: (-i["n_shops"], -i["best"]))
    if c30:
        c_rows = []
        for it in c30[:20]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            if not ps:
                continue
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            c_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = c30[0]
        hi = max(c30, key=lambda i: i["best"])
        body_c30 = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>Pokémon 30th CELEBRATION</b> (kỷ niệm 30 năm) mới chưa mở ở các tiệm kaitori Nhật: box 拡張パック 30th CELEBRATION (M6a),
FUTURISTIC BOX, プレミアムデッキセット, カードセット 9種… Chỉ gồm món có <b>từ 2 tiệm</b> báo giá; xếp theo số tiệm có giá.</p>
<h2>Giá 30th CELEBRATION từng món</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(c_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Box còn シュリンク</b> (màng co nguyên) mới được giá như bảng; mất màng / đã mở thì tiệm không thu hoặc giảm mạnh.</li>
<li><b>Mua nhiều box:</b> vài tiệm giá khác khi bán theo カートン (thùng) hoặc giới hạn số lượng — xem trang từng món.</li>
<li><b>Đang có nhiều đợt bốc thăm</b> (Pokémon Center, エディオン, GEO…): xem <a href="/guide/lich-san-hang/">lịch săn hàng</a> kèm giá kai từng đợt.</li>
</ul>
<p class="cta"><a href="/vi/?q=30th">Xem giá 30th ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("Box 30th CELEBRATION bán kai được bao nhiêu?", f"{top['name'].strip()}: cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}), {top['n_shops']} tiệm có giá, lúc {upd} JST."),
         ("Món 30th nào giá kai cao nhất?", f"{hi['name'].strip()}: cao nhất {_yen(hi['best'])} ({sname(hi['best_shop'])})."),
         ("Bốc thăm 30th ở đâu?", "Xem trang Lịch săn hàng (/guide/lich-san-hang/): các đợt đang mở, hạn và điều kiện, cập nhật mỗi sáng.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-30th-celebration/", "Giá kai Pokémon 30th CELEBRATION hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua box Pokémon 30th CELEBRATION (M6a), FUTURISTIC BOX, プレミアムデッキセット ở các tiệm kaitori Nhật. Tự cập nhật mỗi giờ.",
                "Giá 30th CELEBRATION", "🎂 Giá thu mua Pokémon 30th CELEBRATION hôm nay", body_c30)

    # tai nghe Sony (02/12: WF-1000XM6 3 lượt xem 30/11; deal_scan thấy WH-1000XM4 giá 価格.com < kai; 77 món audio Sony, chưa có trang VI)
    sns = sorted([i for i in items.get("audio", []) if re.match(r"model:(?:WH|WF)-", i.get("key", "")) and i["n_shops"] >= 3],
                 key=lambda i: (-i["best"]))
    if sns:
        s_rows = []
        for it in sns[:24]:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            if not ps:
                continue
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            s_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = sns[0]
        xm6 = next((i for i in sns if "WF-1000XM6" in i.get("key", "")), None)
        xm6_txt = (f"Lúc {upd} JST WF-1000XM6 cao nhất {_yen(xm6['best'])} ({sname(xm6['best_shop'])}), {xm6['n_shops']} tiệm có giá."
                   if xm6 else "Hiện chưa đủ tiệm báo giá WF-1000XM6; gõ 'wf-1000xm6' vào ô tìm để xem.")
        body_sn = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>tai nghe Sony mới chưa mở</b> ở các tiệm kaitori Nhật: WH-1000XM6 / XM5 / XM4 (chụp tai), WF-1000XM6 / XM5 / XM4 (không dây), LinkBuds, ULT…
Chỉ gồm mẫu có <b>từ 3 tiệm</b> báo giá; xếp theo giá cao nhất. Tiệm ghi theo mã máy in trên hộp (WH-… = chụp tai, WF-… = nhét tai).</p>
<h2>Giá tai nghe Sony từng mẫu</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(s_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Mới chưa mở (未開封)</b> mới được giá như bảng; đã mở hộp thì thấp hơn hoặc tiệm báo giá riêng.</li>
<li><b>Màu:</b> mã có đuôi màu (-B đen, -S/-PM bạc…); đa số tiệm cùng giá, vài tiệm trừ màu — xem trang từng mẫu.</li>
<li><b>Mua sale rồi bán lại:</b> giá kai thường thấp hơn giá bán lẻ; xem giá ngay trước khi mua, chưa tính phí đi lại/gửi hàng.</li>
</ul>
<p class="cta"><a href="/vi/?q=sony">Xem giá Sony ở tất cả tiệm →</a></p>
{FB}
{vi_faq([("WF-1000XM6 bán kai được bao nhiêu?", xm6_txt),
         ("Tai nghe Sony nào giá kai cao nhất?", f"{top['name'].strip()}: cao nhất {_yen(top['best'])} ({sname(top['best_shop'])}), {top['n_shops']} tiệm có giá."),
         ("Gõ tìm thế nào?", "Gõ mã máy (wh-1000xm6, wf-1000xm5, linkbuds…) vào ô tìm trên web; hoặc quét mã vạch trên hộp.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho hàng mới chưa mở; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-tai-nghe-sony/", "Giá kai tai nghe Sony WH-1000XM6, WF-1000XM6 hôm nay ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua tai nghe Sony mới (WH-1000XM6/XM5/XM4, WF-1000XM6/XM5, LinkBuds) ở các tiệm kaitori Nhật theo từng mã máy. Tự cập nhật mỗi giờ.",
                "Giá tai nghe Sony", "🎧 Giá thu mua tai nghe Sony hôm nay", body_sn)

    # box thẻ One Piece (25/11: người dùng tìm "op13", "op-13" ×3 ngày 24/11; chưa có trang VI). Chỉ món ≥3 tiệm để tránh số lạ (carton, 1 tiệm)
    import re as _re
    def _opcode(n):
        m = _re.match(r"\s*【(OP|EB|PRB)-(\d+)】", n)
        return (m.group(1), int(m.group(2))) if m else None
    opb = sorted([i for i in items.get("card", []) if _opcode(i["name"]) and i["n_shops"] >= 3],
                 key=lambda i: ({"OP": 0, "EB": 1, "PRB": 2}[_opcode(i["name"])[0]], -_opcode(i["name"])[1]))
    if opb:
        o_rows = []
        for it in opb:
            ps = sorted([kv for kv in it["prices"].items() if kv[1] and kv[1].get("price")], key=lambda kv: -kv[1]["price"])
            link = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
            o_rows.append(f"<tr><td>{link}</td><td><b>{_yen(ps[0][1]['price'])}</b><br><small>{e(sname(ps[0][0]))}</small></td>"
                          f"<td>{_yen(ps[-1][1]['price'])}</td><td>{it['n_shops']}</td></tr>")
        top = max(opb, key=lambda i: i["best"])
        new = opb[0]
        body_op = f"""
<p class="upd">Giá cập nhật: {upd} JST (tự động mỗi giờ)</p>
<p>Giá thu mua <b>box thẻ One Piece (ワンピースカード)</b> còn màng co ở các tiệm kaitori Nhật: bản thường OP-xx, bản đặc biệt EB-xx và PRB.
Tiệm ghi mã set trong ngoặc 【】, ví dụ 【OP-13】受け継がれる意志. Bảng xếp từ set mới nhất, chỉ gồm box có từ 3 tiệm báo giá.</p>
<h2>Giá box One Piece từng set</h2>
<div class="tw"><table class="pt"><thead><tr><th>Tên tiệm ghi</th><th>Cao nhất</th><th>Thấp nhất</th><th>Số tiệm</th></tr></thead><tbody>{''.join(o_rows)}</tbody></table></div>
<h2>Điều kiện thu mua cần biết</h2>
<ul class="tips">
<li><b>Còn màng co (シュリンク付き)</b> mới được giá như bảng; box đã bóc màng hoặc móp hộp thường bị trừ nhiều hoặc không thu.</li>
<li><b>Box lẻ khác carton:</b> giá trong bảng là 1 box; carton (カートン, 12 box) tiệm báo giá riêng.</li>
<li>Set mới ra giá hay đổi mạnh vài ngày đầu — xem giá ngay trước khi mang đi.</li>
</ul>
<p class="cta"><a href="/vi/?q=OP-">Xem giá box One Piece ở tất cả tiệm →</a></p>
<p><a href="/guide/tiem-kaitori/#osaka-card-boxes">So giá box One Piece tại các tiệm ở Osaka →</a></p>
{FB}
{vi_faq([("Box One Piece set mới nhất bán kai được bao nhiêu?", f"Lúc {upd} JST box {new['name'].strip()}: cao nhất {_yen(new['best'])} ({sname(new['best_shop'])}), {new['n_shops']} tiệm có giá."),
         ("Box nào đang được giá cao nhất?", f"Trong các box có từ 3 tiệm báo giá, cao nhất là {top['name'].strip()}: {_yen(top['best'])} ({sname(top['best_shop'])}) lúc {upd} JST."),
         ("Gõ tìm box One Piece thế nào?", "Gõ mã set như 'op13', 'op-13', 'eb04' hoặc tên tiếng Nhật vào ô tìm trên web.")])}
<p class="small">Giá là giá công khai trên web các tiệm cho box mới còn màng; giá thực tế có thể khác. Không phải lời khuyên mua bán hay đầu tư.</p>"""
        vi_page("/guide/gia-kai-box-one-piece/", "Giá kai box thẻ One Piece hôm nay (OP-xx, EB-xx) ở các tiệm Nhật | Kaitori Price",
                "Giá thu mua box thẻ One Piece ワンピースカード còn màng (OP-18, OP-17, OP-13, EB-04, PRB…) ở các tiệm kaitori Nhật. Tự cập nhật mỗi giờ.",
                "Giá box One Piece", "🏴‍☠️ Giá thu mua box thẻ One Piece hôm nay", body_op)

    # ---------------------------------------------------------------- 10. Lịch phát hành / bốc thăm (VI) — 05/11/2026, dữ liệu radar/events.json
    # 29/11: + radar/events_auto.json (radar/events_fetch.py đọc trang chính thức Pokémon Center / One Piece) + trang chung /guide/lich-san-hang/
    import json as _json
    from pathlib import Path as _Path
    today = (updated or "")[:10]
    evs = load_events(today)
    jp_events = []
    for event in evs:
        title = pokemon_event_ja(event)
        if (event.get("cat") or "pokemon") != "pokemon" or not title:
            continue
        starts = event["date"].replace("-", "/")
        ends = (event.get("end") or "").replace("-", "/")
        end_time = event.get("end_time") or ""
        period = " ".join(part for part in (starts, event.get("time")) if part)
        if ends or end_time:
            period += " ～ " + " ".join(part for part in (ends or starts, end_time) if part)
        source = ""
        if event.get("src"):
            label = "公式・応募ページ" if event.get("confirmed", True) else "情報元（公式未確認）"
            source = f'<p><a href="{e(event["src"])}" target="_blank" rel="noopener nofollow">{label} ↗</a></p>'
        jp_events.append(f'<li id="{ev_id(event)}" style="scroll-margin-top:70px"><b>{e(title)}</b><br>'
                         f'<small>{e(period)} JST</small>{source}</li>')
    jp_body = '<ul class="tips">' + ''.join(jp_events) + '</ul>' if jp_events else '<p>現在掲載中の抽選・販売予定はありません。</p>'
    if boxes:
        jp_body += '<p><a href="/guide/pokeca-box-kaitori/">ポケカBOXの買取価格とシュリンクの条件を比較する →</a></p>'
    write("/guide/pokemon-lottery/", "ポケカ抽選・販売カレンダー｜買取プライス",
          "ポケモンカードの抽選応募期限、発売予定、情報元を掲載。",
          "ポケカ抽選・販売カレンダー", jp_body)
    CATS = [("pokemon", "🃏 Pokémon"), ("onepiece", "🏴‍☠️ One Piece"), ("game", "🎮 Máy game"), ("iphone", "📱 iPhone"), ("other", "📦 Khác")]
    if evs:
        KIND = {"release": ("🆕", "Phát hành"), "lottery": ("🎟", "Bốc thăm"), "online": ("🛒", "Bán online")}
        WD = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        import datetime as _dt
        allit = [i for c in ("card", "phone", "game") for i in items.get(c, [])]
        def dshow(d):
            try:
                x = _dt.date.fromisoformat(d)
                return f"{x.day}/{x.month} ({WD[x.weekday()]})"
            except Exception:
                return d
        def ev_li(x):
            ic, kl = KIND.get(x.get("kind"), ("📌", ""))
            cat = x.get("cat") or "pokemon"
            when = dshow(x["date"]) + (f" {e(x['time'])}" if x.get("time") else "") + (f" → {dshow(x['end'])}" if x.get("end") else "")
            price = ""
            if x.get("match"):
                hit = sorted([i for i in allit if x["match"] in i["name"] and not i["name"].startswith("PSA")], key=lambda i: (-i["n_shops"], -i["best"]))
                if hit:
                    it = hit[0]
                    nm = f'<a href="/p/{it["_slug"]}/">{e(it["name"].strip())}</a>' if it.get("_slug") else e(it["name"].strip())
                    gap = ""
                    if x.get("retail"):  # giá bán lẻ (nhập tay) → chênh với giá kai cao nhất
                        d = it["best"] - int(x["retail"])
                        gap = f' · giá bán {_yen(int(x["retail"]))} → chênh <b>{"+" if d >= 0 else ""}{_yen(d)}</b>'
                    price = f'<p class="ev-p">💴 Giá kai hiện tại: <b>{_yen(it["best"])}</b> ({e(sname(it["best_shop"]))}, {it["n_shops"]} tiệm){gap} · {nm}</p>'
            src = f' · <a href="{e(x["src"])}" target="_blank" rel="noopener nofollow">nguồn{" chính thức" if x.get("auto") else ""}</a>' if x.get("src") else ""
            warn = "" if x.get("confirmed", True) else ' <span class="ev-w">chưa xác nhận</span>'
            return (f'<li class="ev" id="{ev_id(x)}" data-c="{e(cat)}" data-d="{e(x["date"])}" data-e="{e(x.get("end") or "")}" data-k="{e(x.get("kind") or "")}"><div class="ev-d">{ic} <b>{when}</b> · {e(kl)}{warn}<span class="ev-s" hidden></span></div><div class="ev-t">{e(x["title"])}</div>'
                    f'<p class="ev-n">{e(x.get("where", ""))}{" — " + e(x["note"]) if x.get("note") else ""}{src}</p>{price}</li>')
        EVCSS = ("<style>.evs{list-style:none;padding:0;margin:12px 0;display:grid;gap:10px}.ev{scroll-margin-top:70px;border:1px solid #e4e4e7;border-radius:12px;padding:10px 12px;background:#fff}"
                 ".ev-d{font-size:.85rem;color:#52525b}.ev-t{font-weight:800;margin:2px 0}.ev-n,.ev-p{margin:4px 0 0;font-size:.85rem}"
                 ".ev:target{outline:3px solid #f59e0b}.ev-w{background:#fef3c7;color:#92400e;border-radius:6px;padding:0 6px;font-size:.75rem;font-weight:700}.ev-s{background:#f4f4f5;color:#3f3f46;border-radius:6px;padding:0 6px;font-size:.75rem;font-weight:700;margin-left:4px}.ev-hot{background:#fee2e2;color:#991b1b}"
                 ".evf{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}.evf button{border:1px solid #d4d4d8;background:#fff;color:#18181b;border-radius:999px;padding:4px 12px;font-size:.85rem;cursor:pointer}"
                 ".evf button[aria-pressed=true]{background:#18181b;color:#fff;border-color:#18181b}</style>")
        TIPS = """
<h2>Mẹo khi đi bốc thăm / săn hàng</h2>
<ul class="tips">
<li>Pokémon Center Online thường cần tài khoản và xác minh danh tính; đăng ký sẵn trước ngày mở đơn.</li>
<li>Trúng rồi đừng bóc màng co nếu định bán: đa số tiệm chỉ thu box còn màng (xem <a href="/guide/gia-kai-pokemon-box/">giá box Pokémon</a>, <a href="/guide/gia-kai-box-one-piece/">box One Piece</a>).</li>
<li>Giá kai hàng mới thường biến động mạnh vài ngày đầu sau phát hành; xem giá ngay trước khi mang đi.</li>
</ul>"""
        FOOT = '<p class="small">Lịch tổng hợp từ thông báo chính thức, cửa hàng và trang tin; có thể thay đổi. Giá kai là giá web tiệm lúc cập nhật, không phải lời khuyên mua bán hay đầu tư.</p>'
        pk = [x for x in evs if (x.get("cat") or "pokemon") == "pokemon"]
        if pk:  # trang Pokémon (giữ link cũ)
            body_cal = f"""
<p class="upd">Cập nhật: {upd} JST</p>
<p>Lịch các đợt <b>phát hành, bốc thăm (抽選) và bán online</b> thẻ Pokémon sắp tới ở Nhật, kèm <b>giá kai hiện tại</b> nếu tiệm đã thu.
Mỗi mục có nguồn; lịch bốc thăm của từng cửa hàng hay đổi, nhớ xem lại thông báo chính thức trước khi đăng ký.
One Piece, máy game: xem <a href="/guide/lich-san-hang/">lịch săn hàng chung</a>.</p>
{EVCSS}<ul class="evs">{''.join(ev_li(x) for x in pk)}</ul>{TIPS}
{FB}
{FOOT}"""
            vi_page("/guide/lich-pokemon/", "Lịch phát hành & bốc thăm thẻ Pokémon ở Nhật (cập nhật mỗi ngày) | Kaitori Price",
                    "Lịch phát hành box Pokémon, bốc thăm (抽選) Pokémon Center và cửa hàng, bán online sắp tới ở Nhật, kèm giá kai hiện tại.",
                    "Lịch Pokémon", "📅 Lịch phát hành & bốc thăm thẻ Pokémon", body_cal)
        # 29/11: bảng "món có giá bán chính thức" → chênh với giá kai cao nhất (events.json "watch")
        try:
            watch = _json.loads((_Path(__file__).parent / "events.json").read_text(encoding="utf-8")).get("watch", [])
        except Exception:
            watch = []
        wrows = []
        for w in watch:
            hit = sorted([i for i in allit if w["match"] in i["name"]], key=lambda i: (-i["n_shops"], -i["best"]))
            if not hit or not w.get("retail"):
                continue
            it = hit[0]
            d = it["best"] - int(w["retail"])
            nm = f'<a href="/p/{it["_slug"]}/">{e(w["name"])}</a>' if it.get("_slug") else e(w["name"])
            col = "#15803d" if d > 0 else "#b91c1c"
            wrows.append((d, f'<tr><td>{nm}<br><small>{e(w.get("how", ""))}</small></td>'
                             f'<td><a href="{e(w["src"])}" target="_blank" rel="noopener nofollow">{_yen(int(w["retail"]))}</a></td>'
                             f'<td><b>{_yen(it["best"])}</b><br><small>{e(sname(it["best_shop"]))} · {it["n_shops"]} tiệm</small></td>'
                             f'<td style="color:{col};font-weight:800">{"+" if d > 0 else ""}{_yen(d)}</td></tr>'))
        watch_html = ""
        if wrows:
            watch_html = ('<h2>Giá bán chính thức so với giá kai</h2><p class="small">Giá bán = giá niêm yết của hãng (bấm để xem nguồn). '
                          'Giá kai = giá web tiệm cao nhất lúc cập nhật, máy mới chưa mở. Chưa trừ phí đi lại / gửi hàng.</p>'
                          '<div style="overflow-x:auto"><table class="pt"><thead><tr><th>Món</th><th>Giá bán</th><th>Kai cao nhất</th><th>Chênh</th></tr></thead><tbody>'
                          + "".join(r for _, r in sorted(wrows, key=lambda t: -t[0])) + '</tbody></table></div>')
        have_c = [c for c, _ in CATS if any((x.get("cat") or "pokemon") == c for x in evs)]
        btns = '<button type="button" data-f="" aria-pressed="true">Tất cả</button>' + "".join(
            f'<button type="button" data-f="{c}" aria-pressed="false">{l}</button>' for c, l in CATS if c in have_c)
        body_all = f"""
<p class="upd">Cập nhật: {upd} JST</p>
<p>Tổng hợp <b>bốc thăm (抽選), phát hành, bán online</b> các món hay được tiệm thu giá cao ở Nhật: thẻ Pokémon, One Piece, máy game…
Mục nào tiệm đã thu thì ghi luôn <b>giá kai hiện tại</b>. Mục ghi “nguồn chính thức” được đọc tự động từ trang của hãng mỗi ngày.</p>
{EVCSS}<div class="evf" role="group" aria-label="Lọc theo nhóm hàng">{btns}</div>
<ul class="evs" id="evs">{''.join(ev_li(x) for x in evs)}</ul>
{watch_html}
<script>document.querySelectorAll('.evf button').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.evf button').forEach(x=>x.setAttribute('aria-pressed',x===b));const f=b.dataset.f;document.querySelectorAll('#evs .ev').forEach(li=>li.hidden=!!f&&li.dataset.c!==f)}})</script>
<script>(()=>{{const t=new Date(Date.now()+9*36e5).toISOString().slice(0,10),D=s=>Date.parse(s+"T00:00:00Z");document.querySelectorAll('#evs .ev').forEach(li=>{{const s=li.querySelector('.ev-s'),d=li.dataset.d,en=li.dataset.e;if(!s||!d)return;let x="",h=0;if(d>t)x=li.dataset.k==="release"?"🔜 sắp bán":"🔜 chưa mở";else if(en&&li.dataset.k!=="release"){{const n=Math.round((D(en)-D(t))/864e5);if(n===0){{x="⏰ hết hạn hôm nay";h=1}}else if(n>0&&n<=3){{x="⏳ còn "+n+" ngày";h=1}}else if(n<0)x="đã hết hạn"}}if(x){{s.textContent=x;s.hidden=false;if(h)s.classList.add("ev-hot")}}}})}})()</script>
{TIPS}
{FB}
{FOOT}"""
        vi_page("/guide/lich-san-hang/", "Lịch bốc thăm & phát hành: Pokémon, One Piece, máy game ở Nhật | Kaitori Price",
                "Lịch bốc thăm (抽選), phát hành, bán online thẻ Pokémon, One Piece, máy game sắp tới ở Nhật, kèm giá kai tiệm đang thu. Cập nhật mỗi ngày từ trang chính thức.",
                "Lịch săn hàng", "📅 Lịch bốc thăm & phát hành (Pokémon, One Piece, máy game)", body_all)

    # ---------------------------------------------------------------- giày bán lại có lời (06/12, radar/sneakers.py đọc スニダン)
    try:
        import json as _json
        from pathlib import Path as _P
        snk = _json.loads((_P(__file__).parent / "sneakers.json").read_text(encoding="utf-8"))
    except Exception:
        snk = None
    if snk and snk.get("items"):
        today = (updated or "")[:10]
        KIND = {"抽選": "🎟 Bốc thăm", "先着": "⚡ Bán ai nhanh được", "オンライン販売": "🛒 Bán online (ai nhanh được)",
                "店頭販売": "🏬 Bán tại tiệm", "販売": "🛒 Bán"}
        rows = []
        for it in snk["items"]:
            for m in it["models"]:
                if it.get("msrp") and m.get("low"):
                    net = int(m["low"] * 0.9) - it["msrp"]
                    rows.append({**m, "msrp": it["msrp"], "net": net, "pct": round(100 * (m["low"] - it["msrp"]) / it["msrp"]),
                                 "release": it.get("release") or "", "url": it["url"], "shops": it["shops"]})
        def how(shops):
            if not shops:
                return '<span class="small">chưa có thông tin bán</span>'
            return "".join(f'<li><b>{KIND.get(s["kind"], e(s["kind"]))}</b>: {e(s["text"])}</li>' for s in shops[:6])
        def d(s):
            return f"{int(s[8:10])}/{int(s[5:7])}" if len(s) == 10 else "?"
        up = [it for it in snk["items"] if (it.get("release") or "9") >= today]
        up.sort(key=lambda it: it.get("release") or "9")
        def best_of(it):
            ms = [r for r in rows if r["url"] == it["url"]]
            return max(ms, key=lambda r: r["pct"]) if ms else None
        up_html = []
        for it in up[:40]:
            b = best_of(it)
            prem = (f'<span class="{"up" if b["pct"] > 0 else "dn"}">{b["pct"]:+d}%</span> (rao {_yen(b["low"])})' if b else "chưa có giá rao")
            name = b["name"] if b else re.sub(r"^[\d/・]+発売｜|｜抽選/販売/定価情報$", "", it["title"])
            up_html.append(f'<li class="snk"><div class="sh"><b>{e(d(it.get("release") or ""))}</b> · {e(name)}</div>'
                           f'<div class="small">Giá gốc {_yen(it["msrp"])} · bán lại hiện {prem}</div>'
                           f'<ul class="how">{how(it["shops"])}</ul>'
                           f'<a class="small" href="https://snkrdunk.com{e(it["url"])}" target="_blank" rel="noopener nofollow">Chi tiết & cập nhật (スニダン) →</a></li>')
        past = [r for r in rows if r["release"] and r["release"] < today]
        win = sorted([r for r in past if r["net"] > 0], key=lambda r: -r["pct"])[:20]
        lose = sorted([r for r in past if r["pct"] < 0], key=lambda r: r["pct"])[:8]
        def tr(r):
            return (f'<tr><td>{e(r["name"])}<br><span class="small">ra {e(d(r["release"]))}</span></td><td>{_yen(r["msrp"])}</td>'
                    f'<td>{_yen(r["low"])}</td><td class="{"up" if r["pct"] > 0 else "dn"}">{r["pct"]:+d}%</td>'
                    f'<td class="{"up" if r["net"] > 0 else "dn"}">{r["net"]:+,}円</td></tr>')
        TH = "<tr><th>Mẫu</th><th>Giá gốc</th><th>Rao bán rẻ nhất</th><th>Chênh</th><th>Còn lại sau phí ~10%</th></tr>"
        n_win = sum(1 for r in past if r["net"] > 0)
        body = f"""
<style>.snks{{list-style:none;padding:0;display:grid;gap:10px}}.snk{{border:1px solid #e4e4e7;border-radius:12px;padding:10px 12px;background:#fff}}
.snk .how{{margin:6px 0;padding-left:18px;font-size:14px}}.up{{color:#15803d;font-weight:700}}.dn{{color:#b91c1c}}
.gtbl{{width:100%;border-collapse:collapse;font-size:14px}}.gtbl td,.gtbl th{{border-bottom:1px solid #eee;padding:6px 4px;text-align:left}}
@media(prefers-color-scheme:dark){{.snk{{background:#18181b;border-color:#3f3f46}}}}</style>
<p>Giày <b>mới</b> mua đúng giá gốc (定価) rồi bán lại có lời không? Bảng dưới so <b>giá gốc</b> với <b>giá đang rao bán rẻ nhất</b>
trên スニダン (sàn giày lớn nhất Nhật), kèm <b>cách mua / bốc thăm (抽選)</b> từng đôi. Cập nhật {e(snk["updated"][8:10] + "/" + snk["updated"][5:7])} lúc {e(snk["updated"][11:])}.</p>
<p class="pt-note">Trong {len(past)} mẫu ra mắt gần đây chỉ <b>{n_win}</b> mẫu còn lời sau phí. Lời gần như chỉ ở <b>collab bốc thăm</b>
(hãng giày × thương hiệu thời trang) và phải <b>đúng màu</b>. Giày bán đại trà mua giá gốc thường <b>lỗ</b>.</p>
<nav class="toc"><b>Mục lục</b><ol><li><a href="#sap">Sắp bán / đang bốc thăm</a></li><li><a href="#loi">Đã ra – lời nhiều nhất</a></li>
<li><a href="#lo">Đã ra – bị lỗ</a></li><li><a href="#cach">Cách bốc thăm & mua</a></li><li><a href="#ban">Bán ở đâu</a></li></ol></nav>
<h2 id="sap">🎯 Sắp bán / đang bốc thăm</h2>
<ul class="snks">{"".join(up_html) or "<li>Chưa có lịch mới.</li>"}</ul>
<h2 id="loi">📈 Đã ra gần đây – lời nhiều nhất</h2>
<div style="overflow-x:auto"><table class="gtbl">{TH}{"".join(tr(r) for r in win)}</table></div>
<h2 id="lo">📉 Đã ra gần đây – mua giá gốc bị lỗ</h2>
<div style="overflow-x:auto"><table class="gtbl">{TH}{"".join(tr(r) for r in lose)}</table></div>
<p class="small">“Rao bán rẻ nhất” = giá thấp nhất đang đăng trên スニダン cho mọi size, <b>chưa phải giá đã bán</b>; size phổ biến (26–27.5cm) có thể khác.
“Còn lại sau phí” = giá rao × 0,9 − giá gốc (ước tính phí sàn + ship ~10%). Không phải lời khuyên đầu tư.</p>
<h2 id="cach">🎟 Cách bốc thăm (抽選) & mua giá gốc</h2>
<ol class="tips">
<li><b>Nike SNKRS</b> (app): đôi hot bán theo kiểu bốc thăm (Exclusive Access / 抽選) mở khoảng 9:00–9:30 ngày bán, đăng ký sẵn thẻ & địa chỉ.</li>
<li><b>adidas CONFIRMED</b> (app): đăng ký bốc thăm trước ngày bán, cần tài khoản adiClub.</li>
<li><b>Tiệm giày</b>: atmos (app), ABC-MART / GRAND STAGE, BILLY'S, mita sneakers, UNDEFEATED, KICKS LAB, BEAMS, Styles… thường bốc thăm qua app, LINE hoặc Instagram vài ngày trước. Thời gian từng tiệm ghi trong mỗi thẻ ở trên.</li>
<li><b>Bán ai nhanh được (先着)</b>: vào app / trang đúng giờ mở bán, đã đăng nhập & lưu thẻ trước.</li>
<li>Mỗi người <b>1 tài khoản</b>: dùng nhiều tài khoản vi phạm quy định, bị huỷ trúng thưởng.</li>
</ol>
<h2 id="ban">💴 Bán lại ở đâu</h2>
<ul><li><b>スニダン</b>: kiểm định hàng thật, người mua tin tưởng, phí khoảng 8–10% + ship.</li>
<li><b>メルカリ</b>: phí 10%, tự chụp ảnh, dễ gặp người mua trả giá.</li>
<li><b>Tiệm thu giày</b> (atmos, 2nd STREET, kindal…): nhận tiền ngay nhưng thường thấp hơn giá rao.</li>
<li>Giữ <b>nguyên hộp, tem, giấy</b>, chưa đi thử: mất hộp hoặc đã đi là giá giảm mạnh.</li></ul>
<p class="small">Nguồn: lịch phát hành & thông tin bốc thăm từ <a href="https://snkrdunk.com/calendars" target="_blank" rel="noopener nofollow">スニダン</a>,
đọc tự động mỗi ngày; thời gian có thể thay đổi — xem trang tiệm trước khi đăng ký.</p>
<p class="cta"><a href="/guide/lich-san-hang/">📅 Lịch bốc thăm thẻ Pokémon, máy game →</a></p>"""
        vi_page("/guide/giay-san-loi/", "Giày bán lại có lời: lịch bốc thăm 抽選 & giá rao bán | Kaitori Price",
                "Đôi giày nào mua giá gốc bán lại có lời? So giá gốc với giá rao bán trên スニダン + lịch bốc thăm (抽選) Nike SNKRS, adidas, atmos, ABC-MART. Cập nhật mỗi ngày.",
                "Giày bán lại có lời", "👟 Giày bán lại có lời: lịch bốc thăm & giá rao bán", body)

    # ---------------------------------------------------------------- trang tổng hợp (JA /guide/, VI /guide/vi/)
    # (path, icon, tiêu đề VI, mô tả VI, có bản tiếng Việt?) — nhóm theo mục để dễ tìm
    SECTIONS = [
        ("sell", "💴 売る前に読む", "💴 Trước khi bán"),
        ("buy", "🛒 お得に買う・仕入れる", "🛒 Mua rẻ để bán lại"),
    ]
    META = {
        "/guide/iphone-18-kaitori/": ("sell", "📱", "Bán iPhone 18 ở đâu được giá nhất", "Bảng giá 12 mẫu iPhone 18 / Duo ở 8 tiệm, mẹo màu bị trừ tiền, giấy tờ cần mang", False),
        "/guide/pokeca-box-kaitori/": ("sell", "🃏", "Giá thu mua hộp thẻ Pokémon", "Bảng 30 hộp thẻ so giá nhiều tiệm, mẹo màng co (シュリンク), giá thùng", False),
        "/guide/yoyaku-kaitori/": ("sell", "⏰", "Đặt trước khi bán (予約買取) là gì", "Cách giữ giá, hạn giữ giá, quy định huỷ cần chú ý", False),
        "/guide/sony-headphone-kaitori/": ("sell", "🎧", "Giá thu mua tai nghe Sony (bản tiếng Nhật)", "WH-1000XM6/XM5, WF-1000XM6/XM5 so giá nhiều tiệm", "/guide/gia-kai-tai-nghe-sony/"),
        "/guide/airpods-kaitori/": ("sell", "🎧", "Giá thu mua AirPods (bản tiếng Nhật)", "AirPods Pro 3, AirPods 4, Max so giá nhiều tiệm", "/guide/gia-kai-airpods/"),
        "/guide/galaxy-a25-kaitori/": ("sell", "📱", "Giá thu mua Galaxy A25 (bản tiếng Nhật)", "Theo mã máy từng nhà mạng", "/guide/gia-kai-galaxy-a25/"),
        "/guide/switch2-kaitori/": ("sell", "🎮", "Giá thu mua Nintendo Switch 2 (bản tiếng Nhật)", "Bản nội địa, đa ngôn ngữ, bộ kèm game", False),
        "/guide/iphone-17-kaitori/": ("sell", "📱", "Giá thu mua iPhone 17 / Air / 16 (bản tiếng Nhật)", "Theo dung lượng, nhiều tiệm", False),
        "/guide/ipad-kaitori/": ("sell", "📲", "Giá thu mua iPad (bản tiếng Nhật)", "iPad Pro, Air, mini theo mã máy", False),
        "/guide/ps5-kaitori/": ("sell", "🎮", "Giá thu mua PS5 / PS5 Pro (bản tiếng Nhật)", "Pro, Slim, bản nội địa theo mã máy", False),
        "/guide/fujifilm-x-kaitori/": ("sell", "📷", "Giá thu mua máy ảnh FUJIFILM X / GFX (bản tiếng Nhật)", "X-T5, X-T30 II, X100V, X-E5 so giá nhiều tiệm", False),
        "/guide/instax-film-kaitori/": ("sell", "📸","Giá thu mua phim instax (bản tiếng Nhật)", "mini, SQUARE, WIDE", False),
        "/guide/kabunushi-yutai/": ("buy", "🎟", "Mua rẻ 20–30% bằng phiếu cổ đông", "ビックカメラ, エディオン, ヤマダ, ASICS / Onitsuka Tiger và 3 điều cần biết", "/guide/phieu-co-dong/"),
    }
    def card(href, icon, title, desc, tag=""):
        return (f'<a class="gcard" href="{href}"><span class="gi">{icon}</span><span class="gt"><b>{e(title)}</b>'
                f'<small>{e(desc)}</small></span>{tag}<span class="ga">→</span></a>')
    ja_html = []
    for sid, ja_t, _ in SECTIONS:
        ja_cards = [card(p, META[p][1], h, d) for p, h, d in guides if META.get(p, ("",))[0] == sid]
        if ja_cards:
            ja_html.append(f'<section class="gsec"><h2>{ja_t}</h2><div class="ggrid">{"".join(ja_cards)}</div></section>')
    # VI: chia theo chủ đề + nút lọc + ô tìm (bài nhiều lên vẫn dễ tìm)
    have = {p for p, _, _ in guides}
    def vcard(p):
        m = META[p]
        return card(m[4], m[1], m[2], m[3]) if m[4] else card(p, m[1], m[2], m[3], '<span class="gl">日本語</span>')
    VI_TOPICS = [
        ("iphone", "📱 iPhone", [card("/guide/gia-kai-iphone-18-pro-max/", "💴", "Giá kai iPhone 18 Pro Max hôm nay", "Từng dung lượng, từng màu, so giá Apple — cập nhật mỗi giờ"),
                               card("/guide/gia-kai-iphone-18-pro/", "💴", "Giá kai iPhone 18 Pro hôm nay", "Từng dung lượng, từng màu, so giá Apple — cập nhật mỗi giờ"),
                               card("/guide/gia-kai-iphone-17-pro-max/", "💴", "Giá kai iPhone 17 Pro Max hôm nay", "Máy mới chưa mở, từng dung lượng, từng màu"),
                               card("/guide/gia-kai-iphone-17-pro/", "💴", "Giá kai iPhone 17 Pro hôm nay", "Máy mới chưa mở, từng dung lượng, từng màu"),
                               card("/guide/gia-kai-iphone-17/", "💴", "Giá kai iPhone 17 hôm nay", "Bản thường, máy mới chưa mở, từng dung lượng, từng màu"),
                               card("/guide/gia-kai-iphone-17e/", "💴", "Giá kai iPhone 17e hôm nay", "Máy mới chưa mở, 256GB / 512GB, từng màu"),
                               card("/guide/gia-kai-iphone-16/", "💴", "Giá kai iPhone 16 / 16 Pro / Pro Max hôm nay", "Đời 16 + 16e, máy mới chưa mở, từng dung lượng, từng màu"),
                               card("/guide/gia-kai-iphone-duo/", "💴", "Giá kai iPhone Duo hôm nay", "Từng dung lượng, đen / trắng, so giá Apple"),
                               card("/guide/gia-iphone-giam/", "📉", "Giá kai iPhone giảm: huỷ, bán hay giữ?", "Bảng giá mới nhất 9 tiệm + cách tính lời lỗ"),
                               card("/guide/huy-iphone/", "❌", "Cách huỷ đơn iPhone không mất phí", "Apple Store, docomo, au, SoftBank, Rakuten: huỷ trước khi gửi hàng"),
                               card("/guide/tra-iphone-apple/", "↩️", "Trả iPhone cho Apple trong 14 ngày", "Điều kiện, tắt Tìm iPhone, khi nào bị phí 15%"),
                               card("/guide/ban-nguoi-dung-hay-kai/", "⚖️", "Bán cho người dùng (app −5s) hay bán kai?", "Bảng so giá Apple −5.000 với giá kai cao nhất từng mẫu"),
                               card("/guide/tru-mau-iphone/", "🎨", "Màu iPhone nào bị trừ tiền?", "Bảng trừ màu từng tiệm, đúng như tiệm ghi"),
                               card("/guide/lua-dao-iphone/", "⚠️", "Cảnh giác lừa đảo khi mua bán trực tiếp", "Hộp seal có vật lạ, chuyển khoản giả, máy khoá iCloud / 利用制限")]
                              + [vcard(p) for p in ["/guide/iphone-18-kaitori/"] if p in have]),
        ("shop", "🏪 Bán cho tiệm", [card("/guide/lich-san-hang/", "📅", "Lịch bốc thăm & phát hành: Pokémon, One Piece, máy game", "抽選 / ngày bán sắp tới + giá kai tiệm đang thu, đọc từ trang chính thức mỗi ngày"),
                                   card("/guide/lich-pokemon/", "📅", "Lịch phát hành & bốc thăm thẻ Pokémon", "Ngày bán, bốc thăm sắp tới + giá kai hiện tại"),
                                   card("/guide/gia-kai-pokemon-box/", "🃏", "Giá thu mua hộp thẻ Pokémon hôm nay", "Tên gọi trong nhóm (Box 30th, set 9…) → giá từng tiệm"),
                                   card("/guide/gia-kai-30th-celebration/", "🎂", "Giá thu mua Pokémon 30th CELEBRATION", "Box M6a, FUTURISTIC BOX, デッキセット → giá từng tiệm + lịch bốc thăm"),
                                   card("/guide/gia-kai-may-game/", "🎮", "Giá thu mua máy game hôm nay", "Switch 2, PS5, PS5 Pro, Portal… → giá từng tiệm"),
                                   card(ps5_stock.PAGE, "🎮", "Tồn kho PS5 Pro", "Giá và link bán tại Nhật cho CFI-7100B01 và CFI-7000B01"),
                                   card("/guide/gia-kai-galaxy-a25/", "📱", "Giá thu mua Galaxy A25 hôm nay", "Từng mã máy (SC-53F, SCG33, SM-A253…) → giá từng tiệm"),
                                   card("/guide/gia-kai-instax-cheki/", "📸", "Giá thu mua チェキ (instax) hôm nay", "mini Evo, mini 99, WIDE… từng màu → giá từng tiệm"),
                                   card("/guide/gia-kai-may-anh-powershot/", "📷", "Giá thu mua máy ảnh Canon PowerShot hôm nay", "G7 X Mark III, bản 30th, V1 → giá từng tiệm"),
                                   card("/guide/gia-kai-airpods/", "🎧", "Giá thu mua AirPods hôm nay", "AirPods Pro 3, AirPods 4/5, Max → giá từng tiệm theo mã máy"),
                                   card("/guide/gia-kai-ipad/", "📱", "Giá thu mua iPad hôm nay", "iPad, iPad Air M4, iPad Pro M5 → giá từng tiệm theo mã máy"),
                                   card("/guide/gia-kai-dien-thoai-android/", "🤖", "Giá thu mua điện thoại Android hôm nay", "Pixel, Galaxy, OPPO Reno A, AQUOS, Xperia → giá từng tiệm"),
                                   card("/guide/gia-kai-tai-nghe-sony/", "🎧", "Giá thu mua tai nghe Sony hôm nay", "WH-1000XM6/XM5, WF-1000XM6/XM5, LinkBuds → giá từng tiệm"),
                                   card("/guide/gia-kai-box-one-piece/", "🏴‍☠️", "Giá thu mua box thẻ One Piece hôm nay", "OP-xx, EB-xx, PRB từng set → giá từng tiệm"),
                                   card("/guide/tiem-kaitori/", "📍", "Danh sách tiệm kaitori (Tokyo, Osaka, Nagoya)",
                                         "Địa chỉ, giờ mở cửa, ga gần nhất, link bản đồ của các tiệm web đang so giá")]
                                   + [vcard(p) for p in ["/guide/yoyaku-kaitori/", "/guide/pokeca-box-kaitori/"] if p in have]),
        ("buy", "🛒 Mua rẻ để bán lại", [card("/guide/giay-san-loi/", "👟", "Giày bán lại có lời: lịch bốc thăm & giá rao",
                                             "Giá gốc vs giá rao trên スニダン, cách bốc thăm SNKRS / adidas / atmos — cập nhật mỗi ngày"),
                                        card("/guide/meo-mua-re/", "🛒", "7 cách mua hàng giảm giá ở Nhật",
                                             "Rakuten, Yahoo, Amazon, điểm điện máy, phiếu cổ đông, trang tích điểm, điện thoại 1 yên")]
                                       + [vcard(p) for p in ["/guide/kabunushi-yutai/"] if p in have]),
    ]
    vi_bar = ('<div class="gbar"><input id="gq" type="search" placeholder="🔍 Tìm mẹo (vd: huỷ đơn, trả máy, Pokémon…)">'
              '<div class="gtabs"><button class="gtab on" data-t="">Tất cả</button>'
              + "".join(f'<button class="gtab" data-t="{k}">{e(t)}</button>' for k, t, c in VI_TOPICS if c)
              + '</div></div>')
    vi_html = [vi_bar] + [f'<section class="gsec" data-t="{k}"><h2>{e(t)}</h2><div class="ggrid">{"".join(c)}</div></section>'
                          for k, t, c in VI_TOPICS if c]
    vi_html.append('<p class="gnone" hidden>Không tìm thấy bài phù hợp — hỏi trong nhóm Facebook bên dưới nhé.</p>'
                   '<script>(()=>{const q=document.getElementById("gq"),tabs=document.querySelectorAll(".gtab"),secs=document.querySelectorAll(".gsec[data-t]"),none=document.querySelector(".gnone");let t="";'
                   'const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").replace(/đ/g,"d");'
                   'function f(){const w=norm(q.value.trim());let n=0;secs.forEach(s=>{let k=0;s.querySelectorAll(".gcard").forEach(c=>{const ok=(!t||s.dataset.t===t)&&(!w||norm(c.textContent).includes(w));c.hidden=!ok;k+=ok});s.hidden=!k;n+=k});none.hidden=!!n}'
                   'tabs.forEach(b=>b.onclick=()=>{t=b.dataset.t;tabs.forEach(x=>x.classList.toggle("on",x===b));f()});q.oninput=f})();</script>')
    idx_body = (f'<nav class="bc"><a href="/">トップ</a> › 買取ガイド</nav><h1>📚 買取ガイド</h1>'
                f'<p class="lead">買取価格の比較データをもとに、高く売る・安く買うためのポイントをまとめています。</p>{"".join(ja_html)}')
    out = site / "guide"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page("買取ガイド｜高く売る・安く買うためのポイント - 買取プライス",
                                         "iPhone・ポケカBOXを高く売る方法、株主優待券で安く買う方法など。大手買取店の価格比較データをもとに解説。",
                                         "/guide/", idx_body, [], updated), encoding="utf-8")
    vi_body = (f'<nav class="bc"><a href="/vi/">Trang chủ</a> › Mẹo & Hướng dẫn</nav><h1>📚 Mẹo & Hướng dẫn</h1>'
               f'<p class="lead">Kinh nghiệm bán hàng cho tiệm kaitori và mẹo mua rẻ ở Nhật. Bài có nhãn 日本語 hiện chỉ có tiếng Nhật.</p>{"".join(vi_html)}'
               f'<p><a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">👥 Hỏi đáp trong nhóm Facebook "Săn Giá Kaitori Nhật Bản" →</a></p>')
    out = site / "guide" / "vi"
    out.mkdir(parents=True, exist_ok=True)
    pv = page("Mẹo & Hướng dẫn bán kaitori, mua rẻ ở Nhật | Kaitori Price",
              "Kinh nghiệm bán iPhone, máy game, thẻ Pokémon cho tiệm kaitori và mẹo mua rẻ ở Nhật.", "/guide/vi/", vi_body, [], updated)
    pv = pv.replace('<html lang="ja">', '<html lang="vi">', 1).replace(
        '<a class="hd-cta" href="/">全商品を比較 →</a>', '<a class="hd-cta" href="/vi/">So giá 9 tiệm →</a>', 1)
    (out / "index.html").write_text(pv, encoding="utf-8")
    extra.append(("/guide/vi/", "weekly"))
    from . import visa
    extra += visa.build(page, e, site, updated)
    return [("/guide/", "weekly")] + [(p, "daily") for p, _, _ in guides] + extra
