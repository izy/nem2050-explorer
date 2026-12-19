// The shared footer's "last updated" line (scripts/shared_chrome.py writes the header and footer on both
// sites): read from the JSON file the footer names (data-src), giving when its figures were built and,
// where the file says, the newest day of AEMO's records on hand. No other site is contacted.
"use strict";
(() => {
  const el = document.getElementById("updated");
  if (!el || !el.dataset.src) return;
  const nem = (iso) => new Date(Date.parse(iso) + 10 * 3600e3);  // NEM time: AEST, no daylight saving
  const day = (d) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(d);
  const time = (d) => { const h = d.getUTCHours(), m = d.getUTCMinutes(); return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };
  fetch(el.dataset.src).then((r) => (r.ok ? r.json() : null)).then((j) => {
    if (!j) return;
    const built = j.built_at, parts = [];
    if (built && !Number.isNaN(Date.parse(built))) parts.push(`Data last updated ${day(nem(built))} at ${time(nem(built))} (NEM time)`);
    if (j.latest_day) parts.push(`AEMO's records on hand to ${day(new Date(`${j.latest_day}T00:00:00Z`))}`);
    if (j.results_date) parts.push(`Results last updated ${day(new Date(`${j.results_date}T00:00:00Z`))}`);
    if (parts.length) el.textContent = `${parts.join("; ")}.`;
  }).catch(() => {});
})();
