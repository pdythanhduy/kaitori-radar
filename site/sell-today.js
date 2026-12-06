(() => {
  const panel = document.querySelector("#sell-today");
  if (!panel) return;

  const product = panel.dataset.product;
  const list = panel.querySelector(".sell-list");
  const summary = panel.querySelector("[data-sell-summary]");
  const picker = panel.querySelector("[data-sell-picker]");
  const yen = new Intl.NumberFormat("ja-JP");
  const offers = Array.from(list.children, (row) => {
    const price = row.querySelector("[data-sell-price]");
    return {
      row, price, original: price.textContent, colors: JSON.parse(row.dataset.colors),
      status: row.querySelector("[data-sell-status]"),
    };
  });

  if (picker) {
    picker.hidden = false;
    picker.querySelector("select").addEventListener("change", (event) => {
      const color = event.target.value;
      const sorted = color ? [...offers].sort((a, b) => (b.colors[color] ?? 0) - (a.colors[color] ?? 0)) : offers;
      let known = 0;
      for (const offer of sorted) {
        const amount = color ? offer.colors[color] : undefined;
        const confirmed = amount !== undefined;
        if (confirmed) known++;
        offer.price.textContent = confirmed ? `${yen.format(amount)}円` : offer.original;
        offer.status.hidden = !color;
        offer.status.textContent = confirmed ? "Giá tiệm niêm yết cho màu này" : "Chưa rõ giá màu này · giá tham khảo";
        list.append(offer.row);
      }
      summary.hidden = !color;
      summary.textContent = `${known}/${offers.length} tiệm có giá cho màu này. Các giá chưa rõ nằm cuối danh sách.`;
    });
  }

  panel.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-sell-action]");
    if (!link) return;
    const shop = link.closest("[data-shop]").dataset.shop;
    window.kpTrack?.(`sell_today_${link.dataset.sellAction}`, { shop, item: product });
  });

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      window.kpTrack?.("sell_today_view", { item: product });
      observer.disconnect();
    });
    observer.observe(panel.querySelector("h2"));
  }
})();
