// "How to read this chart": the closed line under each of the data site's charts. Its steps are written in the
// page; the last, "On the chart now", gives the figures the chart is showing. A page's own script fills it with
// window.howto(id, text) as its slider moves; where a page doesn't, the step copies the chart's summary
// (the element named by data-summary), which the page writes from the same figures. Loaded before the page's
// own script. No other site is contacted.
(() => {
  window.howto = (id, text) => {
    const out = document.getElementById(id);
    if (!out) return;
    out.textContent = text || "";
    if (out.parentElement) out.parentElement.hidden = !text;
  };
  const watch = () => {
    for (const d of document.querySelectorAll("details.howto[data-summary]")) {
      const src = document.getElementById(d.dataset.summary), out = d.querySelector(".howto-now");
      if (!src || !out) continue;
      const copy = () => window.howto(out.id, src.textContent.trim().replace(/^Chart:\s*/, ""));
      new MutationObserver(copy).observe(src, { childList: true, characterData: true, subtree: true });
      copy();
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watch);
  else watch();
})();
