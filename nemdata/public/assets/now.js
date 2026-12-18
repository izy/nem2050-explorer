// "The grid right now": reads /data/live/now.json (the live panel's figures, written every 5 minutes by
// the data site's Worker from AEMO's current dispatch and unit output files) and shows each region's
// price, demand and net imports, and one region's grid-scale generation by fuel. Asks again every minute.
// Numbers are blanked, with "AEMO data delayed", whenever the Worker says so, a fetch fails, or the
// figures grow older than 10 minutes (price and demand) or 25 (the mix) while the page is open. The
// section stays hidden until the panel has figures. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const FUELS = [["coal", "Coal", "#e76624"], ["gas", "Gas", "#00a888"], ["hydro", "Hydro", "#0aac23"], ["other", "Other", "#8a8f93"],
    ["battery", "Batteries", "#9887ef"], ["wind", "Wind", "#338ced"], ["solar", "Solar farms", "#d28e05"]];
  const LIMITS = { price_demand: 10, mix: 25 };
  const $ = (id) => document.getElementById(id);
  let data = null, region = "nsw", got = 0;

  const num = (v, dp = 0) => (v == null ? "–" : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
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
    const pd = fresh("price_demand") ? data.price_demand : null, mix = fresh("mix") ? data.mix : null;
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
        ? `For the 5 minutes to ${clock(pd.interval)} (NEM time), prices ran from ${money(ps[0][1].price)} per MWh in ${REGIONS[ps[0][0]]} to ${money(ps[ps.length - 1][1].price)} in ${REGIONS[ps[ps.length - 1][0]]}.`
        : delayed("price_demand");
      $("now-pd-when").textContent = `AEMO's dispatch figures for the 5 minutes to ${clock(pd.interval)} on ${day(pd.interval)}, NEM time (AEST, no daylight saving). Net imports above zero: the region is importing.`;
    } else {
      $("now-headline").textContent = delayed("price_demand");
      $("now-pd-when").textContent = "";
    }
    // One region's generation by fuel.
    for (const b of $("now-regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    const bar = $("now-mix"), legend = $("now-legend");
    bar.textContent = ""; legend.textContent = "";
    const m = mix && mix.regions[region];
    if (!m) {
      $("now-mix-when").textContent = delayed("mix");
      $("now-charging").textContent = "";
      bar.setAttribute("aria-label", "No figures");
      return;
    }
    const total = FUELS.reduce((a, [k]) => a + (m[k] || 0), 0);
    const words = [];
    for (const [k, label, colour] of FUELS) {
      const share = total > 0 ? (100 * (m[k] || 0)) / total : 0;
      if (share >= 0.5) {
        const seg = document.createElement("span");
        seg.className = "now-seg";
        seg.style.width = `${share.toFixed(2)}%`;
        seg.style.background = colour;
        seg.title = `${label} ${num(share)}%`;
        bar.appendChild(seg);
      }
      if ((m[k] || 0) >= 0.5) {
        const li = document.createElement("li"), sw = document.createElement("span");
        sw.className = "sw";
        sw.style.background = colour;
        li.append(sw, `${label} ${num(share)}% (${num(m[k])} MW)`);
        legend.appendChild(li);
        words.push(`${label.toLowerCase()} ${num(share)}%`);
      }
    }
    bar.setAttribute("aria-label", `${REGIONS[region]}, grid-scale generation without rooftop solar: ${words.join(", ")}`);
    $("now-charging").textContent = m.charging < -0.5 ? `Batteries charging and hydro pumping: ${num(-m.charging)} MW.` : "";
    $("now-mix-when").textContent = `Measured at each unit at ${clock(mix.interval)}, NEM time: shares of grid-scale generation in ${REGIONS[region]}, without rooftop solar.`
      + (mix.units_left_out ? ` ${mix.units_left_out} newly listed unit${mix.units_left_out === 1 ? " isn't" : "s aren't"} counted yet.` : "");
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
    if (data) render();
  }

  function start() {
    for (const [k, name] of Object.entries(REGIONS)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = k.toUpperCase(); b.title = name;
      b.onclick = () => { region = k; if (data) render(); };
      $("now-regions").appendChild(b);
    }
    load();
    setInterval(load, 60000);
  }

  start();
})();
