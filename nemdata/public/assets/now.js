// "The grid right now": reads /data/live/now.json (the live panel's figures, written every 5 minutes by
// the data site's Worker from AEMO's current dispatch and unit output files) and shows each region's
// price, demand and net imports. Under it, "Today so far" draws the chosen region's readings since
// midnight (/data/live/day/<region>/<date>.json) with the shared day chart, opening on the latest.
// Asks again every minute. Numbers are blanked, with "AEMO data delayed", whenever the Worker says so, a
// fetch fails, or the figures grow older than 20 minutes (price and demand) or 25 (the mix) while the
// page is open. The section stays hidden until the panel has figures. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const LIMITS = { price_demand: 20, mix: 25 };
  const $ = (id) => document.getElementById(id);
  let data = null, region = "nsw", got = 0, today = null, shown = "";

  const num = (v, dp = 0) => (v == null ? "–" : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  // Cents a kWh from the $/MWh figure as shown (to the cent), so the two never round apart.
  const cents = (v) => {
    if (v == null) return "–";
    const c = Math.round(Math.round(Math.abs(v) * 100) / 10) / 100;
    return `${v < 0 && c > 0 ? "−" : ""}${c.toLocaleString("en-AU", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };
  const clock = (iso) => {
    if (!iso) return "–";
    const h = Number(iso.slice(11, 13)), m = iso.slice(14, 16);
    return `${h % 12 || 12}:${m} ${h < 12 ? "am" : "pm"}`;
  };
  const day = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" }).format(new Date(iso.slice(0, 10) + "T00:00:00Z"));
  const behind = (iso) => (Date.now() - (Date.parse(iso + ":00+10:00") - 5 * 60000)) / 60000;
  const fresh = (part) => data && data[part] && !data[part].delayed && data[part].interval && behind(data[part].interval) <= LIMITS[part];

  function delayed(part) {
    const p = data && data[part];
    const last = p && (p.last_good || p.interval);
    return `AEMO data delayed${last ? ` (last good figures: ${clock(last)} on ${day(last)})` : ""}.`;
  }

  function render() {
    const pd = fresh("price_demand") ? data.price_demand : null;
    // Each region's price, demand and net imports.
    const body = $("now-rows");
    body.textContent = "";
    for (const [k, name] of Object.entries(REGIONS)) {
      const r = pd && pd.regions[k] ? pd.regions[k] : {};
      const tr = document.createElement("tr");
      for (const [text, cls] of [[name, ""], [money(r.price), "num"], [num(r.demand), "num"], [r.net_imports == null ? "–" : `${r.net_imports > 0 ? "+" : r.net_imports < 0 ? "−" : ""}${num(Math.abs(r.net_imports))}`, "num"]]) {
        const td = document.createElement(cls ? "td" : "th");
        if (!cls) td.scope = "row";
        td.className = cls;
        td.textContent = text;
        tr.appendChild(td);
      }
      body.appendChild(tr);
    }
    if (pd) {
      const ps = Object.entries(pd.regions).filter(([, r]) => r.price != null).sort((a, b) => a[1].price - b[1].price);
      $("now-headline").textContent = ps.length
        ? `For the 5 minutes to ${clock(pd.interval)} (NEM time), prices ran from ${money(ps[0][1].price)} per MWh (${cents(ps[0][1].price)} cents a kWh) in ${REGIONS[ps[0][0]]} to ${money(ps[ps.length - 1][1].price)} in ${REGIONS[ps[ps.length - 1][0]]}.`
        : delayed("price_demand");
      $("now-pd-when").textContent = `AEMO's dispatch figures for the 5 minutes to ${clock(pd.interval)} on ${day(pd.interval)}, NEM time (AEST, no daylight saving). Net imports above zero: the region is importing.`;
    } else {
      $("now-headline").textContent = delayed("price_demand");
      $("now-pd-when").textContent = "";
    }
  }

  // "Today so far": the chosen region's readings since midnight, NEM time.
  const slotOf = (iso) => {
    const end = Date.parse(iso + ":00Z"), day = new Date(end - 300000).toISOString().slice(0, 10);
    return [day, Math.round((end - Date.parse(day + "T00:00:00Z")) / 300000) - 1];
  };
  const weekday = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", timeZone: "UTC" }).format(new Date(iso + "T00:00:00Z"));
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);

  async function drawToday(force) {
    for (const b of $("now-regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    const pd = data && data.price_demand, at = pd && (pd.interval || pd.last_good);
    if (!at) return;
    const [date] = slotOf(at), key = `${region}/${date}/${at}`;
    if (!force && key === shown) return;
    let d = null;
    try {
      const r = await fetch(`/data/live/day/${region}/${date}.json`, { cache: "no-store" });
      if (r.ok) d = await r.json();
      else if (r.body) r.body.cancel();
    } catch (e) { d = null; }
    let upTo = -1, first = -1;
    if (d) for (let i = 0; i < d.price.length; i += 1) if (d.price[i] != null) { upTo = i; if (first < 0) first = i; }
    // Until the day's file reaches back to midnight or holds 2 hours of readings, a message stands in for
    // the chart, so it never shows a sliver.
    const count = d ? d.price.filter((v) => v != null).length : 0;
    const filling = upTo < 0 || (first > 1 && count < 24);
    const wait = filling ? "Filling in today's figures from midnight, back in a few minutes."
      : first > 1 ? `No readings before ${window.DayChart.clock(first)} on this day.` : "";
    $("today-wait").textContent = wait;
    $("today-wait").hidden = !wait;
    $("today-figure").hidden = filling;
    $("today-summary").hidden = filling;
    $("today-csv").parentElement.hidden = filling;
    if (filling) { shown = ""; return; }
    const sameDay = shown.split("/").slice(0, 2).join("/") === `${region}/${date}`;
    if (today && sameDay) today.update(d, upTo); else today.show(d, { open: "latest", upTo });
    shown = key;
    const clockAt = window.DayChart.clock(upTo);
    $("today-label").textContent = `${date === marketToday() ? "Today" : weekday(date)}, to ${clockAt}`;
    $("today-summary").textContent = `${REGIONS[region]}, ${date === marketToday() ? "today" : weekday(date)} from midnight to ${clockAt}, NEM time: `
      + (d.rooftop_solar ? `rooftop solar as AEMO estimates it each half hour, to ${window.DayChart.clock(slotOf(d.rooftop_solar.to)[1])} so far; ` : "")
      + (d.output_minutes === 5 ? "each 5-minute price, demand, net imports and output by fuel, as AEMO's current figures gave them."
        : "each 5-minute price, demand and net imports, and output by fuel about every 10 minutes, as AEMO's current figures gave them.");
    const [head, rows] = window.DayChart.csvOf(d, upTo, date);
    window.DayChart.offerCsv("today-csv", `nem-${region}-${date}-so-far.csv`, head, rows);
  }

  async function load() {
    try {
      const r = await fetch("/data/live/now.json", { cache: "no-store" });
      if (r.status === 404 && !got) return;  // the panel has no figures yet: stay hidden
      if (!r.ok) throw new Error(String(r.status));
      data = await r.json();
      got = Date.now();
      $("now").hidden = false;
    } catch (e) {
      data = data ? { ...data, price_demand: { delayed: true, last_good: data.price_demand && (data.price_demand.interval || data.price_demand.last_good) },
        mix: { delayed: true, last_good: data.mix && (data.mix.interval || data.mix.last_good) } } : null;
    }
    if (data) { render(); drawToday(false); }
  }

  function start() {
    for (const [k, name] of Object.entries(REGIONS)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = k.toUpperCase(); b.title = name;
      b.onclick = () => { region = k; drawToday(true); };
      $("now-regions").appendChild(b);
    }
    today = window.DayChart.create({ chart: "today-chart", howto: "today-howto-now", slider: "today-t", peak: "today-peak", latest: "today-latest", time: "today-time",
      rows: "today-rows", price: "today-price", demand: "today-demand", imports: "today-imports", charging: "today-charging", note: "today-note", fuelkey: "today-fuelkey" },
    { step: 3, back: 3, notYet: true });
    // "Earlier days, below": the day view for the same region.
    $("today-back").onclick = (e) => { e.preventDefault(); location.hash = `${region}/`; $("day-view").scrollIntoView(); };
    load();
    setInterval(load, 60000);
  }

  start();
})();
