// The colours of the pictures that go with replies on X: the ones in common use for the National Electricity Market, for each
// fuel and interconnector, exactly as they are there. Batteries and pumped hydro each have one for generating and another for
// charging or pumping, and are always shown apart.
import { PART_OF } from "./more/fuel_parts.js";

export const BACK = "#0f1113";      // every picture's background
export const LOAD = "#06C2C2";      // demand
// The bands of a stack of generation, from the bottom up: name, words, colour. Gas and biomass share an orange, so biomass is striped.
export const BANDS = [["brown_coal", "Brown coal", "#8B4513"], ["black_coal", "Black coal", "#666666"], ["gas", "Gas", "#FFA500"], ["biomass", "Biomass", "#FFA500"], ["diesel", "Diesel and kerosene", "#FF6600"], ["hydro", "Hydro", "#4682B4"],
  ["pumped_hydro", "Pumped hydro", "#473593"], ["other", "Other", "#8a8f93"], ["battery", "Batteries", "#00FFFF"], ["wind", "Wind", "#008000"], ["solar", "Solar farms", "#FFFF00"], ["rooftop", "Rooftop solar", "#FFF799"],
  ["imports", "Net imports from other states", "#b79cf2"]];   // imports and exports: only where they were asked for
// And below zero, from the top down.
export const USED = [["battery_charging", "Batteries charging", "#009999"], ["pumping", "Pumped hydro pumping", "#66C2C2"], ["exports", "Net exports", "#927BAD"], ["loads", "Other loads", LOAD]];   // other loads: only in a stack of bids
const COLOUR = Object.fromEntries([...BANDS, ...USED].map(([k, , c]) => [k, c]));
const LINKS = { Terranora: "#ff69b4", QNI: "#9f339f", Basslink: "#600060", Murraylink: "#dd99dd", Heywood: "#A050A0", VNI: "#C080C0", EnergyConnect: "#E6D6E6" };
// An interconnector's, by the name the tools give it; of several added up ("Heywood and Murraylink"), the first one's.
export const linkColour = (name) => LINKS[String(name || "").split(" and ")[0]] || null;

// A measure's, where it is one fuel's: coal's is the state's own kind (for the NEM, black: the most of it).
const MEASURE = { battery_charging: "battery_charging", charging: "battery_charging", pumping: "pumping" }, BROWN = new Set(["vic", "sa", "Victoria", "South Australia"]);   // every coal station registered in those two burned brown coal
export const measureColour = (named, region, measure = String(named).replace(/_available$/, "")) => COLOUR[measure === "coal" ? (BROWN.has(region) ? "brown_coal" : "black_coal") : MEASURE[measure] || measure] || (/(^|_)demand$/.test(measure) ? LOAD : null);

// A unit's or station's, by its fuel, as the search tool has it; and what it is below zero, for one that takes power as well.
export function unitColour(measure, u) {
  if (!u) return null;
  const part = u.fuel === "battery" ? "battery" : u.fuel === "hydro" && u.kind === "load" ? "pumped_hydro" : PART_OF[u.unit] || u.fuel, takes = { battery: "battery_charging", pumped_hydro: "pumping" }[part];
  return { up: takes && (measure === "charged" || u.kind === "load") ? COLOUR[takes] : measureColour(part, u.region), ...(measure === "output" && takes ? { down: COLOUR[takes], below: takes === "pumping" ? "pumping" : "charging" } : {}) };
}
// Colours for what has none of its own, such as a price or a span of hours: those that can't be taken for one that's in the same picture.
const PLAIN = ["#7fa6e3", "#eea23a", "#6dd3bd", "#e05c8a", "#b79cf2", "#fff59e", "#f4f5f6", "#c3e36f", "#ff9d8a"];
export const plainFor = (used) => { const clear = PLAIN.filter((p) => used.every((u) => apart(p, u) >= 100)); return clear.length ? clear : PLAIN; };

// The colours too dark to see well on the background (brown and black coal, pumped hydro, Basslink) keep their shade and get a thin light
// edge: null for one that needs none.
export const EDGE = "#d3d9dd";
const DARK = new Set([COLOUR.brown_coal, COLOUR.black_coal, COLOUR.pumped_hydro, LINKS.Basslink]);
export const edgeOf = (hex) => (DARK.has(hex) ? EDGE : null);
const parts = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
// How different two colours look, roughly: under about 100 they're easily taken for each other.
export const apart = (a, b) => { const [p, q] = [a, b].map(parts); return Math.hypot(...p.map((v, i) => v - q[i])); };

