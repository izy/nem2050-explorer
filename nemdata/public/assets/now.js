// "The grid right now": reads /data/live/now.json (the live panel's figures, written every 5 minutes by
// the data site's Worker from AEMO's current dispatch and unit output files) and shows a card for each region:
// price, fuel mix, demand and net imports. Under them, "Today so far" draws the chosen region's readings since
// midnight (/data/live/day/<region>/<date>.json) with the shared day chart, opening on the latest.
// Asks again every minute. Numbers are blanked, with "AEMO data delayed", whenever the Worker says so, a
// fetch fails, or the figures grow older than 20 minutes (price and demand) or 25 (the mix) while the
// page is open. The section stays hidden until the panel has figures. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const LIMITS = { price_demand: 20, mix: 25 };
  const P = window.Palette;
  const FUELS = [["coal", "Coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["wind", "Wind"], ["solar", "Solar farms"], ["battery", "Batteries"], ["other", "Other"]];
  const $ = (id) => document.getElementById(id);
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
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

  // Pointing at a part of the bar, or tapping it, names it with its share. A narrow part counts as 10 px
  // wide, so it can be hit; one that rounds to 0% is too thin to see and is left out.
  function hideTips() {
    for (const t of document.querySelectorAll(".card-tip")) t.hidden = true;
    for (const t of document.querySelectorAll(".card-bar .on")) t.classList.remove("on");
  }
  function barTip(bar, segs) {
    const tip = make("b", "card-tip");
    tip.hidden = true;
    bar.append(tip);
    const show = (e) => {
      const box = bar.getBoundingClientRect(), x = e.clientX;
      let best = null;
      for (const [seg, words] of segs) {
        const r = seg.getBoundingClientRect(), off = Math.abs(x - (r.left + r.right) / 2) - Math.max(10, r.width) / 2;
        if (off <= 0 && (!best || r.width < best.r.width)) best = { seg, words, r };
      }
      hideTips();
      if (!best) return;
      best.seg.classList.add("on");
      tip.textContent = best.words;
      tip.hidden = false;
      const half = tip.offsetWidth / 2, mid = (best.r.left + best.r.right) / 2 - box.left;
      tip.style.left = `${Math.max(half, Math.min(box.width - half, mid))}px`;
    };
    bar.addEventListener("pointermove", show);
    bar.addEventListener("pointerdown", show);
    bar.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hideTips(); });
  }
  document.addEventListener("pointerdown", (e) => { if (!e.target.closest(".card-bar")) hideTips(); });

  // A region's output by fuel, as shares of what its power stations and batteries send out: a bar, largest three named.
  // Coal is one figure, all black or all brown in any region (palette.js): the bar's colour and the words on pointing say which.
  function mixBar(m, region) {
    const kindOf = (k) => (k === "coal" ? P.coalIn(region) : k);
    const parts = FUELS.map(([k, name]) => [k, name, Math.max(0, m[k] || 0)]), all = parts.reduce((t, [, , v]) => t + v, 0);
    if (!all) return null;
    const share = (v) => (Math.round((v / all) * 100) ? `${Math.round((v / all) * 100)}%` : "under 1%");
    const bar = make("div", "card-bar"), top = parts.slice().sort((a, b) => b[2] - a[2]).filter(([, , v]) => v > 0);
    bar.setAttribute("role", "img");
    bar.setAttribute("aria-label", top.map(([k, , v]) => `${P.LABEL[kindOf(k)]} ${share(v)}`).join(", "));
    const segs = [];
    for (const [k, , v] of parts) if (v > 0) { const seg = P.paint(make("span"), kindOf(k)); seg.style.width = `${(v / all) * 100}%`; bar.append(seg); if (Math.round((v / all) * 100)) segs.push([seg, `${P.LABEL[kindOf(k)]} ${share(v)}`]); }
    barTip(bar, segs);
    // Each name stays on one line with its share; a share that rounds to 0% isn't named.
    const named = top.slice(0, 3).filter(([, , v]) => Math.round((v / all) * 100) > 0);
    return [bar, make("p", "card-top", named.map(([, name, v], i) => `${i ? name.toLowerCase() : name} ${share(v)}`.replace(/ /g, "\u00a0")).join(", "))];
  }

  // What a card's figures are measured at: the reading at the start of the interval the mix is for.
  const before = (iso) => new Date(Date.parse(`${iso}:00Z`) - 300000).toISOString().slice(0, 16);

  function render() {
    const pd = fresh("price_demand") ? data.price_demand : null, mix = fresh("mix") ? data.mix : null;
    const prices = pd ? Object.values(pd.regions).map((r) => r.price).filter((v) => v != null) : [];
    const most = prices.length > 1 && Math.max(...prices) > Math.min(...prices) ? Math.max(...prices) : null;
    let tagged = false;
    const cards = $("now-cards");
    cards.textContent = "";
    for (const [k, name] of Object.entries(REGIONS)) {
      const r = pd && pd.regions[k] ? pd.regions[k] : {}, dearest = most != null && r.price === most && !tagged;
      const card = make("li", dearest ? "card card-most" : "card"), head = make("p", "card-name", name), price = make("p", "card-price", Math.abs(r.price || 0) >= 1000 ? `${r.price < 0 ? "−" : ""}$${num(Math.abs(r.price))}` : money(r.price));
      if (dearest) { tagged = true; head.append(make("span", "card-tag", "Dearest")); }
      if (r.price != null) price.append(make("span", "card-per", "/MWh"));
      card.append(head, price, make("p", "card-cents", r.price == null ? "" : `${cents(r.price)} cents a kWh`));
      const bar = mix && mix.regions && mix.regions[k] ? mixBar(mix.regions[k], k) : null;
      if (bar) card.append(...bar);
      const rows = make("dl", "card-rows"), ni = r.net_imports;
      for (const [cls, label, v] of [["card-demand", "Demand", r.demand], ["card-net", ni == null || Math.round(ni) === 0 ? "Net imports" : ni > 0 ? "Bringing in" : "Sending out", ni == null ? null : Math.abs(ni)]]) {
        if (v == null) continue;
        const row = make("div", cls);
        row.append(make("dt", "", label), make("dd", "", `${num(v)} MW`));
        rows.append(row);
      }
      card.append(rows);
      cards.append(card);
    }
    const key = $("now-key");
    key.hidden = !mix;
    if (mix && !key.children.length) for (const k of ["black_coal", "brown_coal", "gas", "hydro", "wind", "solar", "battery"]) { const li = make("li", "", k === "hydro" ? P.hydroIn() : P.LABEL[k]); li.prepend(P.paint(make("span", "dot"), k)); key.append(li); }
    const head = $("now-headline");
    head.className = pd ? "kicker live" : "kicker";
    head.textContent = pd ? `Live from AEMO, 5 minutes to ${clock(pd.interval)}` : delayed("price_demand");
    $("now-pd-when").textContent = (pd ? `Prices are wholesale, on ${day(pd.interval)}, NEM time (AEST, no daylight saving). ` : "")
      + (mix ? `The bars are output as measured at ${clock(before(mix.interval))}. Rooftop solar isn't in them.` : "");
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
