// The colours of fuels and interconnectors, in one place for every page: the standard ones in the NEM. The share pictures
// (scripts/display/images.py) keep the same colours. A kind the records behind a chart give as one figure for two kinds is
// striped in both kinds' colours, never split; a colour too dark for the page's ground keeps its colour and gets a thin light
// edge. Used as window.Palette; no other site is contacted.
(() => {
  const COLOUR = {
    brown_coal: "#8B4513", black_coal: "#666666", gas: "#FFA500", diesel: "#FF6600", biomass: "#FFA500", hydro: "#4682B4",
    wind: "#008000", solar: "#FFFF00", rooftop: "#FFF799", battery: "#00FFFF", battery_charging: "#009999",
    pumped_hydro: "#473593", pumping: "#66C2C2", load: "#06C2C2",
    basslink: "#600060",   // as a price setter: the same colour as its link below
    other: "#B9C2C8",      // no standard colour: a light grey, well clear of black coal's
  };
  const LINK = {
    "n-q-mnsp1": "#ff69b4", "nsw1-qld1": "#9f339f", "t-v-mnsp1": "#600060", "v-s-mnsp1": "#dd99dd", "v-sa": "#A050A0",
    "vic1-nsw1": "#C080C0", "nsw1-sa1": "#E6D6E6",
  };
  // Two kinds in one figure.
  const BOTH = { coal: ["black_coal", "brown_coal"], charging: ["battery_charging", "pumping"] };
  const LABEL = {
    coal: "Coal", black_coal: "Black coal", brown_coal: "Brown coal", gas: "Gas", hydro: "Hydro", pumped_hydro: "Pumped hydro generating",
    diesel: "Diesel", biomass: "Biomass", other: "Other", battery: "Batteries generating", wind: "Wind", solar: "Solar farms", rooftop: "Rooftop solar",
    charging: "Charging and pumping", battery_charging: "Batteries charging", pumping: "Pumped hydro pumping", load: "Other loads", basslink: "Basslink",
  };
  const GROUND = "#0d0f10", NS = "http://www.w3.org/2000/svg";

  // What a region's one figure for coal, and for power taken from the grid, is made of, from AEMO's registration records. Every
  // coal station in New South Wales and Queensland burns black coal; in Victoria and South Australia, brown. Only New South
  // Wales and Queensland have pumped hydro pumps; their first batteries began in the months below. Tasmania has had neither: its
  // one figure, in 2022, is a data centre. Change these when a pump or a battery registers where there was none.
  const COAL = { nsw: "black_coal", qld: "black_coal", vic: "brown_coal", sa: "brown_coal" };
  const TAKES = { nsw: "charging", qld: "charging", vic: "battery_charging", sa: "battery_charging", tas: "load" };
  const FIRST_BATTERY = { nsw: "2021-10", qld: "2021-07" };
  const short = (region) => String(region || "").toLowerCase().replace(/1$/, "");
  const coalIn = (region) => COAL[short(region)] || "coal";
  // `to`: the last day the figure covers (YYYY-MM-DD).
  const takesIn = (region, to) => {
    const r = short(region), from = FIRST_BATTERY[r];
    return from && to && to.slice(0, 7) < from ? "pumping" : TAKES[r] || "charging";
  };
  // Hydro's figure includes what pumped hydro sends out, where there is any.
  const hydroIn = (region) => (["vic", "sa", "tas"].includes(short(region)) ? "Hydro" : "Hydro (incl. pumped)");

  // A kind's colour, or both of them; a colour given as itself (a region's line) stands.
  const colours = (kind) => (BOTH[kind] || [kind]).map((k) => (k[0] === "#" ? k : COLOUR[k] || LINK[k] || COLOUR.other));
  const light = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((a, c, i) => a + c * [0.2126, 0.7152, 0.0722][i], 0);
  const contrast = (a, b) => { const [x, y] = [light(a), light(b)]; return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // Under 3 to 1 against what it's drawn on, a shape needs an edge.
  const dark = (kind, ground = GROUND) => colours(kind).every((c) => contrast(c, ground) < 3);

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }
  // A kind's fill in a chart: its colour, or stripes of both (a 6 px tile at 45 degrees, half each).
  function fill(svg, kind) {
    const [a, b] = colours(kind);
    if (!b) return a;
    const id = `${svg.id || "chart"}-both-${kind}`;
    if (![...svg.querySelectorAll("pattern")].some((p) => p.id === id)) {
      const pat = el("pattern", { id, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, svg.querySelector("defs") || el("defs", {}, svg));
      el("rect", { width: 6, height: 6, fill: a }, pat);
      el("rect", { width: 3, height: 6, fill: b }, pat);
    }
    return `url(#${id})`;
  }
  // A bar or a part of one. A dark kind's edge goes all round, or only above and below where bars are too narrow for that.
  function bar(svg, kind, { x, y, width, height, ...rest }) {
    const f = (v) => Number(v).toFixed(2);
    const r = el("rect", { x: f(x), y: f(y), width: f(width), height: f(height), fill: fill(svg, kind), ...rest }, svg);
    if (dark(kind) && width > 0 && height > 0) {
      if (width >= 8 && height >= 3) el("rect", { x: f(x + 0.5), y: f(y + 0.5), width: f(width - 1), height: f(height - 1), class: "edge", "stroke-width": 1 }, svg);
      else el("path", { d: `M${f(x)},${f(y)}h${f(width)}M${f(x)},${f(y + height)}h${f(width)}`, class: "edge", "stroke-width": 1 }, svg);
    }
    return r;
  }
  // A line: over a light edge where it's dark; a figure for two kinds is dashed in both kinds' colours.
  function line(svg, kind, d, { width = 2, ground = GROUND, ...rest } = {}) {
    const [a, b] = colours(kind), base = { d, fill: "none", "stroke-linejoin": "round" };
    if ([a, b || a].some((c) => dark(c, ground))) el("path", { ...base, class: "edge", "stroke-width": width + 1.2 }, svg);
    const p = el("path", { ...base, stroke: a, "stroke-width": width, ...rest }, svg);
    if (b) el("path", { ...base, stroke: b, "stroke-width": width, "stroke-dasharray": "7 7" }, svg);
    return p;
  }
  // An HTML element in a kind's colour: a key's or a table's swatch, or a part of a bar.
  function paint(e, kind, ground) {
    const [a, b] = colours(kind);
    e.style.background = b ? `repeating-linear-gradient(45deg, ${a} 0 3px, ${b} 3px 6px)` : a;
    e.classList.toggle("edged", dark(kind, ground));
    return e;
  }
  function swatch(kind, asLine = false, ground = GROUND) {
    const s = document.createElement("span");
    s.className = asLine ? "sw sw-line" : "sw";
    return paint(s, kind, ground);
  }

  window.Palette = { COLOUR, LINK, BOTH, LABEL, GROUND, coalIn, takesIn, hydroIn, colours, contrast, dark, fill, bar, line, paint, swatch };
})();