// Two things of one colour in a picture are told apart by stripes, then dots (dashes, then dots, for lines).
export const textured = (hex, style = 0) => (style ? `url(#p${style}${hex.slice(1).toLowerCase()})` : hex);
export const fillOf = (band) => textured(COLOUR[band], band === "biomass" ? 1 : 0);
// A line that is one colour above zero and another below it: y is where zero is.
export const twoTone = (up, down, y) => `url(#z${up.slice(1)}${down.slice(1)}y${Math.round(y)})`;
export function patternsIn(svg) {
  const halves = [...new Set([...svg.matchAll(/url\(#z([0-9a-f]{12}y\d+)\)/gi)].map((m) => m[1]))].map((u) => `<linearGradient id="z${u}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0" y2="${2 * Number(u.slice(13))}"><stop offset="0.5" stop-color="#${u.slice(0, 6)}"/><stop offset="0.5" stop-color="#${u.slice(6, 12)}"/></linearGradient>`);
  const used = [...new Set([...svg.matchAll(/url\(#p([12])([0-9a-f]{6})\)/g)].map((m) => m[1] + m[2]))];
  return used.length + halves.length ? `<defs>${halves.join("")}${used.map((u) => { const back = `<rect width="10" height="10" fill="#${u.slice(1)}"/>`; return `<pattern id="p${u}" width="10" height="10" patternUnits="userSpaceOnUse"${u[0] === "1" ? ` patternTransform="rotate(45)">${back}<rect width="4" height="10" fill="${BACK}"/>` : `>${back}<circle cx="5" cy="5" r="2.6" fill="${BACK}"/>`}</pattern>`; }).join("")}</defs>` : "";
}

// ---- A state's figures by fuel, as the bands ----
const PUMPS = new Set(["nsw", "qld", "nem"]);   // where there is pumped hydro
const some = (v) => (typeof v === "number" ? v : 0);
// v: the tool's figures for a state (coal, gas, hydro and so on, and charging, above or below zero). q: the parts of them that units'
// readings tell apart (src/more/fuel_parts.js), or null. The bands add up to the tool's figures.
export function bandsOf(region, v, q) {
  const out = Object.fromEntries([...BANDS, ...USED].map(([k]) => [k, 0])), take = (whole, part) => Math.min(Math.max(0, some(whole)), Math.max(0, some(part)));
  for (const k of ["gas", "battery", "wind", "solar", "rooftop"]) out[k] = Math.max(0, some(v[k]));
  out[BROWN.has(region) ? "brown_coal" : "black_coal"] = Math.max(0, some(v.coal));
  const used = Math.abs(some(v.charging)), hydro = Math.max(0, some(v.hydro)), other = Math.max(0, some(v.other)), p = q || {};
  out.pumped_hydro = take(hydro, p.pumped_hydro); out.hydro = hydro - out.pumped_hydro;
  out.biomass = take(other, p.biomass); out.diesel = take(other - out.biomass, p.diesel); out.other = other - out.biomass - out.diesel;
  out.pumping = take(used, p.pumping); out.battery_charging = used - out.pumping;
  if (typeof v.net === "number") { out.imports = Math.max(0, v.net); out.exports = Math.max(0, -v.net); }
  return out;
}
// Whether a state's pumped hydro has to be told apart, and the words where it couldn't be.
export const hasPumps = (region) => PUMPS.has(region);
export const TOGETHER = { hydro: "Hydro, pumped hydro included", battery_charging: "Batteries charging and hydro pumping" };
// One unit's bids in a stack of them: which band they go in, to sell power or to take it.
export const bandOfUnit = (region, unit, u, takes) => (takes ? { battery: "battery_charging", hydro: "pumping" }[u.fuel] || "loads" : PART_OF[unit] || (u.fuel === "coal" ? (BROWN.has(region) ? "brown_coal" : "black_coal") : u.fuel));
export const sumBands = (list) => list.reduce((s, x) => { for (const k of Object.keys(s)) s[k] += x[k]; return s; }, Object.fromEntries([...BANDS, ...USED].map(([k]) => [k, 0])));
