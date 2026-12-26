// The states a network limit is about, read from AEMO's code for it and, where the code doesn't say, AEMO's words. AEMO's Constraint
// Naming Guidelines (SC_CM_04) say how the codes are made up; the prefixes AEMO has added since are noted beside each rule.
//   N>>N_NIL_1, Q^^NIL_QNI      the state (N, Q, S, T, V), the kind of limit (> thermal, ^ voltage, : stability, + frequency, _ other), and a
//                               second state where the limit is on the flow between two
//   VS_600, SVML_ZERO, QNTE_ROC flow from one state to another, some with the interconnector (ML Murraylink, BL Basslink, TE Terranora)
//   NC_V_YWPS4, NSA_S_POR01_05, C_Q_WAMBOWF1_072    a kind of limit first (a unit not following its targets, a network support agreement,
//                               a unit being commissioned), then the state
//   NRM_SA1_VIC1                negative residues: the two states
//   I_, L_PEC, CA_              an interconnector, the loop EnergyConnect closes, one made by AEMO's automatic process: the words say where
//   #, $, @, ~                  made in AEMO's control room or from a unit's offer: a unit's code, an interconnector's, a state's, or
//                               (#R..._RAMP) another limit's name in the words
const LETTER = { N: "nsw", Q: "qld", S: "sa", T: "tas", V: "vic" }, NAMED = { NSW: "nsw", QLD: "qld", SA: "sa", TAS: "tas", VIC: "vic" };
const PAIRS = new Set(["NQ", "QN", "NS", "SN", "NV", "VN", "VS", "SV", "VT", "TV"]);   // states with a line between them
const LINKS = [[/\bN-Q-MNSP1\b|\bNSW1-QLD1\b|\bQNI\b|\bTerranora\b/i, ["nsw", "qld"]], [/\bV-S-MNSP1\b|\bV-SA\b|\bMurraylink\b|\bHeywood\b/i, ["sa", "vic"]], [/\bT-V-MNSP1\b|\bBasslink\b/i, ["tas", "vic"]],
  [/\bVIC1-NSW1\b|\bVNI\b/i, ["nsw", "vic"]], [/\bNSW1-SA1\b|\bEnergyConnect\b|\bon PEC\b/i, ["nsw", "sa"]]];
const ORDER = Object.values(LETTER), sorted = (list) => ORDER.filter((r) => list.includes(r));
const linksIn = (words) => LINKS.flatMap(([re, two]) => (re.test(words) ? two : []));
const statesIn = (words) => [...String(words).matchAll(/\b(NSW|QLD|SA|TAS|VIC)1?\b/gi)].map((m) => NAMED[m[1].toUpperCase()]);

// unitRegion(text): the state of the unit whose code the text starts with, or null.
// A code that names one state can still be for the flow to the next one, where AEMO's words say so: "Qld to NSW limit", "limit
// Murraylink (SA to Vic)". Words that only mention a flow ("if Heywood flow is above 400 MW") don't count.
const ST = "(NSW|QLD|SA|VIC|TAS)\\w*", FLOWS = [new RegExp(`\\blimit (?:the )?(?:flow (?:from )?)?${ST} to ${ST}\\b`, "i"), new RegExp(`\\b${ST} to ${ST}(?: flow)?(?: overall| upper| lower)? limits?\\b`, "i"), new RegExp(`^(?:Out ?= ?[^,]*, ?)?${ST} to ${ST} on\\b`, "i")];
const LIMITED = /\blimit (?:flow on |the )?(Murraylink|Basslink|Heywood|Terranora|QNI|VNI)\b/i;
function flowIn(words) {
  for (const re of FLOWS) { const m = re.exec(words); if (m) return [NAMED[m[1].toUpperCase()], NAMED[m[2].toUpperCase()]]; }
  const m = LIMITED.exec(words) || /\b(Terranora) Interconnector\b/i.exec(words);
  return m ? linksIn(m[1]) : [];
}
export function statesOf(code, words, unitRegion = () => null) {
  const by = byCode(code, words, unitRegion), two = by.length === 1 && !/^[#$@~]/.test(code) ? flowIn(String(words || "")) : [];
  return two.includes(by[0]) ? sorted(two) : by;
}
function byCode(code, words, unitRegion = () => null) {
  const c = String(code), w = String(words || "");
  if (/^[#$@~]/.test(c)) {
    const of = /\bfor constraint ([^\s,]+)/.exec(w);
    if (of && of[1] !== c) return statesOf(of[1], "", unitRegion);
    const link = linksIn(`${c.slice(1).replace(/_.*$/, "")} ${w}`), unit = link.length ? null : unitRegion(c.slice(1).replace(/^SSE_/, ""));   // SSE_: a unit AEMO needs on for system security
    if (link.length || unit) return sorted(link.length ? link : [unit]);
    const point = /^([NQSTV])[A-Z0-9]+\.[A-Z]/.exec(w);   // a connection point's code starts with its state's letter
    return point ? [LETTER[point[1]]] : sorted([...statesIn(w), ...statesIn(c.replace(/_/g, " "))]);
  }
  let m = /^NRM_([A-Z]+)1_([A-Z]+)1/.exec(c);
  if (m) return sorted([NAMED[m[1]], NAMED[m[2]]]);
  m = /^(?:NC|NSA|C)[_-]([NQSTV])(?![A-Z])/.exec(c);
  if (m) return [LETTER[m[1]]];
  if (/^L_PEC/.test(c)) return ["nsw", "sa", "vic"];
  if (/^I[_-]/.test(c)) return sorted([...linksIn(w), ...statesIn(w)]);
  if (/^CA_/.test(c)) return sorted([...w.matchAll(/@(NSW|QLD|SA|TAS|VIC)\b/g)].map((x) => NAMED[x[1]]));   // the overloaded line's state
  m = /^(NSW|QLD|SA|TAS|VIC)(?![A-Z])/.exec(c);
  if (m) return [NAMED[m[1]]];
  m = /^([NQSTV])([NQSTV])(?:ML|BL|TE|I|S)?(?![A-Z])/.exec(c);
  if (m && PAIRS.has(m[1] + m[2])) return sorted([LETTER[m[1]], LETTER[m[2]]]);
  m = /^([NQSTV])(?:([>^:+_]+)([NQSTV])(?:ML|BL|TE)?(?![A-Z0-9])|(?![A-Z]))/.exec(c);
  if (!m) return [];
  return sorted([LETTER[m[1]], ...(m[3] && PAIRS.has(m[1] + m[3]) ? [LETTER[m[3]]] : [])]);
}

// unitRegion for a list of units (bids/units.json): the longest unit code the text starts with.
export function unitRegions(units) {
  const at = new Map(Object.values(units || {}).map((u) => [u.duid, String(u.region).replace(/\d$/, "").toLowerCase()]));
  return (text) => { for (let n = text.length; n > 1; n -= 1) if ((n === text.length || !/[A-Za-z0-9]/.test(text[n])) && at.has(text.slice(0, n))) return at.get(text.slice(0, n)); return null; };
}
