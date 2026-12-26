// The shared footer's "last updated" line (scripts/shared_chrome.py writes the header and footer on both
// sites): read from the JSON file the footer names (data-src), giving when its figures were built and,
// where the file says, the newest day of AEMO's records on hand. On the data site it also reads the latest
// automatic audit (data-audit): if a check failed, the footer says so and links to What we publish, whose
// "Checks" list (#audit-checks) it fills in: one line when all passed, else the ones that didn't. No other site is contacted.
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
  if (!el.dataset.audit) return;
  const LABELS = { coverage: "Every day accounted for", balance: "Output, imports and charging balance with demand",
    limits: "Prices within the floor and the cap (flows past their limits are recorded)", nulls: "Missing figures only where AEMO's records have none",
    agreement: "The files agree with each other", recomputed: "Random days rebuilt from AEMO's raw files match",
    independent: "Key prices recalculated from AEMO's raw files by separate code match",
    qed: "Output by fuel against AEMO's quarterly report", monthly: "Monthly prices match the days",
    long_periods: "Long periods match the days", aer: "Weighted prices against the AER's",
    statistics: "Unit and company figures match their bids", price_setters: "Who set the price is on file for every month AEMO has published",
    rebids: "Rebids lead to AEMO's own final bids", change: "What AEMO's files did, recorded each day" };
  const RECORDED = new Set(["change"]);  // kept as a record, not passed or failed
  fetch(el.dataset.audit).then((r) => (r.ok ? r.json() : null)).then((a) => {
    if (!a || !a.checks) return;
    const when = a.built_at && !Number.isNaN(Date.parse(a.built_at)) ? day(nem(a.built_at)) : "";
    if (a.pass === false) {
      const p = document.createElement("p"), link = document.createElement("a");
      p.className = "auditnote";
      link.href = "https://nemdata.gencost2050.au/publish#checks";
      link.textContent = "What we publish";
      p.append(`The latest automatic check of these files${when ? `, on ${when},` : ""} found something to look into; see `, link, ".");
      el.after(p);
    }
    // What we publish: one line when every check passed; otherwise the ones that didn't.
    const list = document.getElementById("audit-checks");
    if (!list) return;
    list.textContent = "";
    const failed = Object.entries(a.checks).filter(([name, c]) => !RECORDED.has(name) && !c.pass);
    if (!failed.length) {
      const li = document.createElement("li");
      li.textContent = `All passed${when ? ` on ${when}` : ""}.`;
      list.appendChild(li);
    }
    for (const [name] of failed) {
      const li = document.createElement("li");
      li.textContent = `${LABELS[name] || name}: not passed${when ? ` on ${when}` : ""}; being looked into.`;
      li.className = "failed";
      list.appendChild(li);
    }
  }).catch(() => {});
})();
