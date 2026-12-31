(async function () {
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const yen = (n) => n.toLocaleString("ja-JP") + "円";
  const man = (n) => (lang === "vi" ? (n / 10000).toLocaleString("vi-VN", { maximumFractionDigits: 2 }) + " man" : n.toLocaleString("ja-JP") + "円");
  const bust = "?" + Math.floor(Date.now() / 600000);
  // mặc định theo ngôn ngữ trình duyệt: máy tiếng Việt → vi, còn lại (Nhật, Googlebot…) → ja; ?lang=vi|ja để ép
  const qLang = new URLSearchParams(location.search).get("lang");
  let forceJapanese = qLang === "ja";
  let lang = (["vi", "ja"].includes(qLang) && qLang) || (location.pathname.startsWith("/vi") && "vi") || localStorage.getItem("lang") ||
    ((navigator.languages || [navigator.language || ""]).some((l) => /^vi/i.test(l)) ? "vi" : "ja");
  const T = () => window.I18N[lang];
  function appUrl(query = "") {
    const url = new URL(lang === "vi" ? "/vi/" : "/", location.origin);
    url.search = query;
    if (forceJapanese) url.searchParams.set("lang", "ja");
    return url.pathname + url.search;
  }

  const idx = await fetch("data/index.json" + bust).then((r) => r.json());
  const SH = idx.shops, CATS = idx.cats;
  // 28/12: nghỉ Tết theo trang chính thức của tiệm (mobile-ichiban.com: nghỉ 29/12–03/01, ngày 28 nhận tại tiệm tới 19:00) → nhãn nhỏ trên thẻ giá, tự hết sau ngày cuối
  const CLOSED = { mobile_ichiban: ["2026-12-28", "2027-01-03", "休業 12/29〜1/3", "nghỉ 29/12–3/1"], ichome: ["2026-12-29", "2027-01-03", "休業 12/29〜1/3", "nghỉ 29/12–3/1"], rudeya: ["2026-12-29", "2027-01-03", "休業 12/30〜1/3", "nghỉ 30/12–3/1"], guestmobile: ["2026-12-30", "2027-01-05", "休業 〜1/5 15時", "nghỉ tới 5/1 15h"], keitaigod: ["2026-12-30", "2027-01-05", "休業 〜1/5 15時", "nghỉ tới 5/1 15h"], morimori: ["2026-12-30", "2027-01-03", "休業 12/31〜1/1 (なんば〜1/3)", "nghỉ 31/12–1/1 (Namba tới 3/1)"] }; // ルデヤ: kaitori-rudeya.com/news 15/12; 1丁目: 1-chome.com お知らせ 29/12; ゲストモバイル/ケータイゴッド: trang chủ お知らせ 30/12; 森森: morimori-kaitori.jp/news/274

  // 31/12 (GPT gợi ý + số đo: 30/12 3/11 lượt bấm vào tiệm đang nghỉ): tiệm #1 nghỉ Tết → 1 dòng "tiệm giá cao nhất đang mở" (không đổi thứ tự)
  const openLine = (it, shops, bestS, lnk, pv) => {
    if (!closedTag(bestS)) return "";
    const o = shops.find(([sid]) => !closedTag(sid)); if (!o) return "";
    const nm = esc(SH[o[0]]?.name || o[0]);
    return `<div class="ref-line">🏮 ${lang === "vi" ? `Tết: ${esc(SH[bestS]?.name || bestS)} đang nghỉ · Giá cao nhất ở tiệm chưa báo nghỉ:` : `年末年始：${esc(SH[bestS]?.name || bestS)}は休業中 · 休業告知のない店の最高値：`} <a href="${esc(lnk(o[0], o[1]))}" target="_blank" rel="noopener nofollow">${nm} ${pv(o)}</a></div>`;
  };
  const closedTag = (sid) => { const c = CLOSED[sid]; return c && jstDay() >= c[0] && jstDay() <= c[1] ? `<span class="nt">${lang === "vi" ? c[3] : c[2]}</span>` : ""; };
  const cache = {}, hcache = {};
  const ICON = { phone: "📱", tablet: "📲", game: "🎮", card: "🃏", pc: "💻", camera: "📷", audio: "🎧", appliance: "🔌", watch: "⌚", hobby: "🧸", other: "📦" };
  const PRICE = [[0, Infinity], [0, 10000], [10000, 50000], [50000, 200000], [200000, Infinity]];
  const desktopResults = matchMedia("(min-width:901px)");
  let preferredLayout = localStorage.getItem("layout2");
  if (!["card", "table"].includes(preferredLayout)) preferredLayout = null;
  const st = { view: "home", cat: null, q: "", f: { cat: new Set(), brand: new Set(), series: new Set(), cap: new Set(), shop: new Set() },
    price: 0, multi: false, gap: false, sort: "rec" };

  const promos = await fetch("promos.json" + bust).then((r) => r.json()).catch(() => ({ groups: [], inline: {} }));
  const AFF = promos.inline || {};
  // mã giới thiệu tiệm (promos.json → ref): hiện ở dòng giá tiệm đó + thẻ ở trang Ưu đãi
  const REF = Object.fromEntries(Object.entries(promos.ref || {}).filter(([, r]) => r && r.code));
  const refText = (sid) => { const r = REF[sid]; if (!r) return "";
    return lang === "vi" ? `🎁 Mã giới thiệu ${r.code}: coupon ${r.bonus.toLocaleString()}円 (nhập khi đăng ký mới)` : `🎁 紹介コード ${r.code} で${r.bonus.toLocaleString()}円分クーポン`; };
  const pxSeen = new Set();
  function pixel(src) {  // ảnh 1x1 đo lượt hiển thị A8 — mỗi chương trình 1 lần/trang
    if (!src || pxSeen.has(src)) return;
    pxSeen.add(src);
    const i = new Image(1, 1); i.src = src; i.alt = ""; i.style.cssText = "position:absolute;width:1px;height:1px;opacity:0"; document.body.appendChild(i);
  }
  // nút mua hàng mới qua もしもアフィリエイト (楽天市場 / Yahoo!ショッピング)
  const MOSHIMO = { rakuten: [5876750, 54, 54, 616, (q) => "https://search.rakuten.co.jp/search/mall/" + encodeURIComponent(q) + "/"],
    yahoo: [5876756, 1225, 1925, 18502, (q) => "https://shopping.yahoo.co.jp/search?p=" + encodeURIComponent(q)] };
  const buyQ = (it) => (it.key.startsWith("iPhone") ? it.key.split("|")[0] : it.name).replace(/[【\[(（][^】\])）]*[】\])）]/g, " ").replace(/\s+/g, " ").trim().slice(0, 60);
  const mLink = (k, q) => { const [a, p, pc, pl, u] = MOSHIMO[k]; return `https://af.moshimo.com/af/c/click?a_id=${a}&p_id=${p}&pc_id=${pc}&pl_id=${pl}&url=${encodeURIComponent(u(q))}`; };
  function buyBox(it) {
    const q = buyQ(it);
    return `<div class="buy"><span class="pr">PR</span><span>${T().buyNew}</span><a href="${mLink("rakuten", q)}" target="_blank" rel="sponsored nofollow noopener">楽天</a><a href="${mLink("yahoo", q)}" target="_blank" rel="sponsored nofollow noopener">Yahoo!</a></div>`;
  }
  // 30/12: affBox dời lên ngay dưới nút mở tiệm (trước nằm dưới nút biểu đồ: 1 lượt bấm đối tác/tuần)
  // nhiều chương trình cho 1 nhóm hàng → chọn cố định theo sản phẩm (xen kẽ đều, để so chương trình nào hiệu quả)
  function affBox(cat, key = "") {
    let a = AFF[cat]; if (!a) return "";
    if (Array.isArray(a)) { let h = 0; for (const ch of key) h = (h * 31 + ch.charCodeAt(0)) >>> 0; a = a[h % a.length]; }
    pixel(a.px + "?a8mat=" + a.a8mat);
    return `<div class="aff"><span class="pr">PR</span><span>${T().affText}</span><a href="https://px.a8.net/svt/ejp?a8mat=${a.a8mat}" target="_blank" rel="sponsored nofollow noopener">${esc(a.name)} →</a></div>`;
  }
  // thẻ tín dụng tích điểm cho sản phẩm bán ở Apple (promos.cardpay) — thay dòng 楽天/Yahoo để thẻ không dài thêm
  function cardBox(it) {
    const c = promos.cardpay; if (!c || !c.a8mat || !it.msrp) return "";
    pixel(c.px + "?a8mat=" + c.a8mat);
    return `<div class="aff"><span class="pr">PR</span><span>${T().cardText}</span><a href="https://px.a8.net/svt/ejp?a8mat=${c.a8mat}" target="_blank" rel="sponsored nofollow noopener">${esc(c.name)} →</a></div>`;
  }
  const loadCat = async (c) => (cache[c] ||= FACETS.enrich(await fetch(`data/cat/${c}.json` + bust).then((r) => r.json())));
  const loadHist = async (c) => (hcache[c] ||= await fetch(`data/hist/${c}.json` + bust).then((r) => r.json()).catch(() => ({})));

  // ================= "Của tôi": theo dõi (♥) + kho hàng — lưu trên máy (localStorage), không cần đăng nhập
  const MINE_KEY = "kp_mine";
  const mine = (() => { try { return { watch: {}, stock: {}, ...JSON.parse(localStorage.getItem(MINE_KEY) || "{}") }; } catch { return { watch: {}, stock: {} }; } })();
  const saveMine = () => localStorage.setItem(MINE_KEY, JSON.stringify(mine));
  const idOf = (it) => it.cat + "|" + it.key;
  const REG = new Map();  // id → item đang hiển thị (để bấm ♥ / lưu kho biết món nào)
  async function mineItems() {
    const ids = [...new Set([...Object.keys(mine.watch), ...Object.keys(mine.stock)])];
    const cats = [...new Set(ids.map((i) => i.split("|")[0]).filter((c) => CATS[c]))];
    const all = (await Promise.all(cats.map(loadCat))).flat();
    const m = new Map(all.map((it) => [idOf(it), it]));
    return m;
  }
  function changedWatch(m) {
    // món theo dõi có giá cao nhất khác lần cuối bạn xem
    // 26/12: + món đã đạt giá mục tiêu (🎯) dù giá không đổi
    return Object.entries(mine.watch).map(([id, w]) => ({ id, w, it: m.get(id) })).filter((x) => x.it && (x.it.best !== x.w.seen || (x.w.target && x.it.best >= x.w.target)));
  }

  // ================= 👀 "Từ lần trước bạn xem": tự nhớ món đã xem (chỉ lưu trên máy bạn), lần sau vào báo giá đổi bao nhiêu
  const REC_ON = false;  // 06/12: 7 ngày hiện 203 lần, bấm 2 (1%) → tắt hiển thị, vẫn lưu lịch sử trên máy
  const REC_KEY = "kp_recent", REC_GAP = 3 * 36e5;  // cách ≥3 giờ mới tính là "lần trước"
  let recent = []; try { const r = JSON.parse(localStorage.getItem(REC_KEY) || "[]"); if (Array.isArray(r)) recent = r.filter((x) => x && x.id && x.name); } catch {}
  const saveRec = () => { try { localStorage.setItem(REC_KEY, JSON.stringify(recent.slice(0, 8).map(({ cur, ...r }) => r))); } catch {} };
  function noteSeen(it) {
    if (!it || !it.best) return;
    const id = idOf(it), now = Date.now(), i = recent.findIndex((r) => r.id === id);
    const r = i >= 0 ? recent.splice(i, 1)[0] : { id };
    if (r.t && now - r.t > REC_GAP) { r.pp = r.p; r.pt = r.t; }
    Object.assign(r, { name: it.name, p: it.best, t: now, cur: it.best });
    recent.unshift(r); saveRec(); renderRecent();
  }
  let recReady = false;
  async function initRecent() {
    const now = Date.now(), use = recent.slice(0, 6);
    if (use.length) {
      const cats = [...new Set(use.map((r) => r.id.split("|")[0]).filter((c) => CATS[c]))];
      const m = new Map((await Promise.all(cats.map((c) => loadCat(c).catch(() => [])))).flat().map((it) => [idOf(it), it]));
      for (const r of use) {
        const it = m.get(r.id); if (!it || !it.best) continue;
        r.cur = it.best;
        if (r.t && now - r.t > REC_GAP) { r.pp = r.p; r.pt = r.t; r.p = it.best; r.t = now; }  // lần vào mới: mốc so sánh = giá lần trước
      }
      saveRec();
      const back = use.filter((r) => r.pt).length;
      if (back && REC_ON) window.kpTrack?.("recent_show", { n: back });
    }
    recReady = true; renderRecent();
  }
  function renderRecent() {
    const el = $("#recent"); if (!el) return;
    const t = T(), hide = !REC_ON || !recReady || (!st.q && (st.view === "mine" || st.view === "deals"));
    const rows = hide ? [] : recent.filter((r) => r.pp && r.pt).slice(0, 6);
    if (!rows.length) { el.innerHTML = ""; return; }
    const now = Date.now();
    el.innerHTML = `<div class="rec"><b class="rec-t">${t.recTitle}</b>` + rows.map((r) => {
      const cur = r.cur ?? r.p, d = cur - r.pp, cls = d > 0 ? "up" : d < 0 ? "dn" : "eq";
      const dd = d ? `${d > 0 ? "▲" : "▼"}${Math.abs(d).toLocaleString("ja-JP")}円` : t.recSame;
      return `<button class="rec-i" data-q="${esc(r.name)}" title="${esc(`${t.recAgo((now - r.pt) / 36e5)}: ${yen(r.pp)} → ${yen(cur)}`)}"><span class="rn">${esc(r.name.replace(/^iPhone /, ""))}</span><span class="rp">${yen(cur)}</span><b class="${cls}">${dd}</b><small>${t.recAgo((now - r.pt) / 36e5)}</small></button>`;
    }).join("") + "</div>";
  }

  // ================= Hôm nay / 今日のチェック
  // Dữ liệu: data/today.json (radar/pages.py today_json, sinh lúc build) + data/cat/*.json cho món ♥. Mỗi phần tự xử lý
  // lúc đang tải / trống / lỗi để phần khác và ô tìm kiếm vẫn chạy. Mốc "lần bạn xem" lưu trong kp_mine.watch[id].v = {p, t}
  // (theo ID phiên bản cat|key), chỉ cập nhật khi mở chi tiết món đó (markViewed).
  const jstNow = () => new Date(Date.now() + 9 * 36e5);
  const jstDay = (d = jstNow()) => d.toISOString().slice(0, 10);
  function dShow(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || "");
    if (!m) return "";
    const weekday = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay();
    return lang === "vi" ? `${+m[3]}/${+m[2]} (${["CN", "T2", "T3", "T4", "T5", "T6", "T7"][weekday]})`
      : `${+m[2]}/${+m[3]} （${"日月火水木金土"[weekday]}）`;
  }
  const tsShow = (ts) => { const m = /^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})/.exec(ts || ""); if (!m) return ""; return m[1] === jstDay() ? m[2] : `${dShow(m[1]).split(" ")[0]} ${m[2]}`; };
  const todayItemUrl = (name, id) => `${lang === "vi" ? "/vi/" : "/"}?q=${encodeURIComponent(name)}&item=${encodeURIComponent(id)}${lang === "ja" ? "&lang=ja" : ""}`;
  const ICO_SHARE = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7"/><path d="M12 3v12"/><path d="m7 8 5-5 5 5"/></svg>';
  const dYen = (d) => `${d > 0 ? "▲" : "▼"}${Math.abs(d).toLocaleString("ja-JP")}円`;
  const TODAY_PANES = ["mv", "ev", "wl"];
  const todayMessage = (text) => `<div class="td-e">${esc(text)}</div>`;
  const expandedTodayPanes = new Set();
  let todayPane = "mv", todayRequest = null, todayRendered = false, todayPaint = 0, todayShown = false;
  function markViewed(it) {
    if (!it || !it.best) return;
    const w = mine.watch[idOf(it)]; if (!w) return;
    w.v = { p: it.best, t: Date.now() }; w.seen = it.best;
    try { saveMine(); } catch {}
  }
  function todayOn() { return st.view === "home" && !st.q; }
  async function renderToday() {
    const el = $("#today"); if (!el) return;
    const renderId = ++todayPaint;
    el.hidden = !todayOn(); if (el.hidden) return;
    const t = T().today;
    const box = (key, title, body, more = "") => `<section id="td-${key}" class="td-c td-${key}${expandedTodayPanes.has(key) ? " td-expanded" : ""}"><div class="td-h"><h2>${title}</h2>${more}</div>${body}</section>`;
    const wait = todayMessage(t.loading);
    const paint = (mv, ev, wl, n = 0) => {
      const buttons = TODAY_PANES.map((key, i) => `<button type="button" data-td-pane="${key}" aria-controls="td-${key}" aria-pressed="${key === todayPane}">${t.tabs[i]}</button>`).join("");
      const active = document.activeElement?.dataset.tdPane;
      el.dataset.pane = todayPane;
      el.innerHTML = `<div class="td-t">📅 ${t.heading} <small>${esc(dShow(jstDay()))} · ${t.timezone}</small></div><div class="td-tabs">${buttons}</div><div class="td-g">
        ${box("mv", t.movers, mv, `<small>${t.previous}</small>`)}
        ${box("ev", t.events, ev, `<a class="td-more" href="${t.calendarPath}" data-tk="cal">${t.calendar}</a>`)}
        ${box("wl", t.watch, wl, n ? `<button class="td-more" data-v="mine" type="button">${t.all}</button>` : "")}</div>`;
      for (const key of TODAY_PANES) {
        const panel = el.querySelector(`#td-${key}`);
        const list = panel.querySelector(".td-l");
        if (!list || list.children.length < 3) continue;
        const expanded = expandedTodayPanes.has(key);
        list.id = `td-list-${key}`;
        panel.insertAdjacentHTML("beforeend", `<button class="td-expand td-more" type="button" data-td-more="${key}" aria-controls="${list.id}" aria-expanded="${expanded}">${expanded ? t.less : T().more}</button>`);
      }
      if (active) el.querySelector(`[data-td-pane="${active}"]`)?.focus({ preventScroll: true });
    };
    if (!todayRendered) paint(wait, wait, wait);
    todayRequest ||= fetch("data/today.json" + bust).then((r) => r.ok ? r.json() : null).catch(() => null);
    const [d, wl] = await Promise.all([
      todayRequest, todayWatch().catch(() => todayMessage(t.watchError)),
    ]);
    if (renderId !== todayPaint) return;
    const err = todayMessage(t.error);
    todayRendered = true;
    paint(d ? todayMovers(d) : err, d ? todayEvents(d) : err, wl, Object.keys(mine.watch).length);
    moverChip(d);
    if (!todayShown) { todayShown = true; window.kpTrack?.("today_show", { n: Object.keys(mine.watch).length ? "watch" : "nowatch" }); }
  }
  // 13/12: 7 ngày "Hôm nay" hiện 146 lần, bấm giá 0; chip 🔥 Hay xem được bấm ~9/ngày → đưa món biến động mạnh nhất thành 1 chip 📈 đầu hàng chip
  function moverChip(d) {
    const qp = $("#qpick"); if (!qp || !d || d.today !== jstDay()) return;
    const m = (d.movers || []).find((x) => x && x.best && x.d); if (!m) return;
    let a = qp.querySelector("a.qp-mv");
    if (!a) { a = document.createElement("a"); a.className = "qp-mv"; }
    qp.querySelector(lang === "vi" ? "a[data-qpick-18]" : "span")?.after(a);
    a.href = todayItemUrl(m.name, m.id);
    a.textContent = `📈 ${m.name.replace(/^iPhone /, "")} ${dYen(m.d)}`;
  }
  function pickTodayPane(button) {
    todayPane = button.dataset.tdPane;
    const section = $("#today");
    section.dataset.pane = todayPane;
    section.querySelectorAll("[data-td-pane]").forEach((tab) => tab.setAttribute("aria-pressed", String(tab === button)));
  }

  function expandTodayPane(button) {
    const key = button.dataset.tdMore, expanded = !expandedTodayPanes.has(key);
    if (expanded) expandedTodayPanes.add(key);
    else expandedTodayPanes.delete(key);
    button.closest(".td-c").classList.toggle("td-expanded", expanded);
    button.setAttribute("aria-expanded", String(expanded));
    button.textContent = expanded ? T().today.less : T().more;
  }
  function todayMovers(d) {
    const t = T().today;
    if (d.today !== jstDay()) return todayMessage(t.stale);
    const rows = (d.movers || []).filter((m) => m && m.best && m.d).slice(0, 3);
    if (!rows.length) return todayMessage(t.noMoves);
    return '<ul class="td-l">' + rows.map((m) => {
      const url = todayItemUrl(m.name, m.id), shop = SH[m.shop]?.name || m.shop;
      const share = `${T().shareText(m.name, yen(m.best), shop)} · ${t.previous} ${dYen(m.d)}`;
      const sell = lang === "ja" ? m.sell_url?.split("#")[0] : m.sell_url;
      return `<li><a class="td-i" href="${esc(url)}" data-tk="item" data-n="${esc(m.name)}">
        <span class="td-n">${esc(m.name)}</span><span class="td-p">${yen(m.best)} <b class="${m.d > 0 ? "up" : "dn"}">${dYen(m.d)}</b></span>
        <small>${esc(t.update(shop, tsShow(m.ts)))}</small></a>
        <div class="td-actions"><button class="td-sh" type="button" data-url="${esc(location.origin + url)}" data-title="${esc(m.name)}" data-text="${esc(share)}" aria-label="${T().share}">${ICO_SHARE}</button>
        ${sell ? `<a class="td-more" href="${esc(sell)}" data-tk="sell" data-n="${esc(m.name)}">${t.sell}</a>` : ""}</div></li>`;
    }).join("") + "</ul>";
  }
  function todayEvents(d) {
    const t = T().today, japanese = lang === "ja";
    const now = jstNow().toISOString();
    const td = now.slice(0, 10), hm = now.slice(11, 16);
    const evs = (d.events || []).filter((x) => {
      if (!x?.date || (japanese && !x.title_ja)) return false;
      const end = x.end || x.date;
      return end > td || (end === td && (!x.end_time || hm < x.end_time));
    }).map((x) => ({ ...x, open: x.date <= td }));
    const lot = evs.filter((x) => x.kind === "lottery" || x.kind === "online");
    const use = (lot.length >= 3 ? lot : lot.concat(evs.filter((x) => !lot.includes(x))))
      .sort((a, b) => (b.official - a.official) || (b.open - a.open) || ((a.open ? a.end || a.date : a.date).localeCompare(b.open ? b.end || b.date : b.date)))
      .slice(0, 3);
    if (!use.length) return todayMessage(t.noEvents);
    return '<ul class="td-l">' + use.map((x) => {
      const title = (japanese ? x.title_ja : x.title) || "";
      const where = japanese ? x.where_ja : x.where;
      const kind = t.kinds[x.kind] || "";
      const last = x.open && (x.end || x.date) === td;
      const stt = `<b class="td-st ${last ? "hot" : x.open ? "on" : "soon"}">${last ? t.last : x.open ? t.open : t.soon}</b>`;
      const deadline = `${dShow(x.end || x.date)}${x.end_time ? " " + x.end_time : ""}`;
      const starts = t.starts(`${dShow(x.date)}${x.time ? " " + x.time : ""}`);
      const when = x.open ? (x.end || x.end_time ? t.ends(deadline) : t.onDate(dShow(x.date))) : `${starts}${x.end || x.end_time ? ` → ${t.ends(deadline)}` : ""}`;
      const calUrl = location.origin + t.calendarPath + "#" + encodeURIComponent(x.id || "");
      const src = x.src ? `<a class="td-src" href="${esc(x.src)}" target="_blank" rel="noopener nofollow" data-tk="src" data-n="${esc(title)}">${x.official ? t.official : t.unofficial}</a>` : "";
      return `<li><div class="td-i"><span class="td-n">${stt} ${kind && !title.toLowerCase().includes(kind.toLowerCase()) ? esc(kind) + " · " : ""}${esc(title)}</span><small>${esc(when)}${where ? ` · ${esc(where)}` : ""}</small>${src}</div>
        <button class="td-sh" type="button" data-url="${esc(calUrl)}" data-title="${esc(title)}" data-text="${esc(`${title} (${when})`)}" data-ev="1" aria-label="${T().share}">${ICO_SHARE}</button></li>`;
    }).join("") + "</ul>";
  }
  async function todayWatch() {
    const t = T().today;
    const ids = Object.keys(mine.watch);
    if (!ids.length) return todayMessage(t.noWatch);
    const m = await mineItems(), now = Date.now();
    const rows = ids.map((id) => ({ id, w: mine.watch[id], it: m.get(id) })).filter((x) => x.w)
      .map((x) => ({ ...x, base: x.w.v?.p ?? x.w.seen, d: x.it && (x.w.v?.p ?? x.w.seen) ? x.it.best - (x.w.v?.p ?? x.w.seen) : 0 }))
      .map((x) => ({ ...x, hit: !!(x.it && x.w.target && x.it.best >= x.w.target) }))
      .sort((a, b) => (!!b.it - !!a.it) || (b.hit - a.hit) || (Math.abs(b.d) - Math.abs(a.d)));
    return '<ul class="td-l">' + rows.slice(0, 5).map(({ w, it, base, d, hit }) => {
      if (!it) return `<li><div class="td-i"><span class="td-n">${esc(w.name || "")}</span><small>${t.noPrice}</small></div></li>`;
      const ago = w.v?.t ? T().recAgo((now - w.v.t) / 36e5) : "";
      const delta = d ? `<b class="${d > 0 ? "up" : "dn"}">${dYen(d)}</b>` : t.same;
      const chg = (hit ? `<b class="up">${esc(t.hit(yen(w.target)))}</b> · ` : "") + (base ? `${delta} · ${t.since}${ago ? ` (${ago})` : ""}` : t.noBaseline);
      return `<li><a class="td-i" href="${esc(todayItemUrl(it.name, idOf(it)))}" data-tk="watch" data-n="${esc(it.name)}"><span class="td-n">${esc(it.name)}</span><span class="td-p">${yen(it.best)} <small>· ${esc(SH[it.best_shop]?.name || "")}</small></span><small>${chg}</small></a></li>`;
    }).join("") + "</ul>";
  }
  async function shareLink(url, title, text, kind) {
    if (navigator.share) {
      try {
        await navigator.share({ title, text, url });
        window.kpTrack?.("today_share", { step: kind, item: title });
        return;
      } catch (err) { if (err?.name === "AbortError") return; }
    }
    try { await navigator.clipboard.writeText(text + "\n" + url); } catch { toast(url); return; }
    window.kpTrack?.("today_share", { step: kind, item: title });
    toast(T().linkCopied);
  }

  // ================= static text
  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { const v = T()[el.dataset.i18n]; if (typeof v === "string") el.textContent = v; });
    // nút VI | JP: ngôn ngữ đang dùng được tô đậm, bấm để đổi
    $("#lang").innerHTML = `<span class="${lang === "vi" ? "on" : ""}">VI</span><span class="${lang === "ja" ? "on" : ""}">JP</span>`;
    $("#lang").setAttribute("aria-label", T().drLang);
    $(".hd .logo").href = appUrl();
    for (const link of document.querySelectorAll("#qpick a")) {
      const query = new URLSearchParams(link.search);
      query.delete("lang");
      link.href = appUrl(query.toString());
    }
    const fbg = $("#fbg"); if (fbg) fbg.hidden = lang !== "vi";
    // đầu/chân trang theo ngôn ngữ: link hướng dẫn + tên danh mục
    $("#hdGuide") && ($("#hdGuide").href = lang === "vi" ? "/guide/vi/" : "/guide/");
    $("#ftGuide").href = $("#hdGuide").href;
    $("#ftRanking").href = lang === "vi" ? "/vi/xep-hang/" : "/ranking/";
    $("#ftGuideJa") && ($("#ftGuideJa").hidden = lang === "vi");
    $("#ftGuideVi") && ($("#ftGuideVi").hidden = lang !== "vi");
    document.querySelectorAll(".ft-col a[data-c]").forEach((a) => { a.textContent = lang === "vi" ? (T().cats[a.dataset.c] || a.textContent) : (CAT_JA[a.dataset.c] || a.textContent); });  // nhóm FB tiếng Việt: chỉ hiện cho người dùng tiếng Việt
    $("#q").placeholder = T().search;
    $("#upd").innerHTML = `<span class="upd-l">${T().upd} ${idx.updated.slice(0, 5)}</span>${idx.updated.slice(5)}`; $("#upd").title = `${T().upd} ${idx.updated}`;
    $("#heroStat").textContent = T().hero(Object.keys(SH).length, idx.total.toLocaleString());
    $("#shops").innerHTML = T().stores + " " + Object.values(SH).map((s) => `<a href="${s.url}" target="_blank" rel="noopener">${s.name}</a>`).join("・");
    $("#sort").innerHTML = Object.entries(T().sort).map(([k, v]) => `<option value="${k}" ${st.sort === k ? "selected" : ""}>${v}</option>`).join("");
    if (document.body.classList.contains("dr-open")) renderDrawer();
    if (!$("#a2hs").hidden) localizeInstallPrompt();
    $("#vtog [data-v=card]").setAttribute("aria-label", T().layoutCard);
    $("#vtog [data-v=table]").setAttribute("aria-label", T().layoutTable);
    chips();
  }
  let chipsLang = null;
  function mobileCat() {
    // điện thoại: 1 hàng gọn [🏠] [Nhóm đang chọn ▾] [🎁], bấm ▾ mở lưới tất cả nhóm
    const t = T(), short = t.catsShort || {};
    const cur = st.view === "cat" && !st.q ? `${ICON[st.cat] || ""} ${short[st.cat] || t.cats[st.cat] || ""}` : `📂 ${t.pickShort}`;
    $("#mcLabel").textContent = cur;
    $("#mcPick").classList.toggle("on", st.view === "cat" && !st.q);
    $("#mcat .mc-home").classList.toggle("on", st.view === "home" && !st.q);
    $("#mcDeal").innerHTML = `🎁<span class="dl">${t.dealsShort}</span><small class="prb">PR</small>`;
    $("#mcDeal").classList.toggle("on", st.view === "deals" && !st.q);
    $("#mcMine").classList.toggle("on", st.view === "mine" && !st.q);
    $("#hdMine").classList.toggle("on", st.view === "mine" && !st.q);
    $("#cgTitle").textContent = t.pickCat;
  }
  function chips() {
    mobileCat();
    // chỉ dựng lại HTML khi đổi ngôn ngữ; còn lại chỉ đổi class → thanh chip không bị nhảy/mất vị trí cuộn ngang
    if (chipsLang === lang) {
      document.querySelectorAll("#chips button, #cgrid button").forEach((b) => {
        const on = b.dataset.c ? st.view === "cat" && st.cat === b.dataset.c && !st.q : st.view === b.dataset.v && !st.q;
        b.classList.toggle("on", on);
      });
      return;
    }
    chipsLang = lang;
    // thứ tự cố định theo mức quan tâm của người đi kaitori (hot trước)
    const PRIO = ["phone", "game", "camera", "card", "tablet", "audio", "watch", "pc", "hobby", "appliance", "other"];
    const order = Object.entries(CATS).sort((a, b) => (PRIO.indexOf(a[0]) + 99) % 99 - (PRIO.indexOf(b[0]) + 99) % 99);
    const short = T().catsShort || {};
    $("#chips").innerHTML =
      `<button data-v="home" class="${st.view === "home" ? "on" : ""}"><span class="lf">${T().home}</span><span class="ls">🏠</span></button>` +
      order.map(([c, v]) => `<button data-c="${c}" class="${st.view === "cat" && st.cat === c && !st.q ? "on" : ""}">${ICON[c] || ""} <span class="lf">${T().cats[c] || v.label}</span><span class="ls">${short[c] || T().cats[c] || v.label}</span><small>${v.count.toLocaleString()}</small></button>`).join("") +
      `<button data-v="deals" class="deal ${st.view === "deals" ? "on" : ""}">${T().deals}</button>`;
    // "♥ Của tôi" không phải nhóm hàng → đặt trên header (máy tính), không trộn vào hàng chip
    $("#hdMine").innerHTML = `♥ <span>${T().mine}</span><b class="mine-n" hidden></b>`;
    $("#hcats").innerHTML = `<h2>${T().hcTitle}</h2><div class="cgrid">` + order.map(([c, v]) =>
      `<button data-c="${c}"><span class="ci">${ICON[c] || "📦"}</span><span class="cn">${short[c] || T().cats[c] || v.label}</span><span class="cc">${v.count.toLocaleString()}</span></button>`).join("") + "</div>";
    $("#cgrid").innerHTML = order.map(([c, v]) =>
      `<button data-c="${c}" class="${st.view === "cat" && st.cat === c && !st.q ? "on" : ""}"><span class="ci">${ICON[c] || "📦"}</span><span class="cn">${short[c] || T().cats[c] || v.label}</span><span class="cc">${v.count.toLocaleString()}</span></button>`).join("");
  }

  // ================= card / table
  function spark(it, w = 84, h = 32) {
    const s = ((hcache[it.cat] || {})[it.key] || []).slice(-30);
    if (s.length < 2) return "";
    const v = s.map((p) => p[1]), mn = Math.min(...v), mx = Math.max(...v), r = mx - mn || 1;
    const pts = v.map((y, i) => [(i / (v.length - 1)) * (w - 6) + 2, 3 + (1 - (y - mn) / r) * (h - 8)]);
    const c = v[v.length - 1] >= v[0] ? "#16a34a" : "#dc2626", line = pts.map((p) => p.map((n) => n.toFixed(1)).join(",")).join(" ");
    const [ex, ey] = pts[pts.length - 1];
    return `<svg class="spark" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><path d="M${pts[0][0].toFixed(1)},${h - 1} L${line.replace(/ /g, " L")} L${ex.toFixed(1)},${h - 1} Z" fill="${c}" opacity=".12"/><polyline fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round" points="${line}"/><circle cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="2.8" fill="${c}"/></svg>`;
  }
  // 18/11 · biểu đồ giá lớn (kiểu 価格推移グラフ): trục giá, ngày, cao/thấp nhất; chạm/rê để xem từng ngày
  function bigChart(it) {
    const s = ((hcache[it.cat] || {})[it.key] || []).slice(-90), vi = lang === "vi";
    if (s.length < 2) return `<p class="bc-none">${vi ? "Chưa đủ dữ liệu để vẽ biểu đồ (cần ≥2 ngày)." : "グラフ表示にはデータが不足しています（2日以上必要）。"}</p>`;
    const W = 640, H = 230, L = vi ? 104 : 74, R = 16, T = 16, B = 30, v = s.map((p) => p[1]);
    const mn = Math.min(...v), mx = Math.max(...v), pad = (mx - mn) * 0.12 || Math.max(mx * 0.01, 1), lo = mn - pad, hi = mx + pad;
    const X = (i) => L + (i / (v.length - 1)) * (W - L - R), Y = (y) => T + (1 - (y - lo) / (hi - lo)) * (H - T - B);
    const col = v[v.length - 1] >= v[0] ? "#16a34a" : "#dc2626", f = (n) => n.toFixed(1);
    const ax = (y) => (y >= 100000 ? (vi ? (y / 10000).toFixed(1).replace(".", ",") + " man" : (y / 10000).toFixed(1).replace(/\.0$/, "") + "万") : Math.round(y).toLocaleString());
    const md = (d) => `${+d.slice(5, 7)}/${+d.slice(8, 10)}`;
    const line = v.map((y, i) => `${f(X(i))},${f(Y(y))}`).join(" ");
    let g = (mx !== mn ? [mx, (mx + mn) / 2, mn] : [mx]).map((y) => `<line x1="${L}" x2="${W - R}" y1="${f(Y(y))}" y2="${f(Y(y))}" class="gl"/><text x="${L - 6}" y="${f(Y(y) + 4)}" text-anchor="end" class="ax">${ax(y)}</text>`).join("");
    g += [...new Set([0, (v.length - 1) >> 1, v.length - 1])].map((i) => `<text x="${f(X(i))}" y="${H - 8}" text-anchor="${i === 0 ? "start" : i === v.length - 1 ? "end" : "middle"}" class="ax">${md(s[i][0])}</text>`).join("");
    let mk = "";
    if (mx !== mn) for (const [y, lab, dy] of [[mx, vi ? "Cao nhất" : "最高", -8], [mn, vi ? "Thấp nhất" : "最低", 16]]) {
      const i = v.lastIndexOf(y), anc = X(i) > W - 110 ? "end" : X(i) < L + 50 ? "start" : "middle";
      mk += `<circle cx="${f(X(i))}" cy="${f(Y(y))}" r="3.5" fill="${col}"/><text x="${f(X(i))}" y="${f(Y(y) + dy)}" text-anchor="${anc}" class="mk">${lab} ${y.toLocaleString()}円</text>`;
    }
    const pts = s.map((p, i) => [f(X(i)), f(Y(p[1])), p[0], p[1], SH[p[2]]?.name || ""]);
    const dd = v[v.length - 1] - v[0], pc = ((dd / v[0]) * 100).toFixed(1);
    const sum = vi ? `${s.length} ngày (${md(s[0][0])}–${md(s[s.length - 1][0])}): ${dd === 0 ? "không đổi" : (dd > 0 ? "tăng " : "giảm ") + yen(Math.abs(dd)) + ` (${dd > 0 ? "+" : "−"}${Math.abs(pc).toFixed(1).replace(".", ",")}%)`}`
      : `${s.length}日間（${md(s[0][0])}〜${md(s[s.length - 1][0])}）：${dd === 0 ? "変動なし" : (dd > 0 ? "+" : "−") + yen(Math.abs(dd)) + `（${dd > 0 ? "+" : "−"}${Math.abs(pc)}%）`}`;
    return `<div class="bc-sum">${sum}</div><svg class="bchart" viewBox="0 0 ${W} ${H}" data-pts='${esc(JSON.stringify(pts))}' role="img" aria-label="${vi ? "Biểu đồ giá thu mua cao nhất theo ngày" : "最高買取価格の推移"}">${g}<path d="M${f(X(0))},${H - B} L${line.replace(/ /g, " L")} L${f(X(v.length - 1))},${H - B} Z" fill="${col}" opacity=".10"/><polyline fill="none" stroke="${col}" stroke-width="2.5" stroke-linejoin="round" points="${line}"/>${mk}<circle cx="${f(X(v.length - 1))}" cy="${f(Y(v[v.length - 1]))}" r="4.5" fill="#fff" stroke="${col}" stroke-width="2.5"/><g class="bc-cur" visibility="hidden"><line y1="${T}" y2="${H - B}" class="bc-vl"/><circle r="5" fill="${col}"/></g></svg><div class="bc-tip">${vi ? "Chạm vào biểu đồ để xem giá từng ngày" : "グラフをタップすると日別の価格を表示"}</div><p class="bc-note">${vi ? "Giá thu mua cao nhất mỗi ngày trong các tiệm. Giá đã qua, không phải dự báo." : "各日の最高買取価格（全店舗）。過去の価格であり予測ではありません。"}</p>`;
  }
  function chartPoint(svg, ev) {
    const pts = JSON.parse(svg.dataset.pts), r = svg.getBoundingClientRect(), x = ((ev.clientX - r.left) / r.width) * 640;
    let i = 0; for (let k = 1; k < pts.length; k++) if (Math.abs(pts[k][0] - x) < Math.abs(pts[i][0] - x)) i = k;
    const [px, py, d, p, sn] = pts[i], g = svg.querySelector(".bc-cur");
    g.setAttribute("visibility", "visible"); g.querySelector("line").setAttribute("x1", px); g.querySelector("line").setAttribute("x2", px);
    g.querySelector("circle").setAttribute("cx", px); g.querySelector("circle").setAttribute("cy", py);
    const tip = svg.nextElementSibling; tip.classList.add("on");
    tip.innerHTML = `<b>${d}</b> · ${yen(p)}${sn ? ` · ${esc(sn)}` : ""}`;
  }
  document.addEventListener("pointermove", (e) => { const sv = e.target.closest?.(".bchart"); if (sv && e.pointerType === "mouse") chartPoint(sv, e); });
  document.addEventListener("pointerdown", (e) => { const sv = e.target.closest?.(".bchart"); if (sv) chartPoint(sv, e); });
  // thước giá: hôm nay nằm ở đâu trong khoảng thấp–cao các ngày có dữ liệu
  function gauge(it) {
    const s = ((hcache[it.cat] || {})[it.key] || []).slice(-30);
    if (s.length < 3) return "";
    const v = s.map((p) => p[1]), mn = Math.min(...v), mx = Math.max(...v);
    if (mx === mn) return "";
    const pos = Math.max(0, Math.min(100, ((it.best - mn) / (mx - mn)) * 100)), t = T();
    const lab = pos >= 90 ? t.gHi(s.length) : pos <= 10 ? t.gLo(s.length) : t.gMid(s.length);
    return `<div class="gauge" title="${esc(t.trendTip)}"><div class="g-track"><span class="g-knob" style="left:${pos.toFixed(0)}%"></span></div><div class="g-ends"><span>${man(mn)}</span><span>${lab}</span><span>${man(mx)}</span></div></div>`;
  }
  // 📈 xu hướng: giá cao nhất hôm nay so với trung bình tối đa 7 ngày trước (cần ≥ 3 ngày dữ liệu). Chỉ nêu sự thật, không khuyên bán/giữ.
  function trend(it) {
    const s = (hcache[it.cat] || {})[it.key] || [];
    if (s.length < 3) return "";
    const prev = s.slice(-8, -1).map((p) => p[1]), avg = prev.reduce((a, b) => a + b, 0) / prev.length;
    const pct = ((it.best - avg) / avg) * 100, n = prev.length, t = T();
    const top = pct > 0.5 && s.length >= 4 && it.best >= Math.max(...s.map((p) => p[1]));
    const cls = pct > 0.5 ? "up" : pct < -0.5 ? "dn" : "eq";
    return `<span class="trend ${cls}" title="${esc(t.trendTip)}">${t.trend(cls, n, Math.abs(pct).toFixed(1))}${top ? t.trendTop(s.length) : ""}</span>`;
  }
  // tiệm không có trang riêng cho SP: link "#:~:text=" → trình duyệt tự cuộn tới & tô vàng đúng dòng sản phẩm
  const lstUrl = (p, it) => p.url.split("#")[0] + "#:~:text=" + encodeURIComponent((p.n || it.name).trim()).replace(/-/g, "%2D");
  function shopLink(sid, p, it) {
    const lst = SH[sid]?.list;
    return lst
      ? `<a href="${esc(lstUrl(p, it))}" target="_blank" rel="noopener nofollow" class="lst" data-copy="${esc(p.n || it.name)}" title="${esc(T().listTip)}">${SH[sid]?.name || sid} 🔍</a>`
      : `<a href="${esc(p.url)}" target="_blank" rel="noopener nofollow">${SH[sid]?.name || sid}</a>`;
  }
  function shopRows(it, shops) {
    const t = T();
    return shops.map(([sid, p, d], i) => {
      const extra = d != null ? (d > 0 ? `<span class="nt cd">${t.colDed(yen(d))}</span>` : d < 0 ? `<span class="nt">${p.min && p.min < p.price ? `${t.colUnk} (${yen(p.min)}〜${yen(p.price)})` : t.colUnk}</span>` : "")
        : p.min && p.min !== p.price ? `<span class="nt">${t.colorFrom} ${yen(p.min)}</span>` : p.note ? `<span class="nt">${esc(p.note.slice(0, 16))}</span>` : "";
      const lst = SH[sid]?.list, nm = SH[sid]?.name || sid;
      // cả dòng là 1 link sang trang tiệm (có ↗ ở cuối để người dùng biết bấm được)
      return `<a class="sh ${i === 0 && shops.length > 1 ? "top" : ""} ${lst ? "lst" : ""}" href="${esc(lst ? lstUrl(p, it) : p.url)}" target="_blank" rel="noopener nofollow"${lst ? ` data-copy="${esc(p.n || it.name)}" title="${esc(t.listTip)}"` : ""}>`
        + `<span class="sn"><b>${nm}</b>${lst ? `<i class="sq">${t.searchTag}</i>` : ""}${extra}${REF[sid] ? `<i class="ref">${esc(refText(sid))}</i>` : ""}</span><span class="p">${d < 0 && p.min && p.min < p.price ? yen(p.min) + "〜" : yen(p.price - (d > 0 ? d : 0))}</span><span class="go" aria-hidden="true">↗</span></a>`;
    }).join("");
  }
  // 🍎 so với giá niêm yết Apple (chỉ đời Apple đang bán: iPhone 18 / Duo)
  function msrpLine(it, best = it.best) {
    if (!it.msrp || !/^iPhone (18|Duo)\b/.test(it.key)) return "";
    const d = best - it.msrp, cls = d >= 0 ? "up" : "dn";
    return `<div class="msrp ${cls}" title="${esc(T().msrpTip)}">${T().msrpLine(yen(it.msrp), `<b>${d >= 0 ? "+" : "−"}${yen(Math.abs(d))}</b>`)}</div>`;
  }
  // 🎨 trừ tiền theo màu: đọc ghi chú tiệm ("ブラック,グレイシャー-7000,シルバー-11000", "色減額:White-6000"…)
  // → {by: {sid: {màu: số tiền}}, cols: [màu…]}; màu chỉ nhận khi có tên màu rõ ràng, số tiền 1.000–60.000円
  const COLS = [["white", /ホワイト|white/i], ["black", /ブラック|black/i], ["silver", /シルバー|silver/i], ["glacier", /グレイシャー|glacier/i],
    ["nightsky", /ナイトスカイ/i], ["blue", /ブルー|blue/i], ["orange", /オレンジ|orange/i], ["red", /レッド|バーガンディ|burgundy|red/i],
    ["pink", /ピンク|pink/i], ["green", /グリーン|green/i], ["purple", /パープル|purple/i], ["gold", /ゴールド|gold/i]];
  const COL_RE = /スターホワイト|ホワイト|ブラック|シルバー|グレイシャー|ナイトスカイ|ディープブルー|ブルー|コズミックオレンジ|オレンジ|レッド|バーガンディ|ピンク|グリーン|パープル|ゴールド|white|black|silver|glacier|blue|orange|burgundy|red|pink|green|purple|gold|(\d[\d,]{3,})/gi;
  const colKey = (w) => (COLS.find(([, r]) => r.test(w)) || [])[0];
  const DED = new WeakMap(), CSEL = new Map();
  function colorDeds(it) {
    if (DED.has(it)) return DED.get(it);
    const by = {}, seen = new Set(), hit = new Set(), multi = new Set();
    for (const [sid, p] of Object.entries(it.prices)) {
      // tiệm đăng mỗi màu 1 giá (p.c từ run.py): mức trừ = giá cao nhất − giá màu đó (0 = màu đó được đủ giá)
      const cs = Object.entries(p.c || {});
      if (cs.length >= 2) {
        multi.add(sid);
        for (const [k, v] of cs) { (by[sid] ||= {})[k] = Math.max(0, p.price - v); seen.add(k); if (p.price > v) hit.add(k); }
        continue;
      }
      const t = (p.note || "").replace(/色減額[:：]?/g, "").split(/\s*(?:店頭|郵送|△|※)/)[0];
      let pend = [];
      for (const m of t.matchAll(COL_RE)) {
        if (!m[1]) { const k = colKey(m[0]); if (k && !pend.includes(k)) pend.push(k); continue; }
        const amt = +m[1].replace(/,/g, "");
        if (pend.length && amt >= 1000 && amt <= 60000) for (const k of pend) { (by[sid] ||= {})[k] = amt; seen.add(k); hit.add(k); }
        pend = [];
      }
    }
    // chỉ hiện ô chọn màu khi có ít nhất 1 màu thật sự bị trừ ở 1 tiệm
    const r = { by, multi, cols: hit.size ? COLS.map(([k]) => k).filter((k) => seen.has(k)) : [] };
    DED.set(it, r);
    return r;
  }
  function colorPick(it, id, col, shops) {
    const { cols } = colorDeds(it), t = T();
    if (!cols.length) return "";
    const b = (k, label) => `<button type="button" class="${col === k ? "on" : ""}" data-col="${k}" data-id="${esc(id)}">${esc(label)}</button>`;
    let note = "";
    if (col) {  // 1 dòng tóm tắt thay cho nhãn lặp ở từng tiệm
      const ds = shops.map((x) => x[2]).filter((d) => d > 0), unk = shops.some((x) => x[2] < 0);
      const name = col === "_o" ? t.colOther : t.colNames[col] || col;
      note = ds.length ? t.colSumDed(name, yen(Math.min(...ds)), yen(Math.max(...ds))) : t.colSumNone(name);
      note = `<div class="cnote ${ds.length ? "" : "ok"}">${esc(note)}${unk ? " " + esc(t.colSumUnk) : ""}</div>`;
    }
    return `<div class="cpick"><span>${t.colPick}</span>${cols.map((k) => b(k, t.colNames[k] || k)).join("")}${b("_o", t.colOther)}</div>${note}`;
  }
  function boostTag(it) {
    const b = Object.entries(it.prices).filter(([, p]) => p.b).map(([s]) => SH[s]?.name || s);
    return b.length ? `<div class="boost">${esc(T().boostTag(b.join("・")))}</div>` : "";
  }
  function moversHtml(mv) {
    const t = T(), row = (i) => `<button class="mv-i" data-q="${esc(i.name)}"><span>${esc(i.name)}</span><b class="${i.mv > 0 ? "up" : "dn"}">${i.mv > 0 ? "▲" : "▼"}${Math.abs(i.mv).toLocaleString()}円</b><small>${yen(i.best)}</small></button>`;
    const col = (title, arr) => arr.length ? `<div class="mv-c"><h3>${title}</h3>${arr.slice(0, 3).map(row).join("")}</div>` : "";
    const h = col(t.upTitle, mv.up || []) + col(t.downTitle, mv.down || []);
    // 06/12: bản tin giá mỗi ngày (/tin/, /news/) chưa có link từ trang chủ → thêm, cho khách lý do quay lại mỗi ngày
    const daily = lang === "vi" ? "/tin/" : "/news/";
    const dl = `<p class="rk-more"><a href="${daily}" onclick="window.kpTrack?.('daily_open',{})">📰 ${lang === "vi" ? "Bản tin giá mỗi ngày: món tăng/giảm mạnh, giá các món hot →" : "毎日の買取価格まとめ：値上がり・値下がり・人気商品 →"}</a></p>`;
    return h ? `<div class="movers">${h}</div>${dl}<p class="rk-more"><a href="${lang === "vi" ? "/vi/xep-hang/" : "/ranking/"}">🏆 ${lang === "vi" ? "Xem bảng xếp hạng đầy đủ (tăng/giảm 7 ngày, giá cao nhất) →" : "ランキングをもっと見る（7日間の値上がり・値下がり、高価買取）→"}</a></p>` : "";
  }
  function card(it) {
    const t = T();
    const id = idOf(it); REG.set(id, it);
    // đã chọn màu → giá thực nhận = giá tiệm − mức trừ màu tiệm ghi; xếp lại theo giá thực nhận
    const { by, multi, cols } = colorDeds(it), col = cols.length ? CSEL.get(id) || "" : "";
    // d: số tiền trừ; -1 = tiệm có đăng giá theo màu nhưng không có màu này (chưa rõ) → tạm tính giá cao nhất của tiệm
    // tiệm có biến thể giá thấp hơn (p.min) mà không rõ màu nào → cũng "chưa rõ", không khẳng định "không trừ"
    const dOf = (s) => (by[s]?.[col] ?? (multi.has(s) || it.prices[s].min < it.prices[s].price ? -1 : 0));
    // chưa rõ giá màu này → xếp theo giá thấp nhất của tiệm (thận trọng), không đẩy lên đầu
    const net = ([s, p]) => { if (!col) return p.price; const d = dOf(s); return d < 0 ? Math.min(p.price, p.min || p.price) : p.price - d; };
    const shops = Object.entries(it.prices).map((e) => col ? [e[0], e[1], dOf(e[0])] : e).sort((a, b) => net(b) - net(a));
    const bestP = net(shops[0]), bestS = shops[0][0];
    const chg = it.chg && !col ? `<span class="chg ${it.chg > 0 ? "up" : "dn"}">${it.chg > 0 ? "▲" : "▼"}${Math.abs(it.chg).toLocaleString()}</span>` : "";
    const rows = shopRows(it, shops);
    const spread = col ? bestP - net(shops[shops.length - 1]) : it.spread;
    const diff = it.n_shops > 1 && spread > 0 ? `<div class="diff">${t.diff(yen(spread))}</div>` : "";
    const br = it._f?.brand !== "Khác" ? it._f?.brand : "";
    const tag = [br && !(it._f?.series || "").startsWith(br.split(" ")[0]) ? br : "", it._f?.series && FL(it._f.series), it._f?.cap].filter(Boolean).join(" · ");
    const fav = mine.watch[id] ? "on" : "";
    // B · "quyết định nhanh": bán ở đâu, được bao nhiêu, giá đang cao hay thấp → top 3 → nút mở tiệm; phần còn lại thu gọn
    const lnk = (sid, p) => (SH[sid]?.list ? lstUrl(p, it) : p.url);
    const pv = ([sid, p, d]) => (col && d < 0 && p.min && p.min < p.price ? man(p.min) + "〜" : man(p.price - (d > 0 ? d : 0)));
    const pods = shops.slice(0, 3).map((e, i) => {
      const [sid, p, d] = e, lst = SH[sid]?.list;
      return `<a class="sh pod ${i === 0 ? "first" : ""}" href="${esc(lnk(sid, p))}" target="_blank" rel="noopener nofollow"${lst ? ` data-copy="${esc(p.n || it.name)}"` : ""}>`
        + `<span class="rk">#${i + 1}</span><span class="sn"><b>${SH[sid]?.name || sid}</b></span><span class="pa">${pv(e)}</span>${closedTag(sid)}`
        + `${d > 0 ? `<span class="nt cd">−${(d / 1000).toLocaleString()}k ${t.colShort}</span>` : d < 0 ? `<span class="nt">${t.colUnkShort}</span>` : ""}</a>`;
    }).join("");
    const rest = shops.slice(3);
    const restLine = rest.length ? t.restN(rest.length, man(net(rest[rest.length - 1])), man(net(rest[0]))) : "";
    const vsA = it.msrp && /^iPhone (18|Duo)\b/.test(it.key) ? bestP - it.msrp : null;
    const pills = [col ? "" : trend(it), vsA != null ? `<span class="trend ${vsA >= 0 ? "up" : "dn"}" title="${esc(t.msrpTip)}">🍎 Apple ${vsA >= 0 ? "+" : "−"}${yen(Math.abs(vsA))}</span>` : "", chg].filter(Boolean).join("");
    const bp = shops[0][1];
    const quickShop = compactCards.matches && st.q && st.q === landQ && it.cat === "phone" && it.key === "iPhone 18 Pro Max 256GB" && view.length === 1;
    const checked = bp.ts || idx.updated;
    const checkedLabel = lang === "vi" ? `Cập nhật ${checked} JST` : `${checked} JST 更新`;
    const colorNote = !col && bp.min && bp.min < bp.price ? ` · ${t.colorFrom} ${yen(bp.min)}` : "";
    const ctaLabel = quickShop ? (lang === "vi" ? "Xem giá tại " : "価格を確認：") : t.ctaOpen;
    const shopCta = `<a class="sbest cta" href="${esc(lnk(bestS, bp))}" target="_blank" rel="noopener nofollow"${SH[bestS]?.list ? ` data-copy="${esc(bp.n || it.name)}"` : ""}><span>${ctaLabel}<b>${esc(SH[bestS]?.name || bestS)}</b></span><span aria-hidden="true">↗</span></a>`;
    return `<article class="card bcard">
      <div class="c-top">${it.img ? `<img class="c-img" src="${esc(it.img)}" alt="" width="64" height="66" loading="lazy" decoding="async">` : ""}<div><div class="c-name">${esc(it.name)}</div><div class="c-sub">${ICON[it.cat] || ""} ${esc(tag || t.cats[it.cat] || "")}・${t.shopsN(it.n_shops)}</div></div><div class="c-act"><button class="shr" data-id="${esc(id)}" aria-label="${esc(t.share)}" title="${esc(t.share)}"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7"/><path d="M12 3v12"/><path d="m7 8 5-5 5 5"/></svg></button><button class="fav ${fav}" data-id="${esc(id)}" aria-label="${esc(t.watch)}" title="${esc(t.watch)}">${fav ? "♥" : "♡"}</button></div></div>
      <div class="bhero"><div class="bh-l"><div class="bh-lab">${it.n_shops > 1 ? t.sellAt(SH[bestS]?.name || "") : SH[bestS]?.name || ""}${col ? ` · ${esc(col === "_o" ? t.colOther : t.colNames[col] || col)}` : ""}</div>
        <div class="bh-p">${bestP.toLocaleString("ja-JP")}<small>円</small></div></div>${spark(it)}${col ? "" : gauge(it)}</div>
      ${quickShop ? `<div class="quick-shop"><small>${lang === "vi" ? "Máy mới, chưa mở hộp" : "新品・未開封"}${colorNote}${checked ? ` · ${esc(checkedLabel)}` : ""}</small>${shopCta}</div>` : ""}
      ${pills ? `<div class="bh-pills">${pills}</div>` : ""}
      ${colorPick(it, id, col, shops)}
      ${shops.length > 1 ? `<div class="pods">${pods}</div>` : ""}
      ${rest.length ? `<div class="shops clip">${shopRows(it, shops)}</div><button class="shmore" type="button">${restLine} ▾</button>` : ""}
      ${quickShop ? "" : shopCta}
      ${affBox(it.cat, it.key)}
      ${openLine(it, shops, bestS, lnk, pv)}
      ${REF[bestS] ? `<div class="ref-line">${esc(refText(bestS))}</div>` : ""}${boostTag(it)}
      <div class="b-acts"><button class="chb" type="button" data-id="${esc(id)}">📈 ${lang === "vi" ? "Biểu đồ giá" : "価格推移グラフ"}</button><button class="bell ${mine.watch[id]?.target ? "on" : ""}" type="button" data-id="${esc(id)}" title="${esc(t.bellTip)}">${mine.watch[id]?.target ? "🔔 " + yen(mine.watch[id].target) : t.bellBtn}</button></div><div class="chbox" hidden></div>
      ${cardBox(it) || buyBox(it)}
      <div class="calc-row"><label class="calc">${t.calc} <input type="number" inputmode="numeric" placeholder="${Math.round(it.best * 0.9).toLocaleString()}" data-best="${it.best}"> 円 → ${t.profit} <b class="pf">—</b></label><button class="stk ${mine.stock[id] ? "on" : ""}" data-id="${esc(id)}">${mine.stock[id] ? t.inStock : t.addStock}</button></div>
    </article>`;
  }
  // C · danh sách gọn (điện thoại): 1 dòng / máy, chạm để mở thẻ B ngay bên dưới
  const compactCards = matchMedia("(max-width:700px)");
  const productCards = (items, openFirst = false) => items.map((it, i) => compactCards.matches ? crow(it, openFirst && i === 0) : card(it)).join("");

  function crow(it, open) {
    const id = idOf(it); REG.set(id, it);
    const shop = SH[it.best_shop]?.name || "";
    return `<div class="crow ${open ? "open" : ""}" data-id="${esc(id)}"><button class="crow-h" type="button" data-id="${esc(id)}" aria-expanded="${!!open}">
      <span class="cr-info">${it.img ? `<img class="cr-img" src="${esc(it.img)}" alt="" width="30" height="30" loading="lazy" decoding="async">` : ""}<span class="cr-txt"><span class="cr-n">${esc(it.name)}</span>
      <span class="cr-s">${esc([shop, T().shopsN(it.n_shops)].filter(Boolean).join(" · "))}</span></span></span>
      <span class="cr-p">${yen(it.best)}${it.chg ? `<small class="${it.chg > 0 ? "up" : "dn"}">${dYen(it.chg)}</small>` : ""}</span><span class="cr-chevron" aria-hidden="true">▾</span></button>
      <div class="crow-b">${open ? card(it) : ""}</div></div>`;
  }
  function tableHead() {
    const t = T();
    return `<div class="tbl"><div class="tr th"><span>${t.colName}</span><span>${t.colBest}</span><span>${t.colShop}</span><span>${t.col2nd}</span><span>${t.colGap}</span></div>`;
  }
  function trow(it) {
    const shops = Object.entries(it.prices).sort((a, b) => b[1].price - a[1].price);
    const [s1, p1] = shops[0], s2 = shops[1];
    const chg = it.chg ? `<i class="${it.chg > 0 ? "up" : "dn"}">${it.chg > 0 ? "▲" : "▼"}${Math.abs(it.chg).toLocaleString()}</i>` : "";
    const shopCount = shops.length > 1
      ? `<button class="tmore" type="button" aria-expanded="false">${T().allShops(shops.length)} <span aria-hidden="true">▾</span></button>`
      : `<small>${T().shopsN(it.n_shops)}</small>`;
    return `<div class="tr"><div class="tn">${esc(it.name)}${shopCount}</div>
      <span class="tb">${yen(it.best)} ${chg}</span><span>${shopLink(s1, p1, it)}</span>
      <span class="t2">${s2 ? `${yen(s2[1].price)}<small>${SH[s2[0]]?.name || ""}</small>` : "—"}</span>
      <span class="tg">${it.spread ? yen(it.spread) : "—"}</span>
      ${shops.length > 1 ? `<div class="tx shops">${shopRows(it, shops)}</div>` : ""}</div>`;
  }

  // ================= filtering with facet counts
  let base = [], view = [], shown = 0;
  const PAGE = 48;
  function passes(it, skip) {
    const f = st.f, [lo, hi] = PRICE[st.price];
    if (st.multi && it.n_shops < 2) return false;
    if (st.gap && it.spread < 3000) return false;
    if (it.best < lo || it.best >= hi) return false;
    if (skip !== "cat" && f.cat.size && !f.cat.has(it.cat)) return false;
    if (skip !== "brand" && f.brand.size && !f.brand.has(it._f.brand)) return false;
    if (skip !== "series" && f.series.size && !f.series.has(it._f.series)) return false;
    if (skip !== "cap" && f.cap.size && !f.cap.has(it._f.cap)) return false;
    if (skip !== "shop" && f.shop.size && !Object.keys(it.prices).some((s) => f.shop.has(s))) return false;
    return true;
  }
  function counts(key, getter) {
    const m = new Map();
    for (const it of base) {
      if (!passes(it, key)) continue;
      for (const v of [].concat(getter(it))) if (v) m.set(v, (m.get(v) || 0) + 1);
    }
    return m;
  }
  function facetBlock(key, title, map, { sort, limit = 10, labels } = {}) {
    if (!map.size || (map.size === 1 && !st.f[key].size)) return "";
    let entries = [...map.entries()];
    entries.sort(sort ? (a, b) => sort(a[0], b[0]) : (a, b) => b[1] - a[1]);
    for (const v of st.f[key]) if (!map.has(v)) entries.unshift([v, 0]);
    const open = st._open?.[key];
    if (entries.length <= limit + 2) limit = entries.length;  // chỉ ẩn khi dư ≥3 lựa chọn, tránh "Xem thêm 1"
    const rows = entries.map(([v, n], i) => `<label class="fo ${i >= limit && !open ? "hid" : ""}"><input type="checkbox" data-k="${key}" value="${esc(v)}" ${st.f[key].has(v) ? "checked" : ""}><span>${esc(labels ? labels(v) : v)}</span><em>${n}</em></label>`).join("");
    const more = entries.length > limit ? `<button class="fmore" data-k="${key}">${open ? T().less : T().moreN(entries.length - limit)}</button>` : "";
    return `<div class="fg" data-fk="${key}"><div class="fg-t">${title}</div>${rows}${more}</div>`;
  }
  // giá trị bộ lọc trong facets.js là tiếng Việt (dùng làm khoá) → khi xem tiếng Nhật thì dịch để không lẫn tiếng Việt
  const FL_JA = { "Khác": "その他", "Tay cầm": "コントローラー", "Switch 2 (bộ kèm game)": "Switch 2（ソフト同梱）", "Nintendo (khác)": "Nintendo（その他）", "PlayStation (đời cũ)": "PlayStation（旧機種）" };
  const FL = (v) => (lang === "ja" ? FL_JA[v] || v : v === "Khác" ? T().otherB : v);
  const PIN = ["iPad", "Nintendo Switch 2", "PlayStation 5", "Pokémon", "iPhone"];  // hãng hay tìm nhất lên đầu (cuối mảng = ưu tiên cao nhất)
  function renderFacets() {
    const t = T();
    let h = "";
    if (st.q) h += facetBlock("cat", t.fCat, counts("cat", (i) => i.cat), { labels: (c) => `${ICON[c] || ""} ${t.cats[c] || c}` });
    h += facetBlock("brand", t.fBrand, counts("brand", (i) => i._f.brand), { labels: FL, sort: (a, b) => (a === "Khác") - (b === "Khác") || PIN.indexOf(b) - PIN.indexOf(a) || (cnt.brand.get(b) || 0) - (cnt.brand.get(a) || 0) });
    const sc = counts("series", (i) => i._f.series);
    h += facetBlock("series", t.fSeries, sc, { labels: FL, sort: st.f.brand.size ? FACETS.seriesSort : (a, b) => (sc.get(b) || 0) - (sc.get(a) || 0), limit: 12 });
    h += facetBlock("cap", t.fCap, counts("cap", (i) => i._f.cap), { sort: FACETS.capSort });
    h += facetBlock("shop", t.fShop, counts("shop", (i) => Object.keys(i.prices)), { labels: (s) => SH[s]?.name || s, limit: 12 });
    h += `<div class="fg" data-fk="price"><div class="fg-t">${t.fPrice}</div>${t.price.map((p, i) => `<label class="fo"><input type="radio" name="pr" data-p="${i}" ${st.price === i ? "checked" : ""}><span>${p}</span></label>`).join("")}</div>`;
    h += `<div class="fg" data-fk="more"><div class="fg-t">${t.fMore}</div>
      <label class="fo"><input type="checkbox" id="multi" ${st.multi ? "checked" : ""}><span>${t.fMulti}</span></label>
      <label class="fo"><input type="checkbox" id="gap" ${st.gap ? "checked" : ""}><span>${t.fGap}</span></label></div>`;
    const side = $("#side"), keep = side.scrollTop;  // giữ vị trí cuộn của bộ lọc khi tick → không bị nhảy lên đầu
    $("#facets").innerHTML = h;
    side.scrollTop = keep;
  }
  let cnt = { brand: new Map() };
  function renderActive() {
    const t = T(), chipsA = [];
    const lab = { cat: (c) => t.cats[c], shop: (s) => SH[s]?.name || s };
    for (const k of ["cat", "brand", "series", "cap", "shop"]) for (const v of st.f[k]) chipsA.push(`<button class="ac" data-k="${k}" data-v="${esc(v)}">${esc(lab[k] ? lab[k](v) : v)} ✕</button>`);
    if (st.price) chipsA.push(`<button class="ac" data-k="price">${t.price[st.price]} ✕</button>`);
    if (st.multi) chipsA.push(`<button class="ac" data-k="multi">${t.fMulti} ✕</button>`);
    if (st.gap) chipsA.push(`<button class="ac" data-k="gap">${t.fGap} ✕</button>`);
    $("#active").innerHTML = chipsA.length ? chipsA.join("") + `<button class="ac clr" data-k="all">${t.reset}</button>` : "";
    $("#fCount").textContent = chipsA.length ? `(${chipsA.length})` : "";
  }
  const SLIDERS = `<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M2 4h7M13 4h1M2 12h1M7 12h7"/><circle cx="11" cy="4" r="2"/><circle cx="5" cy="12" r="2"/></svg>`;
  function renderQuick() {
    // điện thoại: dãy nút theo LOẠI bộ lọc (kiểu Amazon/Rakuten) — bấm nút nào mở đúng bộ lọc đó
    const t = T(), n = st.price + st.multi + st.gap + Object.values(st.f).reduce((a, x) => a + x.size, 0);
    const q = [`<button class="qc qf ${n ? "has" : ""}" data-open="all">${SLIDERS}<span>${t.filterShort}</span>${n ? `<b>${n}</b>` : ""}</button>`];
    const lab = (k, set) => { const v = [...set]; return v.length ? (v.length === 1 ? FL(v[0]) : `${v[0]} +${v.length - 1}`) : ""; };
    const chip = (key, name, has) => { const v = has || ""; return `<button class="qc dd ${v ? "on" : ""}" data-open="${key}">${esc(v || name)}<i>▾</i></button>`; };
    q.push(chip("price", t.qPrice, st.price ? t.price[st.price] : ""));
    q.push(`<button class="qc tg ${st.multi ? "on" : ""}" data-k="multi" ${st.multi ? "" : 'data-add="1"'}>${st.multi ? "✓ " : ""}${t.qMulti}</button>`);
    if (st.f.shop.size) q.push(chip("shop", t.fShop, lab("shop", new Set([...st.f.shop].map((x) => SH[x]?.name || x)))));
    $("#quick").innerHTML = q.join("");
    renderDrill();
  }
  // điện thoại: chọn theo bậc Hãng → Dòng máy → Dung lượng ngay trên 1 hàng chip (kiểu kakaku/Mercari), không phải mở bảng lọc
  function renderDrill() {
    const t = T(), steps = [["brand", t.qBrand, (i) => i._f.brand], ["series", t.qSeries, (i) => i._f.series], ["cap", t.qCap, (i) => i._f.cap]];
    const crumbs = [];
    let next = null;
    for (const [k, name, get] of steps) {
      if (st.f[k].size) { const v = [...st.f[k]]; crumbs.push(`<button class="dc" data-k="${k}">${esc(v.length > 1 ? `${v[0]} +${v.length - 1}` : FL(v[0]))}<i>✕</i></button>`); continue; }
      const m = counts(k, get);
      if (m.size > 1) { next = [k, name, m]; break; }
    }
    let opts = "";
    if (next) {
      const [k, name, m] = next;
      const sort = k === "cap" ? FACETS.capSort : k === "series" && st.f.brand.size ? FACETS.seriesSort
        : k === "brand" ? (a, b) => (a === "Khác") - (b === "Khác") || PIN.indexOf(b) - PIN.indexOf(a) || m.get(b) - m.get(a) : (a, b) => m.get(b) - m.get(a);
      const vals = [...m.keys()].sort(sort);
      opts = `<span class="dl">${esc(t.drPick(name))}</span>` + vals.map((v) => `<button class="do" data-k="${k}" data-v="${esc(v)}">${esc(FL(v))}<em>${m.get(v)}</em></button>`).join("");
    }
    const el = $("#drill");
    el.innerHTML = (crumbs.length ? `<div class="dcr">${crumbs.join('<span class="dsep">›</span>')}</div>` : "") + (opts ? `<div class="dop">${opts}</div>` : "");
    el.hidden = !el.innerHTML;
  }
  function sortItems(items) {
    const f = { new: (a, b) => (b.first || "").localeCompare(a.first || "") || ((b._f.rec || 0) - (a._f.rec || 0)) || (b.best - a.best),
      rec: (a, b) => (b.n_shops - a.n_shops) || (b.spread - a.spread) || (b.best - a.best), best: (a, b) => b.best - a.best,
      spread: (a, b) => b.spread - a.spread, up: (a, b) => (b.chg || 0) - (a.chg || 0), down: (a, b) => (a.chg || 0) - (b.chg || 0),
      name: (a, b) => a.name.localeCompare(b.name, "ja") }[st.sort];
    return items.sort(f);
  }
  function paint(reset) {
    const layout = preferredLayout ?? (desktopResults.matches && !document.body.classList.contains("landq") ? "table" : "card");
    const tbl = layout === "table";
    if (reset) {
      for (const button of document.querySelectorAll("#vtog button")) {
        const selected = button.dataset.v === layout;
        button.classList.toggle("on", selected);
        button.setAttribute("aria-pressed", selected);
      }
      shown = 0;
      $("#list").innerHTML = tbl ? tableHead() + "</div>" : "";
      $("#list").className = tbl ? "" : "list";
    }
    const slice = view.slice(shown, shown + PAGE);
    const target = tbl ? $("#list .tbl") : $("#list");
    // 26/12: vào từ link (≤4 kết quả) → mở sẵn thẻ đầu để thấy ngay giá từng tiệm (58% người vào từ link rời trang không bấm gì)
    const autoOpen = reset && !!st.q && (view.length === 1 || document.body.classList.contains("landq"));
    target.insertAdjacentHTML("beforeend", tbl ? slice.map(trow).join("") : productCards(slice, autoOpen));
    shown += slice.length;
    $("#more").hidden = shown >= view.length;
    $("#empty").hidden = view.length > 0;
  }
  function refresh() {
    cnt.brand = counts("brand", (i) => i._f.brand);
    view = sortItems(base.filter((i) => passes(i)));
    $("#hint").textContent = $("#mhint").textContent = st.q ? T().hintQ(st.q, view.length.toLocaleString()) : T().hintCat(T().cats[st.cat], view.length.toLocaleString(), CATS[st.cat]?.multi?.toLocaleString() || 0);
    // 16/12: link hay vào nhất (?q=iPhone 18 Pro Max, Duo) ra đủ 4 dung lượng → trước chỉ ≤3 nên không vào chế độ trả lời, thẻ giá thấp, không đo price_seen
    const landing = !!st.q && st.q === landQ && view.length > 0 && view.length <= 4;
    document.body.classList.toggle("landq", landing);
    renderFacets(); renderActive(); renderQuick(); paint(true);
    const source = $("#st29-source");
    source.hidden = base.length > 0 || !/^st[-\s]?29[-\s]?001$/i.test(st.q.normalize("NFKC"));
    if (!source.hidden) source.textContent = lang === "vi"
      ? "Dragon Star · Xem giá bản thường và bản parallel ↗"
      : "ドラゴンスターで通常版・パラレル版の買取価格を見る ↗";
    // 11/12: người tìm "30" (box 30th) dừng ở trang chủ → link sang trang so giá box (注目BOX 30th/151, điều kiện シュリンク)
    let bg = $("#boxGuide");
    const showBg = !!st.q && view.slice(0, 5).some((i) => (i.key || "").startsWith("box:"));
    if (showBg && !bg) {
      bg = document.createElement("p");
      bg.id = "boxGuide";
      bg.className = "small";
      bg.innerHTML = `<a href="/guide/pokeca-box-kaitori/">🃏 ${lang === "vi" ? "So giá box Pokémon (30th, 151) và điều kiện màng co →" : "注目BOX（30th・151）とシュリンク条件の比較 →"}</a>`;
      bg.querySelector("a").addEventListener("click", () => window.kpTrack?.("box_guide", { item: st.q }));
      $("#list").before(bg);
    }
    if (bg) bg.hidden = !showBg;
    if (st.q && st.q === landQ && view.length && view.length <= 3) noteSeen(view[0]);
    if (landItem && !viewedLandItem && view.length === 1 && idOf(view[0]) === landItem) {
      viewedLandItem = true;
      markViewed(view[0]);
    }
    // 07/11/2026: vào từ link (?q= trong bình luận FB) → chỉ hiện câu trả lời (thẻ giá), ẩn thanh lọc/sắp xếp; đo lúc thẻ giá lọt vào màn hình
    if (landing && !priceSeen && "IntersectionObserver" in window) {
      const el = $("#list").firstElementChild;
      if (el) {
        priceSeen = true;
        const io = new IntersectionObserver((es) => {
          if (es.some((x) => x.isIntersecting)) { io.disconnect(); window.kpTrack?.("price_seen", { value: (Math.round(performance.now() / 100) / 10) + "s" }); }
        });
        io.observe(el);
      }
    }
    if (document.body.classList.contains("side-open")) updApply();
  }
  let renderVersion = 0;
  async function render() {
    const version = ++renderVersion;
    if (st.q !== landQ) landItem = "";
    if (!st.q || st.q !== landQ) document.body.classList.remove("landq");
    // 12/11: gõ tên nhóm hàng chung chung tiếng Việt ("thẻ", "thẻ bài", "máy game") không ra món nào → mở thẳng nhóm hàng
    if (st.q) {
      const g = st.q.normalize("NFC").toLowerCase().replace(/\s/g, "");
      const vc = { "thẻ": "card", "thẻbài": "card", "thẻpokemon": "card", "thẻpokémon": "card", "pokemon": "card", "pokémon": "card", "hộpthẻ": "card", "boxpokemon": "card", "máygame": "game", "mayga": "game", "maygame": "game" }[g];
      if (vc && CATS[vc]) { window.kpTrack?.("search_cat", { search_term: st.q, value: vc }); st.q = ""; st.cat = vc; st.view = "cat"; }
    }
    const listMode = st.view === "cat" || !!st.q;
    $("#home").hidden = st.view !== "home" || !!st.q;
    $("#catview").hidden = !listMode;
    $("#deals").hidden = st.view !== "deals" || !!st.q;
    $("#profit").hidden = st.view !== "profit" || !!st.q;
    $("#mine").hidden = st.view !== "mine" || !!st.q;
    const ttl = st.q ? `「${st.q}」` : st.view === "cat" ? (lang === "ja" ? CAT_JA[st.cat] : T().cats[st.cat]) : "";
    document.title = ttl ? `${ttl} ${lang === "ja" ? "買取価格比較｜買取プライス" : "– so sánh giá thu mua｜Kaitori Price"}` : (lang === "ja" ? TITLE0 : "Kaitori Price｜So sánh giá thu mua iPhone, máy game, thẻ Pokémon ở Nhật");
    chips(); renderRecent();
    renderToday();
    // thống kê: 1 page_view mỗi lần đổi màn hình, gửi SAU khi URL đã cập nhật
    const pv = (query) => { const url = appUrl(query); history.replaceState(null, "", url); if (url !== lastPv) { lastPv = url; window.kpPage?.(); } };
    if (st.view === "deals" && !st.q) { pv("?v=deals"); return renderDeals(); }
    if (st.view === "profit" && !st.q) { pv("?v=profit"); return renderProfit(); }
    if (st.view === "mine" && !st.q) { pv("?v=mine"); return renderMine(); }
    if (st.view === "home" && !st.q) { refreshMineBadge(); renderPfTeaser(); }
    if (!listMode) { pv(); return; }
    const itemParam = landItem ? `&item=${encodeURIComponent(landItem)}&lang=${lang}` : "";
    pv(st.q ? "?q=" + encodeURIComponent(st.q) + itemParam : "?c=" + st.cat);
    $("#hint").textContent = "…";
    if (!landItem && st.q && /^\d{8,14}$/.test(st.q.trim())) {
      if (await openByJan(st.q.trim(), "typed", version) || version !== renderVersion) return;
    }
    let results;
    if (landItem) {
      const item = landItem, cat = item.split("|", 1)[0];
      const [items] = await Promise.all([loadCat(cat), loadHist(cat)]);
      results = items.filter((it) => idOf(it) === item);
    } else if (CATS.card && /^(?:ワンピ(?:ース)?|one\s*piece)$/i.test(st.q.normalize("NFKC"))) {
      const [items] = await Promise.all([loadCat("card"), loadHist("card")]);
      results = items.filter((i) => i._f.brand === "ONE PIECE");
    } else if (st.q) {
      // từ lóng hay gõ trong nhóm FB: "18 prm" / "18pm" = 18 Pro Max, "ip18" = iPhone 18, gõ thiếu "iphon"
      // 12/12: dán nguyên tên hộp "ポケモンカードゲームMEGA 拡張パック「インフェルノX」ボックス" không ra (tên trên web chỉ là "インフェルノX") → lấy phần trong 「」
      const nq = (s) => s.replace(/^(?:ポケモンカードゲーム|ポケモンカード|ポケカ)?(?:mega)?(?:強化)?(?:拡張パック|ハイクラスパック)「([^」]+)」?(?:ボックス|box)?$/, "$1").replace(/(?:mark|mk)([2-5])(?!\d)/g, (_, d) => "mark" + ["", "", "ii", "iii", "iv", "v"][d]).replace(/prm|pro?max/g, "promax").replace(/(\d)pm(?=\d|$)/g, "$1promax")
        .replace(/^ip(?=\d)/, "iphone").replace(/iphon(?!e)/g, "iphone").replace(/iphone[a-z](?=1\d)/g, "iphone")  /* 08/12: "iphoned18" gõ lọt phím */.replace(/dou|duoo/g, "duo")
        // 07/11: tìm tiếng Nhật kiểu "ポケモン セット 9個", "ポケモン 箱" không ra (tên hộp trên web không có chữ ポケモン)
        .replace(/^(ポケモンカードゲーム|ポケモンカード|ポケモン|ポケカ)(?:mega)?(?=.)/, "")  /* 29/12: "ポケモンカードゲームmega 30th celebration カードセット 9種セット" không ra (còn sót "ゲーム") */.replace(/セット9個?|9個?セット/g, "9種セット").replace(/箱/g, "box")
        // 23/11: "ちぇき" (gõ hiragana) không ra; tên trên web là チェキ
        .replace(/ちぇき/g, "チェキ")
        // 14/12: "ワンピ", "ヒロインズ", "ワンピースマガジン" không ra (tên trên web là ONE PIECE / Heroines / magazine)
        .replace(/ワンピース|ワンピ/g, "onepiece").replace(/ヒロインズ?/g, "heroines").replace(/マガジン/g, "magazine")
        // 25/11: bộ gõ Telex lọt dấu khi gõ "powershot" ("poư", "poơers"); "psv1" = PowerShot V1
        .replace(/oơ/g, "ow").replace(/ơ/g, "ow").replace(/ư/g, "w").replace(/^ps(?=v\d)/, "powershot")
        // 30/11: "ベブレド" (gõ tắt) không ra; tên trên web là ベイブレード
        .replace(/ベ[イー]?ブレ[ーイ]?ド|beyblade|ベイブ(?!レ)/g, "ベイブレード")
        // 01/12: "nin2" (Nintendo Switch 2 gõ tắt) không ra; cũng "ns2", "nsw2", "sw2", "スイッチ2"
        .replace(/^(?:nin(?:tendo)?|nsw?|sw|スイッチ)2(?!\d)/, "switch2");
      // 31/12: "playstation 5 デジタル・エディション 日本語専用" không ra (tên tiệm ghi プレイステーション5) → đưa cả 2 phía về "playstation"
      const PSN = (x) => x.replace(/プレイステーション|プレステ/g, "playstation");
      const q0 = st.q.normalize("NFKC").toLowerCase().replace(/プレイステーション|プレステ/g, "playstation");
      const q = nq(q0.replace(/\s/g, ""));
      // 15/11: "ipad pro m4" không ra vì tên là "iPad Pro 13インチ M4…" → cả cụm không thấy thì tìm theo từng từ (đủ mọi từ)
      // 22/11: "galaxy a25 ymobile" không ra (tên máy không ghi nhà mạng) → bỏ từ nhà mạng khi tìm theo từng từ
      const CARR = /^(y!?mobile|ワイモバイル|ワイモバ|docomo|ドコモ|softbank|ソフトバンク|sb|au|rakuten|楽天|楽天モバイル|uqmobile|uq|simフリー|simfree|sim|apple|アップル)$/;  // 28/11: "apple iphone air 256gb" không ra (tên không có chữ apple)
      const toks0 = q0.split(/\s+/).filter(Boolean).map(nq).filter(Boolean);
      // 23/11: "sx740 シルバー" / "sx740シルバー" không ra (tiệm ghi 1 dòng không màu) → bỏ từ màu khi tìm theo từng từ
      const COLOR = "シルバー|ブラック|ホワイト|ゴールド|ブルー|ピンク|グレー|レッド|グリーン|silver|black|white|gold|blue|pink|gray|grey|red|green|bạc|đen|trắng|vàng|xanh|hồng|đỏ|tím|mận";
      const COL1 = new RegExp("^(" + COLOR + ")$"), COLEND = new RegExp("(.)(" + COLOR + ")$");
      const drop = (t) => CARR.test(t) || COL1.test(t);
      const toks1 = toks0.map((t) => t.replace(COLEND, "$1"));
      const toks = toks1.some((t) => !drop(t)) ? toks1.filter((t) => !drop(t)) : toks0;
      const hit = (s, any) => any ? toks.every((t) => s.includes(t)) : s.includes(q);
      // tìm trước trong mục lục nhỏ → chỉ tải những nhóm có kết quả
      sidx ||= await fetch("data/search.json" + bust).then((r) => r.json()).catch(() => null);
      if (version !== renderVersion) return;
      const sn = sidx ? sidx.map(([c, n]) => [c, PSN(n.toLowerCase().replace(/\s/g, ""))]) : null;
      const byTok = !!sn && (toks.length > 1 || toks0.length > 1 || toks[0] !== q) && !sn.some(([, n]) => hit(n, false));
      const cats = sn ? [...new Set(sn.filter(([, n]) => hit(n, byTok)).map(([c]) => c))] : Object.keys(CATS);
      const use = (cats.length ? cats : Object.keys(CATS)).filter((c) => CATS[c]);
      // tìm trong ≤ 2 nhóm (vd link ?q=iPhone từ Facebook): tải luôn lịch sử để có biểu đồ + nhãn xu hướng
      const [all] = await Promise.all([Promise.all(use.map(loadCat)).then((a) => a.flat()), use.length <= 2 ? Promise.all(use.map(loadHist)) : null]);
      // 09/12: "bee-s-kb6pa" (mã bộ Switch 2 + Mario Kart) không ra: mã máy chỉ có trong tên dòng của tiệm (p.n) → tìm cả mã trong đó
      const codes = (i) => Object.values(i.prices || {}).flatMap((p) => {
        const listingCodes = (p?.n || "").match(/[A-Z]{2,}[A-Z\d]*-[A-Z\d-]{3,}/g) || [];
        // Mã Xiaomi nằm trong ghi chú 型番. Chỉ lấy mã đầy đủ vì ghi chú có thể bị cắt.
        const modelNote = (p?.note || "").split(/型番\s*[:：]/)[1] || "";
        const xiaomiCodes = modelNote.match(/\bMZB[A-Z\d]{4}JP\b/gi) || [];
        return [...listingCodes, ...xiaomiCodes];
      });
      results = all.filter((i) => hit(PSN((i.name + i.key + (i._f.series || "") + "|" + codes(i).join("|")).toLowerCase().replace(/\s/g, "")), byTok));
    } else {
      [results] = await Promise.all([loadCat(st.cat), loadHist(st.cat)]);
    }
    if (version !== renderVersion) return;
    base = results;
    refresh();
    return view.length;
  }
  let lastPv = null, sidx = null, landQ = "", landItem = "", viewedLandItem = false, priceSeen = false;
  function clearFilters() { for (const k in st.f) st.f[k].clear(); st.price = 0; st.multi = st.gap = false; }

  // ================= Của tôi
  function updMineBadge(n) {
    const total = Object.keys(mine.watch).length + Object.keys(mine.stock).length;
    document.querySelectorAll(".mine-n").forEach((b) => { b.textContent = n ? n : ""; b.hidden = !n; });
    document.querySelectorAll("[data-v=mine]").forEach((b) => b.classList.toggle("has", total > 0));
  }
  async function refreshMineBadge() {
    if (!Object.keys(mine.watch).length) { updMineBadge(0); return; }
    const m = await mineItems().catch(() => null);
    if (m && todayOn()) updMineBadge(changedWatch(m).length);
  }
  // kho hàng: giá ở các tiệm còn lại + lời/lỗ nếu bán ở đó (gập lại, bấm mới mở)
  function stockShops(it, s) {
    const sh = Object.entries(it.prices).filter(([, p]) => p && p.price).sort((a, b) => b[1].price - a[1].price);
    if (sh.length < 2) return "";
    const q = s.qty || 1;
    const rows = sh.map(([sid, p]) => {
      const pf = (p.price - s.buy) * q, lst = SH[sid]?.list;
      return `<a class="ssh" href="${esc(lst ? lstUrl(p, it) : p.url || "#")}" target="_blank" rel="noopener nofollow"><span>${esc(SH[sid]?.name || sid)}</span><span class="p">${yen(p.price)}</span><b class="${pf >= 0 ? "up" : "dn"}">${pf >= 0 ? "+" : ""}${pf.toLocaleString()}</b></a>`;
    }).join("");
    return `<details class="sshops"><summary>${T().allShops(sh.length)}</summary>${rows}</details>`;
  }
  async function renderMine() {
    const t = T(), m = await mineItems();
    const stock = Object.entries(mine.stock).map(([id, s]) => ({ id, s, it: m.get(id) }));
    let sum = 0, cnt = 0;
    const rows = stock.map(({ id, s, it }) => {
      if (!it) return `<div class="srow gone"><div class="sn">${esc(s.name)}</div><div class="sm">${t.noPrice}</div><button class="sdel" data-id="${esc(id)}" aria-label="delete">✕</button></div>`;
      const p = it.prices[it.best_shop] || {}, per = it.best - s.buy, tot = per * (s.qty || 1);
      sum += tot; cnt += s.qty || 1;
      const chg = it.chg ? `<span class="chg ${it.chg > 0 ? "up" : "dn"}">${it.chg > 0 ? "▲" : "▼"}${Math.abs(it.chg).toLocaleString()}</span>` : "";
      return `<div class="srow"><div class="sn">${esc(it.name)}</div>
        <div class="sm">${t.boughtAt} ${yen(s.buy)} · ${t.qty} <input class="sq-in" type="number" min="1" inputmode="numeric" value="${s.qty || 1}" data-id="${esc(id)}"></div>
        <a class="sbest" href="${esc(p.url || "#")}" target="_blank" rel="noopener nofollow"><span>${t.sellNow} <b>${SH[it.best_shop]?.name || ""}</b></span><span class="p">${yen(it.best)} ${chg}</span></a>
        <div class="spf ${tot >= 0 ? "up" : "dn"}">${t.profit} ${tot >= 0 ? "+" : ""}${tot.toLocaleString()}円${(s.qty || 1) > 1 ? ` <small>(${per >= 0 ? "+" : ""}${per.toLocaleString()}円 × ${s.qty})</small>` : ""}</div>
        ${stockShops(it, s)}
        <button class="sdel" data-id="${esc(id)}" aria-label="delete">✕</button></div>`;
    }).join("");
    const watch = Object.entries(mine.watch).map(([id, w]) => ({ id, w, it: m.get(id) }));
    const wcards = productCards(watch.filter((x) => x.it).map((x) => x.it));
    const gone = watch.filter((x) => !x.it).map((x) => `<li>${esc(x.w.name)} — ${t.noPrice} <button class="wdel" data-id="${esc(x.id)}">✕</button></li>`).join("");
    $("#mineBody").innerHTML = `
      <h2 class="sec">📦 ${t.stockTitle}</h2>
      ${stock.length ? `<div class="ssum"><span>${t.stockSum(cnt)}</span><b class="${sum >= 0 ? "up" : "dn"}">${sum >= 0 ? "+" : ""}${sum.toLocaleString()}円</b></div><div class="slist">${rows}</div>` : `<p class="mempty">${t.stockEmpty}</p>`}
      <h2 class="sec">♥ ${t.watchTitle}</h2>
      ${await pushBox(watch)}
      ${watch.length ? `<div class="list">${wcards}</div>${gone ? `<ul class="wgone">${gone}</ul>` : ""}` : `<p class="mempty">${t.watchEmpty}</p>`}`;
    // đã xem → cập nhật mốc "lần trước"
    for (const { id, it } of watch) if (it) {
      const w = mine.watch[id];
      w.v ??= { p: w.seen ?? 0 };
      w.seen = it.best;
    }
    saveMine(); updMineBadge(0);
  }
  // ================= 🔔 cảnh báo giá qua Web Push (Worker kaitori-push lưu đăng ký, cron gửi khi giá đạt điều kiện)
  const PUSH_API = "https://kaitori-push.thanhduy8vn.workers.dev";
  const VAPID = "BLbRGmtO0hD8tyxin38tRvoaGuUznUEC-u1bv2FEY5lSzxNVXOB54kGykHf4-N-nOx-HB2LRYqj70LgvQwzaJvs";
  const vi = () => lang === "vi";
  const isIos = /iPhone|iPad|iPod/.test(navigator.userAgent);
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  const pushOk = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  const getSub = async () => { if (!pushOk) return null; try {
    const reg = await Promise.race([navigator.serviceWorker.ready, new Promise((r) => setTimeout(r, 1500))]);  // SW lỗi thì `ready` treo mãi
    return reg ? await reg.pushManager.getSubscription() : null; } catch { return null; } };
  async function syncPush(sub) {
    sub = sub || await getSub(); if (!sub) return;
    const items = Object.entries(mine.watch).map(([, w]) => ({ cat: w.cat, key: w.key, name: w.name, target: w.target || 0, last: w.seen }));
    await fetch(PUSH_API + "/sub", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sub: sub.toJSON(), items, lang }) }).catch(() => {});
  }
  const inApp = /FBAN|FBAV|FB_IAB|Instagram|Line\/|Zalo|Messenger/i.test(navigator.userAgent);
  let pushHelp = "";  // hướng dẫn hiện ngay trong khung 🔔 khi bật không được
  function helpText() {
    if (inApp) return vi() ? "Bạn đang mở web trong <b>Facebook / Zalo / LINE</b>, ở đây không bật được thông báo. Bấm <b>⋯</b> (góc trên) → <b>Mở bằng trình duyệt</b> (Safari / Chrome), rồi bật lại." : "Facebook・LINEなどのアプリ内ブラウザでは通知をオンにできません。<b>⋯</b> → <b>ブラウザで開く</b> を選んでください。";
    if (isIos && !standalone) return vi() ? "iPhone: bấm nút <b>Chia sẻ ⬆</b> → <b>Thêm vào Màn hình chính</b>, rồi <b>mở web từ biểu tượng mới</b> trên màn hình và bật lại." : "iPhone：<b>共有⬆</b> → <b>ホーム画面に追加</b> し、そのアイコンから開いてオンにしてください。";
    if (pushOk && Notification.permission === "denied") return vi() ? (isIos ? "Thông báo đang bị chặn: vào <b>Cài đặt → Thông báo → 買取プライス</b> → bật <b>Cho phép thông báo</b>." : "Thông báo đang bị chặn: bấm <b>biểu tượng ổ khoá / ⓘ</b> cạnh địa chỉ web → <b>Quyền / Thông báo</b> → <b>Cho phép</b>, rồi tải lại trang.") : "通知がブロックされています。アドレスバーの🔒 → 通知 → 許可 にしてから再読み込みしてください。";
    if (!pushOk) return vi() ? "Trình duyệt này chưa hỗ trợ thông báo. Hãy mở bằng Chrome (Android) hoặc Safari (iPhone)." : "このブラウザは通知に未対応です。";
    return vi() ? "Khi trình duyệt hỏi, hãy chọn <b>Cho phép</b>. Lỡ bấm Chặn thì bấm biểu tượng ổ khoá / ⓘ cạnh địa chỉ web để bật lại." : "ブラウザの確認で<b>許可</b>を選んでください。";
  }
  async function enablePush() {
    if (inApp || !pushOk || Notification.permission === "denied") { pushHelp = helpText(); return renderMine(); }
    if (await Notification.requestPermission() !== "granted") { pushHelp = helpText(); return renderMine(); }
    pushHelp = "";
    const key = Uint8Array.from(atob(VAPID.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
    const sub = await (await navigator.serviceWorker.ready).pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
    await syncPush(sub);
    fetch(PUSH_API + "/test", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ endpoint: sub.endpoint }) }).catch(() => {});
    window.kpTrack?.("push_on", { n: Object.keys(mine.watch).length });
    renderMine();
  }
  async function disablePush() {
    const sub = await getSub();
    if (sub) { fetch(PUSH_API + "/unsub", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ endpoint: sub.endpoint }) }).catch(() => {}); await sub.unsubscribe().catch(() => {}); }
    renderMine();
  }
  async function pushBox(watch) {
    if (!watch.length) return "";
    const on = !!(await getSub()) && Notification.permission === "granted";
    const rows = watch.filter((x) => x.it).map(({ id, w, it }) => `<div class="arow"><span class="an">${esc(it.name)}<small>${vi() ? "Hiện" : "現在"} ${yen(it.best)}</small></span>
      <label>${vi() ? "Báo khi ≥" : "通知 ≥"} <input class="atg" type="number" inputmode="numeric" step="1000" placeholder="${vi() ? "mọi thay đổi ≥2%" : "2%以上の変動"}" value="${w.target || ""}" data-id="${esc(id)}">円</label></div>`).join("");
    const iosHint = pushHelp ? `<p class="phelp">⚠️ ${pushHelp}</p>`
      : (inApp || (isIos && !standalone)) && !on ? `<p class="small">📱 ${helpText()}</p>` : "";
    return `<div class="pbox ${on ? "on" : ""}"><div class="ph"><b>🔔 ${vi() ? "Báo về điện thoại khi giá đổi" : "価格変動をスマホに通知"}</b>
      ${on ? `<button class="poff" type="button">${vi() ? "Tắt" : "オフ"}</button>` : `<button class="pon" type="button">${vi() ? "Bật thông báo" : "通知をオン"}</button>`}</div>
      <p class="small">${on ? (vi() ? "Đang bật. Web kiểm tra sau mỗi lần cập nhật giá (khoảng 30 phút/lần). Không cần đăng nhập." : "オン中。価格更新（約30分ごと）のたびにチェックします。") : (vi() ? "Không cần mở web: giá đạt mức bạn đặt, hoặc đổi từ 2% trở lên, là điện thoại báo ngay." : "サイトを開かなくても、目標価格到達や2%以上の変動を通知します。")}</p>
      ${iosHint}${on ? `<div class="alist">${rows}</div>` : ""}</div>`;
  }
  // 🔔 trên thẻ: đặt mức giá muốn bán ngay tại chỗ → tự theo dõi (♥) + bật thông báo đẩy
  function bellPanel(btn) {
    const el = btn.closest(".card"), id = btn.dataset.id, it = REG.get(id); if (!el || !it) return;
    const old = el.querySelector(".apanel"); if (old) return old.remove();
    const t = T(), w = mine.watch[id], def = w?.target || Math.ceil((it.best + 3000) / 1000) * 1000;
    (el.querySelector(".bh-pills") || el.querySelector(".bhero")).insertAdjacentHTML("afterend", `<div class="apanel"><label>${t.bellAsk} <input class="atg2" type="number" inputmode="numeric" step="1000" value="${def}">円</label>`
      + `<button class="aok" type="button" data-id="${esc(id)}">${t.bellOk}</button>${w?.target ? `<button class="aoff" type="button" data-id="${esc(id)}">${t.bellOff}</button>` : ""}<p class="ahelp" hidden></p></div>`);
    el.querySelector(".atg2").focus();
  }
  async function bellSave(btn, off) {
    const id = btn.dataset.id, it = REG.get(id), el = btn.closest(".card"), box = btn.closest(".apanel"); if (!it || !box) return;
    const t = T(), v = off ? 0 : Math.max(0, Math.round(+box.querySelector(".atg2").value || 0));
    if (!off && !v) return box.querySelector(".atg2").focus();
    if (!mine.watch[id]) mine.watch[id] = { cat: it.cat, key: it.key, name: it.name, seen: it.best, at: it.best };
    mine.watch[id].target = v; saveMine(); updMineBadge(0);
    el.querySelectorAll(".fav").forEach((b) => { b.classList.add("on"); b.textContent = "♥"; });
    el.querySelectorAll(".bell").forEach((b) => { b.classList.toggle("on", !!v); b.textContent = v ? "🔔 " + yen(v) : t.bellBtn; });
    window.kpTrack?.(off ? "bell_off" : "bell_set", { item: it.name, value: v });
    if (off) { if (pushOk) syncPush(); box.remove(); return toast(t.bellRemoved); }
    let on = !!(await getSub()) && Notification.permission === "granted";
    if (!on && !inApp && pushOk && Notification.permission !== "denied" && !(isIos && !standalone)) { await enablePush().catch(() => {}); on = !!(await getSub()) && Notification.permission === "granted"; }
    if (on) { await syncPush(); box.remove(); return toast(t.bellDone(yen(v))); }
    // chưa bật được (trình duyệt trong Facebook/Zalo, iPhone chưa thêm vào màn hình chính…): mức giá vẫn được lưu
    const h = box.querySelector(".ahelp"); h.hidden = false; h.innerHTML = `✅ ${esc(t.bellSaved(yen(v)))}<br>⚠️ ${helpText()}`;
  }
  function toggleWatch(id) {
    const it = REG.get(id);
    if (mine.watch[id]) delete mine.watch[id];
    else if (it) mine.watch[id] = { cat: it.cat, key: it.key, name: it.name, seen: it.best, at: it.best, v: { p: it.best, t: Date.now() } };
    saveMine();
    document.querySelectorAll(`.fav[data-id="${CSS.escape(id)}"]`).forEach((b) => { const on = !!mine.watch[id]; b.classList.toggle("on", on); b.textContent = on ? "♥" : "♡"; });
    document.querySelectorAll(`.bell[data-id="${CSS.escape(id)}"]`).forEach((b) => { const v = mine.watch[id]?.target; b.classList.toggle("on", !!v); b.textContent = v ? "🔔 " + yen(v) : T().bellBtn; });
    toast(mine.watch[id] ? T().watchAdded : T().watchRemoved);
    window.kpTrack?.(mine.watch[id] ? "watch_add" : "watch_remove", { item: it?.name || id });
    updMineBadge(0);
    if (pushOk) syncPush();
    if (todayOn()) renderToday();
  }
  function addStock(id, btn) {
    const it = REG.get(id); if (!it) return;
    if (mine.stock[id]) { st.view = "mine"; return render(); }
    const inp = btn.closest(".card")?.querySelector(".calc input");
    const buy = +(inp?.value || 0);
    if (!buy) { inp?.focus(); return toast(T().needBuy); }
    mine.stock[id] = { cat: it.cat, key: it.key, name: it.name, buy, qty: 1, d: idx.updated.slice(0, 10) };
    saveMine();
    btn.classList.add("on"); btn.textContent = T().inStock;
    toast(T().stockAdded);
    window.kpTrack?.("stock_add", { item: it.name, value: buy, currency: "JPY" });
    updMineBadge(0);
  }
  document.addEventListener("click", (e) => {
    const tdTab = e.target.closest("#today [data-td-pane]"); if (tdTab) return pickTodayPane(tdTab);
    const tdMore = e.target.closest("#today [data-td-more]"); if (tdMore) return expandTodayPane(tdMore);
    const ri = e.target.closest(".rec-i"); if (ri) { window.kpTrack?.("recent_click", { item: ri.dataset.q }); st.q = ri.dataset.q; $("#q").value = st.q; window.scrollTo({ top: 0 }); return render(); }
    const so = e.target.closest("a.sh, a.sbest"); if (so) {
      const it = REG.get(so.closest(".card")?.querySelector("[data-id]")?.dataset.id);
      noteSeen(it); markViewed(it);
    }
    const sh = e.target.closest(".shr"); if (sh) { e.preventDefault(); return shareItem(REG.get(sh.dataset.id)); }
    const tsh = e.target.closest(".td-sh"); if (tsh) { e.preventDefault(); return shareLink(tsh.dataset.url, tsh.dataset.title, tsh.dataset.text, tsh.dataset.ev ? "today_ev" : "today_item"); }
    const tk = e.target.closest("#today [data-tk]"); if (tk) window.kpTrack?.("today_" + tk.dataset.tk, { item: tk.dataset.n || tk.getAttribute("href") || "" });
    const ch = e.target.closest(".crow-h"); if (ch) {
      const w = ch.closest(".crow"), it = REG.get(ch.dataset.id), body = w.querySelector(".crow-b"); if (!it) return;
      const open = !w.classList.contains("open"); w.classList.toggle("open", open); ch.setAttribute("aria-expanded", open);
      body.innerHTML = open ? card(it) : "";
      if (open) {
        for (const sibling of w.parentElement.querySelectorAll(":scope > .crow.open")) {
          if (sibling === w) continue;
          sibling.classList.remove("open");
          sibling.querySelector(".crow-h").setAttribute("aria-expanded", "false");
          sibling.querySelector(".crow-b").innerHTML = "";
        }
        window.kpTrack?.("row_open", { item: it.name }); noteSeen(it); markViewed(it);
      }
      return;
    }
    const cb = e.target.closest(".chb"); if (cb) {
      e.preventDefault();
      const it = REG.get(cb.dataset.id), box = cb.closest(".card")?.querySelector(".chbox"); if (!it || !box) return;
      if (!box.hidden) { box.hidden = true; cb.classList.remove("on"); return; }
      box.hidden = false; cb.classList.add("on"); box.innerHTML = "…";
      loadHist(it.cat).then(() => { box.innerHTML = bigChart(it); });
      markViewed(it);
      window.kpTrack?.("chart_open", { item: it.name });
      return;
    }
    const bl = e.target.closest(".bell"); if (bl) { e.preventDefault(); return bellPanel(bl); }
    const ok = e.target.closest(".aok, .aoff"); if (ok) { e.preventDefault(); return bellSave(ok, ok.classList.contains("aoff")); }
    const cp = e.target.closest(".cpick button"); if (cp) {
      const id = cp.dataset.id, it = REG.get(id), el = cp.closest(".card"); if (!it || !el) return;
      const v = CSEL.get(id) === cp.dataset.col ? "" : cp.dataset.col;  // bấm lại màu đang chọn = bỏ chọn
      v ? CSEL.set(id, v) : CSEL.delete(id);
      el.outerHTML = card(it);
      if (v) window.kpTrack?.("color_pick", { item: it.name, color: v });
      noteSeen(it);
      markViewed(it);
      return;
    }
    const sm = e.target.closest(".shmore"); if (sm) { const box = sm.previousElementSibling; box.classList.toggle("clip"); if (!box.classList.contains("clip")) window.kpTrack?.("shops_more", {}); sm.textContent = box.classList.contains("clip") ? sm.textContent.replace("▴", "▾") : sm.textContent.replace("▾", "▴"); return; }
    const f = e.target.closest(".fav"); if (f) { e.preventDefault(); return toggleWatch(f.dataset.id); }
    const k = e.target.closest(".stk"); if (k) { e.preventDefault(); return addStock(k.dataset.id, k); }
    const d = e.target.closest(".sdel"); if (d) { delete mine.stock[d.dataset.id]; saveMine(); return renderMine(); }
    const w = e.target.closest(".wdel"); if (w) { delete mine.watch[w.dataset.id]; saveMine(); if (pushOk) syncPush(); return renderMine(); }
    if (e.target.closest(".pon")) return enablePush().catch(() => toast(vi() ? "Chưa bật được thông báo, thử lại sau" : "通知をオンにできませんでした"));
    if (e.target.closest(".poff")) return disablePush();
    const n = e.target.closest("[data-v=mine]");
    if (n && !n.closest("#chips,#mcat")) { st.view = "mine"; $("#q").value = ""; st.q = ""; window.scrollTo({ top: 0 }); return render(); }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.closest(".atg2")) { e.preventDefault(); e.target.closest(".apanel").querySelector(".aok").click(); } });
  document.addEventListener("change", (e) => {
    const a = e.target.closest(".atg");
    if (a) { const w = mine.watch[a.dataset.id]; if (!w) return; w.target = Math.max(0, Math.round(+a.value || 0)); saveMine(); syncPush();
      return toast(w.target ? (vi() ? `🔔 Sẽ báo khi giá ≥ ${yen(w.target)}` : `🔔 ${yen(w.target)}以上で通知`) : (vi() ? "🔔 Sẽ báo khi giá đổi ≥2%" : "🔔 2%以上の変動で通知")); }
    const q = e.target.closest(".sq-in"); if (!q) return;
    const s = mine.stock[q.dataset.id]; if (!s) return;
    s.qty = Math.max(1, Math.round(+q.value || 1)); saveMine(); renderMine();
  });

  // ================= 💹 Mua giá Apple → bán kai hôm nay lời/lỗ bao nhiêu (câu dân buôn hỏi mỗi sáng)
  let profitData = null, pfSer = "";
  let pts = 0; try { pts = Math.min(20, Math.max(0, +localStorage.getItem("kp_pts") || 0)); } catch {}
  const pfLoad = async () => (profitData ||= FACETS.enrich(await fetch("data/profit.json" + bust).then((r) => r.json()).catch(() => [])));
  const pfCost = (it) => Math.round(it.msrp * (1 - pts / 100));
  const pfSeries = (it) => (it.name.match(/^iPhone (Duo|Air|\d+e?(?: Pro Max| Pro| Plus)?)/) || [, "?"])[1];
  // chỉ đời Apple đang bán (Duo, 18): giá niêm yết đời cũ trong dữ liệu tiệm có thể là giá trước đợt tăng giá 07/2026
  const PF_OK = /^iPhone (Duo|18)\b/;
  const pfSign = (p) => (p >= 0 ? "+" : "−") + Math.abs(p).toLocaleString("ja-JP") + "円";
  async function renderProfit() {
    const V = lang === "vi", all = (await pfLoad()).filter((i) => i.msrp && i.best && PF_OK.test(i.name));
    const sers = [...new Set(all.map(pfSeries))].filter((x) => x !== "?");
    if (pfSer && !sers.includes(pfSer)) pfSer = "";
    const rows = all.filter((i) => !pfSer || pfSeries(i) === pfSer).map((it) => ({ it, cost: pfCost(it) })).map((r) => ({ ...r, p: r.it.best - r.cost })).sort((a, b) => b.p - a.p);
    const win = rows.filter((r) => r.p > 0).length;
    const chip = (v, l) => `<button class="dtab ${pfSer === v ? "on" : ""}" data-pser="${esc(v)}">${esc(l)}</button>`;
    const head = V ? ["Mẫu", "Mua (Apple)", "Kai cao nhất", "Lời / lỗ"] : ["機種", "購入（Apple）", "最高買取", "差額"];
    $("#profitBody").innerHTML = `
      <h1 class="pf-h">💹 ${V ? "Mua giá Apple, bán kai hôm nay: lời hay lỗ?" : "Apple定価で買って売ると、今日いくら？"}</h1>
      <p class="pf-sub">${V ? `Giá Apple (máy mới) so với giá kai cao nhất ở ${Object.keys(SH).length} tiệm · cập nhật ${esc(idx.updated.slice(5))} · <b>${win}/${rows.length}</b> mẫu đang lời`
                           : `Apple定価と${Object.keys(SH).length}店の最高買取価格の差 · ${esc(idx.updated.slice(5))}更新 · プラス <b>${win}/${rows.length}</b> 機種`}</p>
      <label class="pf-pts">${V ? "Điểm thưởng / giảm giá khi mua (thẻ, gift card…)" : "購入時のポイント還元・割引（カード等）"} <input id="pfPts" type="number" inputmode="decimal" min="0" max="20" step="0.5" value="${pts}"> %</label>
      <div class="dtabs">${chip("", V ? "Tất cả" : "すべて")}${sers.map((x) => chip(x, x)).join("")}</div>
      <div class="pf-list"><div class="pf-row pf-hd"><span>${head[0]}</span><span>${head[1]}</span><span>${head[2]}</span><span>${head[3]}</span></div>
      ${rows.map(({ it, cost, p }) => `<button class="pf-row" data-q="${esc(it.name)}"><span class="pf-n">${esc(it.name.replace(/^iPhone /, ""))}</span><span class="pf-a">${yen(cost)}</span><span class="pf-k">${yen(it.best)}<small>${esc(SH[it.best_shop]?.name || "")}</small></span><b class="${p >= 0 ? "up" : "dn"}">${pfSign(p)}</b></button>`).join("")}</div>
      <p class="small pf-note">${V ? "Giá kai là của màu được giá nhất (màu khác có thể bị trừ, bấm từng mẫu để chọn màu). Giá Apple (đã gồm thuế) theo giá niêm yết tiệm ghi, chỉ tính các đời Apple đang bán (Duo, 18). Chưa tính phí đi lại / gửi hàng; máy đặt hôm nay có thể vài tuần mới về, lúc đó giá kai có thể khác. Chỉ để tham khảo, không phải lời khuyên đầu tư."
                                    : "買取価格は最も高い色の価格です（色により減額あり。各機種で色を選べます）。Apple価格（税込）は買取店掲載の定価で、販売中のDuo・18シリーズのみ。交通費・送料は含みません。注文から届くまでに買取価格が変わることがあります。投資助言ではありません。"}</p>`;
  }
  async function renderPfTeaser() {
    const el = $("#pfTeaser"); if (!el) return;
    const all = (await pfLoad()).filter((i) => i.msrp && i.best && PF_OK.test(i.name));
    if (!all.length) { el.innerHTML = ""; return; }
    const V = lang === "vi", best = all.map((it) => ({ it, p: it.best - pfCost(it) })).sort((a, b) => b.p - a.p)[0], win = all.filter((i) => i.best - pfCost(i) > 0).length;
    el.innerHTML = `<button class="pf-teaser" data-v="profit"><span>💹 ${V ? "Mua giá Apple bán kai hôm nay" : "Apple定価→買取の差額（今日）"}: <b>${win}/${all.length}</b> ${V ? "mẫu lời" : "機種プラス"} · ${V ? "cao nhất" : "最大"} <b>${esc(best.it.name.replace(/^iPhone /, ""))} <em class="${best.p >= 0 ? "up" : "dn"}">${pfSign(best.p)}</em></b></span><span class="pf-go">${V ? "Xem bảng" : "一覧"} →</span></button>`;
  }
  document.addEventListener("click", (e) => {
    const r = e.target.closest(".pf-row[data-q]"); if (r) { window.kpTrack?.("profit_open", { item: r.dataset.q }); st.q = r.dataset.q; $("#q").value = st.q; window.scrollTo({ top: 0 }); return render(); }
    const c = e.target.closest("[data-pser]"); if (c) { pfSer = c.dataset.pser; return renderProfit(); }
    const tz = e.target.closest(".pf-teaser"); if (tz) { window.kpTrack?.("profit_teaser", {}); st.view = "profit"; $("#q").value = ""; st.q = ""; window.scrollTo({ top: 0 }); return render(); }
  });
  document.addEventListener("change", (e) => {
    if (e.target.id !== "pfPts") return;
    pts = Math.min(20, Math.max(0, +e.target.value || 0)); try { localStorage.setItem("kp_pts", pts); } catch {}
    window.kpTrack?.("profit_pts", { value: pts }); renderProfit();
  });

  // ================= 📷 Quét mã vạch (JAN) trên hộp → giá 9 tiệm (tên tiếng Nhật trên hộp khó gõ)
  let janMap = null, scanStream = null, scanStop = null;
  const loadJan = async () => (janMap ||= await fetch("data/jan.json" + bust).then((r) => r.json()).catch(() => ({})));
  async function openByJan(code, src, version = renderVersion) {
    const V = lang === "vi", id = (await loadJan())[code];
    if (src === "typed" && version !== renderVersion) return false;
    if (!id) { window.kpTrack?.("scan_miss", { search_term: code, value: src }); toast(V ? `Chưa có giá cho mã ${code}. Thử gõ tên sản phẩm nhé` : `${code} の買取価格はまだありません`); return false; }
    const cut = id.indexOf("|"), cat = id.slice(0, cut), key = id.slice(cut + 1);
    const it = CATS[cat] ? (await loadCat(cat)).find((i) => i.key === key) : null;
    if (src === "typed" && version !== renderVersion) return false;
    if (!it) { toast(V ? `Chưa có giá cho mã ${code}` : `${code} の買取価格はまだありません`); return false; }
    window.kpTrack?.("scan_ok", { item: it.name, value: src });
    st.q = landQ = it.name; landItem = id; viewedLandItem = false;
    $("#q").value = st.q; window.scrollTo({ top: 0 }); render(); return true;
  }
  function closeScan() {
    try { scanStop?.(); } catch {}
    scanStop = null; scanStream?.getTracks().forEach((t) => t.stop()); scanStream = null;
    const b = $("#scanBox"); if (b) b.hidden = true;
  }
  async function openScan() {
    const V = lang === "vi";
    let box = $("#scanBox");
    if (!box) {
      box = document.createElement("div"); box.id = "scanBox";
      box.innerHTML = `<video playsinline muted></video><div class="scan-frame"></div><p class="scan-t"></p><button class="scan-x" aria-label="close">✕</button>`;
      document.body.appendChild(box); box.querySelector(".scan-x").onclick = closeScan;
    }
    box.hidden = false;
    box.querySelector(".scan-t").textContent = V ? "Đưa mã vạch (JAN) trên hộp vào khung" : "箱のバーコード（JAN）を枠に合わせてください";
    window.kpTrack?.("scan_open", {});
    const video = box.querySelector("video");
    try { scanStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }); }
    catch { closeScan(); toast(V ? "Không mở được camera. Cho phép dùng camera, hoặc gõ số mã vạch vào ô tìm" : "カメラを起動できません。バーコードの数字を検索欄に入力できます"); return; }
    video.srcObject = scanStream; await video.play().catch(() => {});
    let done = false;
    const hit = async (code) => { if (done || !/^\d{8,14}$/.test(code)) return; done = true; closeScan(); await openByJan(code, "camera"); };
    let native = false;
    if ("BarcodeDetector" in window) { try { native = (await BarcodeDetector.getSupportedFormats()).includes("ean_13"); } catch {} }
    if (native) {
      const det = new BarcodeDetector({ formats: ["ean_13", "ean_8"] }); let on = true; scanStop = () => (on = false);
      const tick = async () => { if (!on) return; try { const r = await det.detect(video); if (r[0]) return hit(r[0].rawValue); } catch {} setTimeout(tick, 200); };
      tick();
    } else {
      try {
        const { BrowserMultiFormatReader } = await import("https://cdn.jsdelivr.net/npm/@zxing/browser@0.1.5/+esm");
        const ctrl = await new BrowserMultiFormatReader().decodeFromVideoElement(video, (res) => res && hit(res.getText()));
        scanStop = () => ctrl.stop();
      } catch { closeScan(); toast(V ? "Trình duyệt này chưa quét được. Gõ số mã vạch vào ô tìm nhé" : "このブラウザでは読み取れません。数字を入力してください"); }
    }
  }
  $("#scanBtn")?.addEventListener("click", openScan);
  addEventListener("keydown", (e) => { if (e.key === "Escape" && scanStream) closeScan(); });

  // ================= deals (PR)
  let deals = null, dTab = "", dQ = "";
  const dSeen = new Set(); // pixel hiển thị chỉ bắn 1 lần / mục, không bắn lại mỗi lần lọc
  const dTxt = (o) => o?.[lang] || "";
  const dNorm = (x) => x.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d");
  async function renderDeals() {
    deals ||= promos;
    const vi = lang === "vi", groups = deals.groups.map((g) => ({ ...g, items: g.items.filter((x) => x.url) })).filter((g) => g.items.length);
    const tabs = [...new Set(groups.map((g) => dTxt(g.tab) || dTxt(g.title)))];
    if (dTab && !tabs.includes(dTab)) dTab = "";
    const chip = (v, label) => `<button class="dtab ${dTab === v ? "on" : ""}" data-tab="${esc(v)}">${esc(label)}</button>`;
    const tabHtml = chip("", vi ? "Tất cả" : "すべて") + tabs.map((t) => chip(t, t)).join("");
    const q = dNorm(dQ.trim());
    const html = groups.map((g) => {
      if (dTab && (dTxt(g.tab) || dTxt(g.title)) !== dTab) return "";
      const items = q ? g.items.filter((x) => dNorm([x.name, x.desc?.vi, x.desc?.ja, x.badge?.vi, x.badge?.ja, g.title?.vi, g.title?.ja].join(" ")).includes(q)) : g.items;
      if (!items.length) return "";
      items.forEach((x) => x.px && !dSeen.has(x.px) && (dSeen.add(x.px), pixel(x.px)));
      return `<h3 class="dg">${esc(dTxt(g.title))}</h3><div class="dlist">` + items.map((x) => `
        <a class="deal-card" href="${esc(x.url)}" target="_blank" rel="sponsored noopener">
          <span class="pr">${x.affiliate ? "PR" : "LINK"}</span>
          ${dTxt(x.badge) ? `<span class="badge">${esc(dTxt(x.badge))}</span>` : ""}
          <b>${esc((lang === "ja" && x.name_ja) || x.name)}</b><span>${esc(dTxt(x.desc))}</span>
          ${Object.entries(SH).some(([sid, s]) => s.name === x.name && REF[sid]) ? `<span class="ref">${esc(refText(Object.keys(SH).find((sid) => SH[sid].name === x.name)))}</span>` : ""}
          <span class="go">${vi ? "Xem chi tiết →" : "詳しく見る →"}</span>
        </a>`).join("") + "</div>";
    }).join("");
    const empty = `<p class="mempty">${vi ? "Không có ưu đãi phù hợp." : "該当するお得情報がありません。"}</p>`;
    // ô tìm giữ nguyên (không vẽ lại) để bàn phím điện thoại không bị đóng khi gõ
    if (!$("#dq") || $("#dq").dataset.lang !== lang) $("#dealList").innerHTML = `<div class="dbar"><input id="dq" type="search" data-lang="${lang}" value="${esc(dQ)}" placeholder="${vi ? "🔍 Tìm ưu đãi (vd: iPhone, máy ảnh, SIM…)" : "🔍 お得情報を検索（例：iPhone、カメラ、SIM）"}"><div class="dtabs"></div></div><div id="dealRes"></div>`;
    $("#dealList .dtabs").innerHTML = tabHtml;
    $("#dealRes").innerHTML = html || empty;
  }

  $("#dealList").addEventListener("click", (e) => {
    const b = e.target.closest(".dtab"); if (!b) return;
    dTab = b.dataset.tab; renderDeals();
    window.kpTrack?.("deal_filter", { tab: dTab || "all" });
  });
  $("#dealList").addEventListener("input", (e) => { if (e.target.id === "dq") { dQ = e.target.value; renderDeals(); } });

  // ================= events
  const cgOpen = (o) => document.body.classList.toggle("cg-open", o);
  $("#mcPick").addEventListener("click", () => cgOpen(true));
  $("#cgClose").addEventListener("click", () => cgOpen(false));
  const pickNav = (e) => {
    const b = e.target.closest("button[data-c],button[data-v]"); if (!b) return;
    cgOpen(false);
    $("#q").value = ""; st.q = ""; clearFilters();
    if (b.dataset.c) { st.view = "cat"; st.cat = b.dataset.c; } else st.view = b.dataset.v;
    const anchor = $("main").getBoundingClientRect().top + window.scrollY - 52;
    if (window.scrollY > anchor + 4) window.scrollTo({ top: anchor, behavior: "smooth" });
    render();
  };
  // ☰ menu bên (điện thoại): danh mục + mục phụ (hướng dẫn, nhóm FB, ngôn ngữ)
  const drOpen = (o) => { document.body.classList.toggle("dr-open", o); if (o) renderDrawer(); };
  function renderDrawer() {
    const t = T(), on = (c) => (c ? " on" : "");
    const cats = Object.keys(CATS).map((c) => `<button data-c="${c}" class="${on(st.view === "cat" && st.cat === c && !st.q)}">${ICON[c] || ""} ${esc(t.cats[c] || c)}<small>${(CATS[c].count || 0).toLocaleString()}</small></button>`).join("");
    $("#drNav").innerHTML = `
      <button data-v="home" class="${on(st.view === "home" && !st.q)}">🏠 ${t.drHome}</button>
      <button data-v="mine" class="${on(st.view === "mine")}">♥ ${t.drMine}</button>
      <button data-v="profit" class="${on(st.view === "profit")}">💹 ${lang === "vi" ? "Lời/lỗ mua Apple bán kai" : "Apple定価→買取 差額"}</button>
      <button data-v="deals" class="${on(st.view === "deals")}">🎁 ${t.drDeals}</button>
      <a href="${lang === "vi" ? "/vi/xep-hang/" : "/ranking/"}">🏆 ${lang === "vi" ? "Bảng xếp hạng giá" : "買取価格ランキング"}</a>
      <a href="${lang === "vi" ? "/guide/vi/" : "/guide/"}">📚 ${t.guideBtn}</a>
      ${lang === "vi" ? `<a href="/visa/">🛂 Visa & thủ tục</a>` : ""}
      ${lang === "vi" ? `<a href="https://www.facebook.com/groups/1118827834446963" target="_blank" rel="noopener">👥 ${t.drFb}</a>` : ""}
      <h4>${t.drCats}</h4>${cats}
      <button class="dr-lang" data-lang="1">🌐 ${t.drLang}</button>`;
  }
  $("#hdMenu").addEventListener("click", () => drOpen(true));
  $("#drClose").addEventListener("click", () => drOpen(false));
  $("#drNav").addEventListener("click", (e) => {
    if (e.target.closest("[data-lang]")) { drOpen(false); return $("#lang").click(); }
    if (e.target.closest("a")) return drOpen(false);
    if (e.target.closest("button[data-c],button[data-v]")) { drOpen(false); pickNav(e); }
  });
  $("#mcat").addEventListener("click", pickNav);
  $("#hdMine").addEventListener("click", pickNav);
  $("#cgrid").addEventListener("click", pickNav);
  $("#hcats").addEventListener("click", pickNav);
  $("#chips").addEventListener("click", pickNav);
  $("#facets").addEventListener("change", (e) => {
    const el = e.target;
    if (el.dataset.k) { const s = st.f[el.dataset.k]; el.checked ? s.add(el.value) : s.delete(el.value); if (el.dataset.k === "brand" && !el.checked) st.f.series.clear(); }
    else if (el.name === "pr") st.price = +el.dataset.p;
    else if (el.id === "multi") st.multi = el.checked;
    else if (el.id === "gap") st.gap = el.checked;
    refresh();
  });
  $("#facets").addEventListener("click", (e) => {
    const b = e.target.closest(".fmore"); if (!b) return;
    st._open = { ...(st._open || {}), [b.dataset.k]: !(st._open || {})[b.dataset.k] }; renderFacets();
  });
  $("#quick").addEventListener("click", (e) => {
    const b = e.target.closest(".qc"); if (!b) return;
    if (b.dataset.open) return openSide(true, b.dataset.open === "all" ? "" : b.dataset.open);
    const k = b.dataset.k, add = !!b.dataset.add;
    if (k === "multi") st.multi = add; else if (k === "gap") st.gap = add; else if (k === "price") st.price = 0;
    else { add ? st.f[k].add(b.dataset.v) : st.f[k].delete(b.dataset.v); if (k === "brand" && !add) st.f.series.clear(); }
    refresh();
    $("#quick").scrollLeft = 0;
  });
  $("#drill").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const k = b.dataset.k, order = ["brand", "series", "cap"];
    if (b.classList.contains("dc")) order.slice(order.indexOf(k)).forEach((x) => st.f[x].clear());  // bỏ bậc này + các bậc sau
    else { st.f[k] = new Set([b.dataset.v]); window.kpTrack?.("drill", { step: k, value: b.dataset.v }); }
    refresh();
  });
  $("#active").addEventListener("click", (e) => {
    const b = e.target.closest(".ac"); if (!b) return;
    const k = b.dataset.k;
    if (k === "all") clearFilters(); else if (k === "price") st.price = 0; else if (k === "multi") st.multi = false; else if (k === "gap") st.gap = false;
    else st.f[k].delete(b.dataset.v);
    refresh();
  });
  $("#reset").addEventListener("click", () => { clearFilters(); refresh(); });
  $("#sort").addEventListener("change", (e) => { st.sort = e.target.value; refresh(); });
  $("#vtog").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    preferredLayout = b.dataset.v;
    localStorage.setItem("layout2", preferredLayout);
    paint(true);
  });
  // focus: chỉ hiện 1 nhóm bộ lọc (hãng / dòng máy / dung lượng / giá); rỗng = tất cả
  const openSide = (o, focus = "") => {
    document.body.classList.toggle("side-open", o);
    const side = $("#side");
    if (o && focus) side.dataset.focus = focus; else delete side.dataset.focus;
    if (o) { side.scrollTop = 0; updApply(); }
  };
  const updApply = () => { $("#apply").textContent = T().applyN(view.length); };
  $("#fbtn").addEventListener("click", () => openSide(true));
  $("#sideClose").addEventListener("click", () => openSide(false));
  $("#apply").addEventListener("click", () => {
    openSide(false);
    const r = $("#catview").getBoundingClientRect().top;
    window.scrollTo({ top: window.scrollY + r - 60, behavior: "smooth" });
  });
  // nút ↑ về đầu trang
  const toTop = document.createElement("button");
  toTop.id = "toTop"; toTop.setAttribute("aria-label", "top"); toTop.textContent = "↑";
  document.body.appendChild(toTop);
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  window.addEventListener("scroll", () => {
    toTop.classList.toggle("show", window.scrollY > 600);
    document.body.classList.toggle("scrolled", window.scrollY > 80);
    $("#chips").classList.toggle("stuck", $("#chips").getBoundingClientRect().top <= 53 && window.scrollY > 60);
  }, { passive: true });
  $("#scrim").addEventListener("click", () => { openSide(false); cgOpen(false); drOpen(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { openSide(false); cgOpen(false); drOpen(false); } });
  let qT, qL, inputVersion = 0;
  $("#q").addEventListener("input", (e) => {
    clearTimeout(qT); clearTimeout(qL);
    const q = e.target.value.trim(), version = ++inputVersion;
    const reportAt = Date.now() + 1500;
    qT = setTimeout(async () => {
      st.q = q; clearFilters();
      const count = await render();
      if (q.length < 2 || count === undefined || version !== inputVersion || st.q !== q) return;
      qL = setTimeout(() => {
        if (st.q === q) window.kpTrack?.(count ? "search" : "search_none", { search_term: q.slice(0, 80) });
      }, Math.max(0, reportAt - Date.now()));
    }, 250);
  });
  $("#more").addEventListener("click", () => paint(false));
  // bảng: bấm "Xem cả N tiệm" để mở danh sách giá tất cả tiệm của món đó
  $("#list").addEventListener("click", (e) => {
    const b = e.target.closest(".tmore"); if (!b) return;
    b.setAttribute("aria-expanded", b.closest(".tr").classList.toggle("open"));
  });
  $("#lang").addEventListener("click", () => { lang = lang === "vi" ? "ja" : "vi"; forceJapanese = false; localStorage.setItem("lang", lang); applyLang(); render(); });
  document.body.addEventListener("click", (e) => {
    const a = e.target.closest("a.lst"); if (!a) return;
    navigator.clipboard?.writeText(a.dataset.copy).catch(() => {});
    toast(T().copied);
  });
  // ================= thêm vào màn hình chính (PWA): hiện từ lần vào thứ 2, tắt rồi thì 30 ngày sau mới hỏi lại
  function localizeInstallPrompt() {
    const box = $("#a2hs"), button = box.querySelector(".a2hs-b");
    box.querySelector("span").innerHTML = button ? T().a2hsText : T().a2hsIos;
    if (button) button.textContent = T().a2hsBtn;
  }
  function installPrompt() {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
    const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const visits = +(localStorage.getItem("kp_visits") || 0) + 1; localStorage.setItem("kp_visits", visits);
    const off = +(localStorage.getItem("kp_a2hs_off") || 0);
    if (standalone || visits < 2 || Date.now() - off < 30 * 864e5 || innerWidth > 900) return;
    const box = $("#a2hs");
    const close = () => { box.hidden = true; localStorage.setItem("kp_a2hs_off", Date.now()); };
    const ios = /iphone|ipad|ipod/i.test(navigator.userAgent) && !/crios|fxios/i.test(navigator.userAgent);
    let deferred = null;
    const show = (installButton = "") => { box.innerHTML = `<img src="icon-192.png" alt=""><span></span>${installButton}<button class="a2hs-x" aria-label="close">✕</button>`; localizeInstallPrompt(); box.hidden = false; box.querySelector(".a2hs-x").onclick = close; };
    if (ios) setTimeout(() => { show(); window.kpTrack?.("a2hs_prompt", { platform: "ios" }); }, 4000);
    addEventListener("beforeinstallprompt", (e) => {
      e.preventDefault(); deferred = e;
      show('<button class="a2hs-b"></button>');
      box.querySelector(".a2hs-b").onclick = async () => { deferred.prompt(); const c = await deferred.userChoice.catch(() => ({})); window.kpTrack?.("a2hs_" + (c.outcome || "unknown"), { platform: "android" }); close(); };
    });
  }
  // chia sẻ 1 sản phẩm: link mở đúng món (theo ngôn ngữ đang dùng) + tên, giá cao nhất, tiệm
  async function shareItem(it) {
    if (!it) return;
    const t = T(), url = location.origin + (lang === "vi" ? "/vi/" : "/") + "?q=" + encodeURIComponent(it.name) + "&utm_source=share&utm_medium=item";  // 14/12: đo máy mới từ link chia sẻ
    const text = t.shareText(it.name, yen(it.best), SH[it.best_shop]?.name || "");
    window.kpTrack?.("share", { item: it.name });
    if (navigator.share) { try { await navigator.share({ title: it.name, text, url }); return; } catch (err) { if (err && err.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(text + "\n" + url); toast(t.linkCopied); } catch { toast(url); }
  }
  function toast(msg) {
    let el = $("#toast"); if (!el) { el = document.createElement("div"); el.id = "toast"; document.body.appendChild(el); }
    el.textContent = msg; el.classList.add("show"); clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove("show"), 3500);
  }
  document.body.addEventListener("input", (e) => {
    if (!e.target.matches(".calc input")) return;
    const v = parseInt(e.target.value, 10), best = +e.target.dataset.best, out = e.target.parentElement.querySelector(".pf");
    if (!v) { out.textContent = "—"; out.style.color = ""; return; }
    const p = best - v; out.textContent = (p >= 0 ? "+" : "") + p.toLocaleString() + "円"; out.style.color = p >= 0 ? "#16a34a" : "#dc2626";
  });

  const TITLE0 = location.pathname.startsWith("/vi") ? "買取プライス｜iPhone・ゲーム機・ポケカの買取価格を毎時比較" : document.title;
  const CAT_JA = { phone: "スマホ・iPhone", tablet: "タブレット・iPad", game: "ゲーム機", card: "トレカ・ポケカBOX", pc: "パソコン", camera: "カメラ・レンズ", audio: "オーディオ", appliance: "家電", watch: "時計", hobby: "ホビー・フィギュア", other: "その他" };
  // ================= start
  const top = FACETS.enrich(await fetch("data/top.json" + bust).then((r) => r.json()).catch(() => []));
  const sp = new URLSearchParams(location.search);
  if (sp.get("c") && CATS[sp.get("c")]) { st.view = "cat"; st.cat = sp.get("c"); }
  if (sp.get("v") === "deals") st.view = "deals";
  if (sp.get("v") === "mine") st.view = "mine";
  if (sp.get("v") === "profit") st.view = "profit";
  if (sp.get("q")) { st.q = sp.get("q").trim().slice(0, 80); $("#q").value = st.q; }
  landQ = st.q;
  const requestedItem = sp.get("item") || "";
  if (landQ && requestedItem.includes("|") && Object.hasOwn(CATS, requestedItem.split("|", 1)[0])) landItem = requestedItem;
  applyLang();
  installPrompt();
  $("#top").innerHTML = productCards(top.slice(0, 18));
  // 🔥 thu mạnh + 📈📉 tăng/giảm mạnh (trang chủ)
  const [boost, movers] = await Promise.all([
    fetch("data/boost.json" + bust).then((r) => r.json()).catch(() => []),
    fetch("data/movers.json" + bust).then((r) => r.json()).catch(() => ({})),
  ]);
  const homeExtra = () => {
    FACETS.enrich(boost);
    $("#boostH").hidden = !boost.length;
    $("#top").innerHTML = productCards(top.slice(0, 18));
    $("#boost").innerHTML = productCards(boost.slice(0, 6));
    $("#movers").innerHTML = moversHtml(movers);
  };
  homeExtra();
  $("#lang").addEventListener("click", homeExtra);
  compactCards.addEventListener("change", () => {
    homeExtra();
    if (!st.q && st.view === "mine") renderMine();
    else if (st.q || st.view === "cat") paint(true);
  });
  desktopResults.addEventListener("change", () => {
    if (!preferredLayout && !$("#catview").hidden) paint(true);
  });
  $("#movers").addEventListener("click", (e) => { const b = e.target.closest(".mv-i"); if (b) { $("#q").value = b.dataset.q; $("#q").dispatchEvent(new Event("input", { bubbles: true })); } });
  render();
  initRecent();
})();
