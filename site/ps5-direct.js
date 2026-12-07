(() => {
  const panel = document.querySelector("#ps5-direct");
  if (!panel) return;
  const list = panel.querySelector("ul");
  const ttl = 30 * 60 * 1000;
  const yen = new Intl.NumberFormat("ja-JP");
  const japan = new Intl.DateTimeFormat("vi-VN", {
    timeZone: "Asia/Tokyo", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"
  });
  let shown = "";
  let last = [];

  function paint() {
    const now = Date.now();
    const fresh = last.filter(offer => {
      const age = now - Date.parse(offer.checked_at);
      return age >= 0 && age < ttl && Number.isInteger(offer.price) && offer.price > 0 && /^https:\/\//.test(offer.url);
    });
    const signature = JSON.stringify(fresh);
    if (signature === shown) return;
    shown = signature;
    list.replaceChildren(...fresh.map(offer => {
      const row = document.createElement("li");
      const link = document.createElement("a");
      link.href = offer.url;
      link.rel = "noopener nofollow";
      link.target = "_blank";
      link.textContent = `${offer.shop} · ${offer.model} · ${yen.format(offer.price)}円 ↗`;
      const time = document.createElement("time");
      time.dateTime = offer.checked_at;
      time.textContent = `Xác nhận ${japan.format(new Date(offer.checked_at))} JST`;
      row.append(link, time);
      return row;
    }));
    panel.hidden = fresh.length === 0;
  }

  async function refresh() {
    if (document.hidden) return;
    try {
      const response = await fetch(`/data/ps5-direct.json?t=${Math.floor(Date.now() / 60000)}`);
      if (response.ok) {
        const data = await response.json();
        last = Array.isArray(data.offers) ? data.offers : [];
      }
    } catch {
      // Keep the latest successful read until the confirmation expires.
    }
    paint();
  }

  refresh();
  setInterval(refresh, 60000);
  document.addEventListener("visibilitychange", refresh);
})();
