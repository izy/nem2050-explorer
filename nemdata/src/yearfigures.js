// A year of 5-minute or half-hour figures (fives/, opdemand/, from scripts/display/more/fives.py and opdemand.py), read straight from the
// text into an array of numbers. A long question reads a hundred of these files, about 60 MB: parsing each into a list of
// values first takes nearly twice the time and several times the memory. A gap (null) is NaN.
const LISTS = ["values", "flow", "at_limit"];

// The numbers of a list that starts at `at` in the text, `most` of them at the most; null for anything but plain numbers and nulls.
function numbers(text, at, most) {
  const out = new Float64Array(most);
  let n = 0, i = at, c = text.charCodeAt(i);
  if (c === 93) return { out: out.subarray(0, 0), end: i };                     // ]
  for (;;) {
    if (n === most) return null;
    if (c === 110) { if (!text.startsWith("null", i)) return null; out[n++] = NaN; i += 4; c = text.charCodeAt(i); }
    else {
      const below = c === 45;                                                    // -
      if (below) c = text.charCodeAt(++i);
      if (!(c >= 48 && c <= 57)) return null;
      let v = 0, digits = 0, tens = 1;
      for (; c >= 48 && c <= 57; c = text.charCodeAt(++i)) { v = v * 10 + c - 48; digits++; }
      if (c === 46) for (c = text.charCodeAt(++i); c >= 48 && c <= 57; c = text.charCodeAt(++i)) { v = v * 10 + c - 48; tens *= 10; digits++; }
      if (digits > 15) return null;                                              // too long to be exact this way
      out[n++] = below ? -v / tens : v / tens;
    }
    if (c === 93) return { out: out.subarray(0, n), end: i };
    if (c !== 44) return null;                                                   // ,
    c = text.charCodeAt(++i);
  }
}

// { days, a_day, built_at, and each list the file has: values, or flow and at_limit }
export function yearFigures(text) {
  const first = text.indexOf('":['), head = text.slice(0, first), days = Number((/"days":(\d+)/.exec(head) || [])[1]), per = Number((/"a_day":(\d+)/.exec(head) || [])[1]);
  const out = { days, a_day: per, built_at: JSON.parse((/"built_at":("[^"]*")/.exec(text.slice(-400)) || [])[1] || "null") };   // parsed, as a piece cut from the text would keep all of it in memory
  let found = 0, at = 0;
  if (days && per) for (const k of LISTS) {
    const start = text.indexOf(`"${k}":[`, at);
    if (start < 0 || (k === "values" && start > first)) continue;
    const got = numbers(text, start + k.length + 4, days * per);
    if (!got) { found = 0; break; }
    out[k] = got.out; at = got.end; found++;
    if (k === "values") break;
  }
  if (found) return out;
  const doc = JSON.parse(text);                                                  // laid out some other way
  for (const k of LISTS) if (Array.isArray(doc[k])) doc[k] = Float64Array.from(doc[k], (x) => (x == null ? NaN : x));
  return doc;
}
