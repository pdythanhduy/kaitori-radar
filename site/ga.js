// Thống kê lượt xem & hành động.
// - Cloudflare Web Analytics: lượt tải trang (không cookie).
// - Sự kiện ẩn danh (tìm gì, bấm sang tiệm nào…) gửi về worker kaitori-push → Cloudflare Analytics Engine.
//   Không cookie, không lưu IP, không định danh người dùng. Báo cáo: marketing/events_report.py
// - Google Analytics 4 (tuỳ chọn): dán Measurement ID vào GA_ID nếu muốn bật thêm.
(function () {
  var GA_ID = "";
  var EV_URL = "https://kaitori-push.thanhduy8vn.workers.dev/ev";
  var CF_TOKEN = "0ed70a31538b456293c208bf5f799cfb";  // Cloudflare Web Analytics (mã công khai, không cookie)
  var live = location.hostname === "kaitoriprice.com";
  // chủ web: mở kaitoriprice.com/?me=1 một lần trên mỗi máy → máy đó không bị đếm nữa (?me=0 để bật lại)
  try {
    var me = new URLSearchParams(location.search).get("me");
    if (me === "1") { localStorage.setItem("kp_me", "1"); alert("✓ Máy này sẽ không bị đếm vào lượt truy cập nữa"); }
    if (me === "0") localStorage.removeItem("kp_me");
    if (localStorage.getItem("kp_me") === "1") live = false;
  } catch (e) {}
  // 21/12: bot chạy JS (trình duyệt tự động / crawler) không tính là người xem
  try { if (navigator.webdriver || /bot|crawl|spider|slurp|headless|lighthouse|preview|scrap/i.test(navigator.userAgent || "")) live = false; } catch (e) {}
  if (/[?&]evdebug=1/.test(location.search)) live = true;  // thử trên máy local

  function lang() { try { return localStorage.getItem("lang") || (location.pathname.indexOf("/vi") === 0 ? "vi" : "ja"); } catch (e) { return ""; } }
  function cut(v, n) { return v == null ? "" : String(v).slice(0, n || 100); }
  var sent = 0;
  function beacon(name, p) {
    if (!live || sent > 200) return; sent++;   // chặn spam: tối đa 200 sự kiện mỗi lần mở trang
    p = p || {};
    var a = p.search_term || p.shop || p.program || p.step || p.item || p.tab || p.platform || "";
    var b = p.item && a !== p.item ? p.item : p.value || p.n || "";
    var body = JSON.stringify({ e: cut(name, 40), a: cut(a), b: cut(b), p: cut(location.pathname, 60), l: lang() });
    try {
      if (navigator.sendBeacon) navigator.sendBeacon(EV_URL, new Blob([body], { type: "text/plain" }));
      else fetch(EV_URL, { method: "POST", body: body, keepalive: true, mode: "no-cors" });
    } catch (e) {}
  }
  window.kpTrack = function (name, params) { beacon(name, params); if (window.gtag) window.gtag("event", name, params || {}); };
  // Dấu bấm chỉ dùng trong tab hiện tại, được xoá ngay khi trang kết quả đọc.
  var qpickKey = "kp_qpick_18";
  function isQpick18Result() {
    return location.pathname === "/vi/" &&
      new URLSearchParams(location.search).get("q") === "iPhone 18 Pro Max";
  }
  var qpick18Active = false;
  try {
    var qpickAt = Number(sessionStorage.getItem(qpickKey));
    if (qpickAt) sessionStorage.removeItem(qpickKey);
    if (qpickAt && Date.now() - qpickAt < 60000 && isQpick18Result()) {
      qpick18Active = true;
      beacon("qpick_18_open");
    }
  } catch (e) {}
  window.kpPage = function () {
    if (qpick18Active && !isQpick18Result()) qpick18Active = false;
    if (window.gtag) window.gtag("event", "page_view", { page_location: location.href, page_title: document.title });
  };

  if (CF_TOKEN && live && location.hostname === "kaitoriprice.com") {
    var cf = document.createElement("script");
    cf.defer = true; cf.src = "https://static.cloudflareinsights.com/beacon.min.js";
    cf.setAttribute("data-cf-beacon", JSON.stringify({ token: CF_TOKEN, spa: true }));
    document.head.appendChild(cf);
  }

  // vào web từ link có ?q= (thường là link trong bài Facebook) → biết link nào kéo người vào
  try {
    var q0 = new URLSearchParams(location.search).get("q");
    var ref = document.referrer ? new URL(document.referrer).hostname.replace(/^(www|m|l|lm)\./, "") : "";
    if (ref === location.hostname) ref = "";
    // 14/12 (cố vấn GPT): link chia sẻ/X có utm_source → ghi nguồn "utm:share" khi trình duyệt không gửi referrer (LINE, app)
    var us = new URLSearchParams(location.search).get("utm_source");
    if (q0 || ref || us) beacon("land", { search_term: q0 || "(trang chủ)", value: ref || (us ? "utm:" + us.slice(0, 20) : "(trực tiếp)") });
    // 07/11/2026: điểm bỏ đi — khi rời trang (đóng tab/chuyển app), người vào từ link đã làm gì và ở bao lâu
    if (q0 || ref) {
      var t0 = Date.now(), act = "none", done = false;
      document.addEventListener("click", function (e) {
        var s = e.target.closest && e.target.closest("a.sh, .pt a, a.sbest, a[rel~=sponsored]");
        act = s ? "shop" : act === "shop" ? "shop" : "click";
      }, true);
      addEventListener("scroll", function () { if (act === "none") act = "scroll"; }, { passive: true, once: true });
      document.addEventListener("keydown", function () { if (act !== "shop") act = "click"; }, true);  // gõ tìm cũng là có tương tác
      var fin = function () {
        if (done) return; done = true;
        var s = (Date.now() - t0) / 1000;
        beacon("land_exit", { step: act, value: s < 5 ? "<5s" : s < 15 ? "5-15s" : s < 60 ? "15-60s" : "60s+" });
      };
      addEventListener("pagehide", fin);
      document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") fin(); });
    }
  } catch (e) {}

  // tỉ lệ quay lại: trên máy chỉ lưu ngày vào gần nhất + số ngày đã vào; gửi đi chỉ nhóm "lần đầu / cách mấy ngày" (không ID)
  try {
    var td = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10);
    var lv = localStorage.getItem("kp_lastday"), nd = +(localStorage.getItem("kp_days") || 0) + 1;
    var campaign = new URLSearchParams(location.search);
    if (live && location.pathname === "/guide/pokeca-box-kaitori/" &&
      campaign.get("utm_source") === "line_openchat" && campaign.get("utm_campaign") === "pokeca_jp_7d" &&
      !localStorage.getItem("kp_pokeca_line_7d")) {
      localStorage.setItem("kp_pokeca_line_7d", "1");
      beacon("pokeca_line_visit", { step: lv ? "returning" : "new" });
    }
    if (lv !== td) {
      var gap = lv ? Math.round((Date.parse(td) - Date.parse(lv)) / 864e5) : -1;
      beacon("visit", { step: gap < 0 ? "new" : gap <= 1 ? "1d" : gap <= 7 ? "2-7d" : "8d+", value: lv ? (nd >= 6 ? "6+" : String(nd)) : "1" });
      // 06/12: nhóm đã lưu món ♥ (kp_mine.watch) → gửi thêm 1 sự kiện riêng để so tỉ lệ quay lại 7 ngày với nhóm chưa lưu
      try { var mw = JSON.parse(localStorage.getItem("kp_mine") || "{}").watch || {}; if (Object.keys(mw).length) beacon("visit_w", { step: gap < 0 ? "new" : gap <= 1 ? "1d" : gap <= 7 ? "2-7d" : "8d+" }); } catch (e2) {}
      localStorage.setItem("kp_lastday", td); localStorage.setItem("kp_days", lv ? nd : 1);
      // 21/12 (cố vấn GPT): 'visit_q' = lượt thật — trang hiện ≥3 giây hoặc có chạm/cuộn/gõ; chạy song song với 'visit' để so (bot US 20–21/12)
      (function (st) {
        var sent = false, tm = null;
        function q() { if (sent) return; sent = true; beacon("visit_q", { step: st }); }
        // 27/12: bot gắn JP vẫn qua mốc 3s (16/29 lượt 'visit_q' mới ở '/') → thêm 'visit_h' chỉ khi có chạm/cuộn/gõ thật để so
        var hs = false; function h(ev) { if (hs || (ev && ev.isTrusted === false)) return; hs = true; beacon("visit_h", { step: st }); }
        ["pointerdown", "scroll", "keydown", "touchstart"].forEach(function (ev) { addEventListener(ev, h, { once: true, passive: true }); });
        function arm() { clearTimeout(tm); if (document.visibilityState === "visible") tm = setTimeout(q, 3000); }
        ["pointerdown", "scroll", "keydown"].forEach(function (ev) { addEventListener(ev, q, { once: true, passive: true }); });
        document.addEventListener("visibilitychange", arm); arm();
      })(gap < 0 ? "new" : gap <= 1 ? "1d" : gap <= 7 ? "2-7d" : "8d+");
    }
  } catch (e) {}

  // bấm sang trang tiệm / link affiliate / mã giới thiệu (dùng chung cho app và trang tĩnh /p/)
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
    if (a.dataset.osakaAction) {
      var branch = a.closest("[data-osaka-shop]");
      var box = a.closest("[data-osaka-box]");
      if (branch) return window.kpTrack((box ? "osaka_box_" : "osaka_") + a.dataset.osakaAction,
        { shop: branch.dataset.osakaShop, item: box?.dataset.osakaBox });
    }
    var card = a.closest(".card"), item = card ? (card.querySelector(".c-name") || {}).textContent : (document.querySelector("h1") || {}).textContent;
    if (/sponsored/.test(a.rel)) return window.kpTrack("affiliate_click", { program: a.textContent.replace("→", "").trim(), item: (item || "").trim().slice(0, 100) });
    var shop = a.matches("a.sh") ? (a.querySelector(".sn b") || {}).textContent : (a.closest(".pt") && a.host && a.host !== location.host) ? a.textContent : a.matches(".sbest") ? (a.querySelector("b") || {}).textContent : "";
    if (shop) {
      if (qpick18Active && a.closest("#list") && isQpick18Result()) {
        qpick18Active = false;
        beacon("qpick_18_shop", { shop: shop.trim() });
      }
      return window.kpTrack("shop_click", { shop: shop.trim(), item: (item || "").trim().slice(0, 100) });
    }
    if (a.closest(".pt") && /^\/p\//.test(a.getAttribute("href") || "")) return window.kpTrack("guide_item", { item: a.textContent.trim().slice(0, 100) });  // 04/12: bấm mẫu trong bảng trang hướng dẫn (trước bị ghi nhầm là shop_click)
    if (a.closest("#qpick")) {
      if (live && location.pathname === "/vi/" && a.hasAttribute("data-qpick-18") &&
          !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) {
        try { sessionStorage.setItem(qpickKey, String(Date.now())); } catch (err) {}
      }
      return window.kpTrack("qpick_click", { item: a.textContent.trim() });
    }
    if (/\/guide\//.test(a.getAttribute("href") || "")) window.kpTrack("guide_click", { item: a.getAttribute("href") });
  }, true);

  // ghi chú quyền riêng tư ở chân trang
  addEventListener("DOMContentLoaded", function () {
    var f = document.querySelector("footer .wrap") || document.querySelector("footer"); if (!f) return;
    var root = document.documentElement;
    var p = document.createElement("p"); p.className = "small"; p.id = "privacyNote";
    function updatePrivacyNote() {
      var vi = /^vi\b/.test(root.lang);
      p.textContent = GA_ID
        ? (vi ? "Trang dùng Google Analytics (cookie) để thống kê lượt xem ẩn danh." : "当サイトはアクセス解析にGoogle アナリティクス（Cookie）を使用しています。個人を特定する情報は収集しません。")
        : (vi ? "Trang thống kê ẩn danh (từ khoá, lượt bấm, lần đầu hay quay lại), không dùng cookie, không thu thập thông tin cá nhân. Món bạn đã xem và ngày vào gần nhất chỉ lưu trên máy bạn." : "当サイトはCookieを使わない匿名のアクセス解析（検索語・クリック数・初回/再訪の集計）を行っています。個人を特定する情報は収集しません。閲覧した商品と前回の訪問日はお使いの端末内にのみ保存されます。");
    }
    updatePrivacyNote();
    f.appendChild(p);
    if (document.getElementById("lang")) {
      new MutationObserver(updatePrivacyNote).observe(root, { attributes: true, attributeFilter: ["lang"] });
    }
    var summary = document.querySelector("[data-vi-summary]");
    if (summary) {
      var chosen = new URLSearchParams(location.search).get("lang");
      summary.hidden = (chosen || lang()) !== "vi";
    }
  });

  if (!GA_ID || !live) return;  // GA chỉ bật khi có GA_ID, trên web thật
  var s = document.createElement("script");
  s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id=" + GA_ID;
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  // trang chủ là app 1 trang: app.js tự gửi page_view mỗi khi đổi nhóm/tìm kiếm; trang /p/ /c/ gửi tự động
  var app = location.pathname === "/" || location.pathname === "/index.html" || location.pathname.indexOf("/vi") === 0;
  window.gtag("config", GA_ID, { send_page_view: !app });
})();
