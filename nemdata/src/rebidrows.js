// A region's file of a trading day's offers (rebids/region/<region>/<day>.json, scripts/display/rebids.py), read without
// building every offer in it. The five regions' files hold about 35,000 offers a day in 4 MB; an answer needs 150 of them. So
// only the part before the offers (units, reasons) and the end (built_at) are parsed, each offer's place in the text is noted, and
// the offers asked for are parsed on their own. Each offer starts ["<time lodged>","<unit>","<kind>",<category or null>, ...

const OFFERS = ',"offers":[', END = '],"words":';

// { region, units, reasons, note, built_at, text, starts, end }: note, what the day's record lacks, if anything; starts, where each offer
// begins in the text; end, where the last one stops.
export function openRows(text) {
  const a = text.indexOf(OFFERS), end = text.lastIndexOf(END);
  if (a < 0 || end < a) throw new Error("A region's rebid file isn't laid out as expected");
  const starts = [];
  // An offer's lists start with a direction or words, so a list that starts with a year is the next offer.
  for (let s = a + OFFERS.length; s < end; s += 2) { starts.push(s); s = text.indexOf('],["2', s); if (s < 0 || s >= end) break; }
  const head = JSON.parse(`${text.slice(0, a)}}`), foot = JSON.parse(`{${text.slice(end + 2)}`);
  return { region: head.region, units: head.units, reasons: head.reasons, note: foot.note || null, built_at: foot.built_at || null, text, starts, end };
}
const stop = (d, i) => (i + 1 < d.starts.length ? d.starts[i + 1] - 1 : d.end);
export const offerAt = (d, i) => JSON.parse(d.text.slice(d.starts[i], stop(d, i)));
const lodgedAt = (d, i) => d.text.slice(d.starts[i] + 2, d.starts[i] + 21);

// An offer's unit, kind and category, without parsing it.
export function brief(d, i) {
  const u = d.starts[i] + 24, a = d.text.indexOf('"', u), k = a + 3, b = d.text.indexOf('"', k), c = b + 2;
  return { unit: d.text.slice(u, a), kind: d.text.slice(k, b), category: d.text[c] === '"' ? d.text.slice(c + 1, d.text.indexOf('"', c + 1)) : null };
}

// The places of a file's offers that match: lodged from lo to hi (YYYY-MM-DDTHH:MM, either may be null; a file is in the order
// lodged), for the units wanted (a set, or null for every one) and with the category asked for, if any.
export function matching(d, { lo = null, hi = null, units = null, category = null } = {}) {
  const first = (yes) => { let a = 0, b = d.starts.length; while (a < b) { const m = (a + b) >> 1; if (yes(lodgedAt(d, m))) b = m; else a = m + 1; } return a; };
  const a = lo ? first((t) => t >= lo) : 0, b = hi ? first((t) => t.slice(0, 16) > hi) : d.starts.length, out = [];
  for (let i = a; i < b; i += 1) {
    if (units || category) { const o = brief(d, i); if ((units && !units.has(o.unit)) || (category && o.category !== category)) continue; }
    out.push(i);
  }
  return out;
}

// The offers from place `from` up to `to` when several files' matches are put in one order: by the time lodged, then the unit.
// lists: [[file, places], ...]. Gives [[file, offer], ...], parsing only those.
export function inOrder(lists, from, to) {
  const at = lists.map(() => 0), out = [];
  // The text from an offer's time on: the time, then its unit, so comparing it puts offers in order.
  const next = (k) => { const [d, w] = lists[k], i = w[at[k]]; return i === undefined ? null : d.text.slice(d.starts[i] + 2, d.starts[i] + 64); };
  const heads = lists.map((_, k) => next(k));
  for (let n = 0; n < to; n += 1) {
    let k = -1;
    for (let j = 0; j < heads.length; j += 1) if (heads[j] !== null && (k < 0 || heads[j] < heads[k])) k = j;
    if (k < 0) break;
    if (n >= from) out.push([lists[k][0], offerAt(lists[k][0], lists[k][1][at[k]])]);
    at[k] += 1;
    heads[k] = next(k);
  }
  return out;
}
