// projects_and_closures: which units are expected to close and when, and which new projects are committed, under way or only
// proposed, from AEMO's two lists (projects/nem.json, scripts/display/more/projects.py). AEMO's own words are kept for each status.
export const UNITS_PER_PAGE = 260, STATIONS_PER_PAGE = 280;   // about 55 KB
const STATUS = {
  in_service: ["In Service"], announced_withdrawal: ["Announced Withdrawal"], withdrawn: ["Withdrawn"], in_commissioning: ["In Commissioning"],
  committed: ["Committed", "Committed*"], anticipated: ["Anticipated"], publicly_announced: ["Publicly Announced"],
};
// What each kind covers, in the order AEMO's stages run. Units already withdrawn are given only when asked for.
const KIND = { closures: ["announced_withdrawal", "in_service", "in_commissioning"], new_projects: ["in_commissioning", "committed", "anticipated", "publicly_announced"] };
const ASKABLE = { closures: [...KIND.closures, "withdrawn"], new_projects: KIND.new_projects };
const MEANS = {
  "In Service": "fully commissioned", "Announced Withdrawal": "in service, and its owner has formally given AEMO a closure date",
  Withdrawn: "closed: the closing date its owner formally gave AEMO has passed. AEMO's list holds only a few that closed recently, not every station that has closed (whats_been_built has units that have stopped)",
  "In Commissioning": "being tested, and has passed a test at 30% of its capacity or more",
  Committed: "timing known, and meets all five of AEMO's tests: land, contracts for major equipment, planning and connection approvals, finance, and construction started or a firm start date set",
  "Committed*": "timing known, and meets AEMO's tests for land, finance, construction and one of planning or contracts in full, the other in part",
  Anticipated: "far enough towards meeting at least three of AEMO's five tests (land, contracts, planning, finance, construction)", "Publicly Announced": "announced, but not far enough along to count as anticipated or committed",
};
const PLANS = "These are plans, as owners and developers gave them to AEMO, not what has happened and not a forecast. AEMO can't guarantee they are accurate or complete, "
  + "and a publicly announced project is one AEMO says isn't far enough along to count as anticipated or committed.";
// Projects better known by another name than AEMO's.
const OTHER_NAMES = { "hunter power project": "Kurri Kurri", "hunter power station": "Kurri Kurri", "kurri kurri gas plant": "Kurri Kurri" };
const FAR_YEAR = 2100, LONG_HOURS = 24, STALE_DAYS = 120;

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, regionList, r1, sum, nemToday, daysBetween, FUEL_KEYS } = kit;
  const kindOf = (a) => a.kind || (ASKABLE.new_projects.includes(a.status) ? "new_projects" : "closures");
  const mw = (rows) => r1(sum(rows.map((u) => u.mw))), mwh = (rows) => { const x = rows.filter((u) => u.mwh != null); return x.length ? r1(sum(x.map((u) => u.mwh))) : null; };
  const count = (n, one, many = `${one}s`) => `${n.toLocaleString("en-AU")} ${n === 1 ? one : many}`;
  const group = (rows, key) => { const m = new Map(); for (const u of rows) { const k = JSON.stringify(key(u)); if (!m.has(k)) m.set(k, []); m.get(k).push(u); } return [...m.values()]; };
  const by = (rows, field, order) => Object.fromEntries(order.filter((k) => rows.some((u) => u[field] === k)).map((k) => [k, mw(rows.filter((u) => u[field] === k))]));

  // AEMO's unit code; or the name as asked, with or without "power station", in whole words before parts of words (Torrens
  // Island B isn't Torrens Island BESS); or else every word of it.
  const named = (units, asked) => {
    const plain = (v) => ` ${String(v || "").toLowerCase().replace(/[^a-z0-9.]+/g, " ").replace(/\.( |$)/g, " ").trim()} `;
    if (OTHER_NAMES[plain(asked).trim()]) return named(units, OTHER_NAMES[plain(asked).trim()]);
    const code = units.filter((u) => u.duid && u.duid.toLowerCase() === String(asked).trim().toLowerCase());
    if (code.length) return code;
    const q = plain(asked).trim(), words = q.split(" ").filter((w) => w && !["power", "station", "the", "plant"].includes(w)), short = words.join(" ");
    if (!short) return [];
    for (const x of [` ${q} `, ` ${short} `, ` ${q}`, ` ${short}`]) { const hits = units.filter((u) => plain(u.station).includes(x)); if (hits.length) return hits; }
    return units.filter((u) => words.every((w) => plain(u.station).includes(` ${w}`)));
  };
  // A fuel group, or words of AEMO's technology (pumped hydro, brown coal, offshore wind, diesel).
  const fuelled = (asked) => {
    const q = String(asked).trim().toLowerCase();
    if (FUEL_KEYS[q]) return (u) => u.fuel === FUEL_KEYS[q];
    const words = q.split(/[^a-z0-9]+/).filter(Boolean);
    return (u) => words.length > 0 && words.every((w) => `${u.fuel} ${u.technology} ${u.technology_detail} ${u.turbine_fuel || ""}`.toLowerCase().includes(w));
  };

  CHECK.projects_and_closures = (a) => {
    regionList(a.region);
    if (a.from_year != null && a.to_year != null && a.from_year > a.to_year) throw new AskError("from_year must be no later than to_year.");
    if (a.station != null && String(a.station).trim().length < 3) throw new AskError("Give at least three letters of a station's or project's name.");
    if (a.kind && a.status && !ASKABLE[a.kind].includes(a.status)) {
      throw new AskError(a.kind === "closures" ? `closures covers plant that is already there: status can be ${ASKABLE.closures.join(", ")}. For a project not yet built, ask for new_projects, which gives the closure year its developer expects.`
        : `new_projects covers plant not yet in full service: status can be ${ASKABLE.new_projects.join(", ")}. For plant already there, ask for closures.`);
    }
  };

  tool("projects_and_closures", "Expected closures and new projects",
    "Which power stations and batteries are expected to close and when, and which new projects are being commissioned, committed, anticipated or "
    + "only publicly announced (proposed), with capacity, storage, dates and owner. From AEMO's own lists for the NEM, which it updates about every three "
    + "months. Totals come with every answer, so a question such as how much coal is expected to close by 2035 takes one call. By unit by default, paged; "
    + "by station or as totals if asked. For plant already built, by the year it started, use whats_been_built.",
    { kind: { type: "string", enum: ["closures", "new_projects"], description: "Optional: closures (plant already there, by when it's expected to close) or new_projects. Defaults to closures, or to what status calls for." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      fuel: { type: "string", description: "Optional: coal, gas, hydro, wind, solar, battery or other, or words of AEMO's technology, for example brown coal, pumped hydro, offshore wind, CCGT or diesel." },
      status: { type: "string", enum: Object.keys(STATUS), description: "Optional: only this status of AEMO's. committed takes in Committed*, which AEMO uses for projects that meet nearly all its tests; publicly_announced is a proposal; announced_withdrawal has a closure date; withdrawn has closed (only a few recent ones are in the list)." },
      from_year: { type: "integer", description: "Optional first year: of closing, or for new projects of being ready for full commercial use." },
      to_year: { type: "integer", description: "Optional last year." },
      station: { type: "string", description: "Optional: words of a station's or project's name, for example Eraring or Snowy 2.0, or AEMO's unit code." },
      detail: { type: "string", enum: ["unit", "station", "totals"], description: "Optional: unit (the default) for every generating unit; station for a row for each station, fuel, status and closing date; totals for totals by region, fuel and status and by year." },
      sort: { type: "string", enum: ["date", "size"], description: "Optional: date, or size (largest first). Defaults to date for closures and size for new projects." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    [], async (env, args, seen, now) => {
      const regs = regionList(args.region), kind = kindOf(args), closing = kind === "closures", detail = args.detail || "unit", sort = args.sort || (closing ? "date" : "size"), page = args.page || 1;
      const doc = await read(env, "projects/nem.json", seen);
      if (!doc) throw new AskError("AEMO's lists of closures and new projects aren't on hand right now.");
      const all = doc.units.map((row) => Object.fromEntries(doc.columns.map((c, i) => [c, row[i]])));
      const yearOf = (u) => (closing ? u.closure_year : u.full_use_date && Number(u.full_use_date.slice(0, 4)));
      const wanted = (list) => list.flatMap((s) => STATUS[s]);
      // Everything asked for but the status and the years, then those.
      let base = all.filter((u) => regs.includes(u.region));
      if (args.fuel) {
        base = base.filter(fuelled(args.fuel));
        if (!base.length && !all.some(fuelled(args.fuel))) throw new AskError(`Unknown fuel "${args.fuel}". Use coal, gas, hydro, wind, solar, battery or other, or words such as ${[...new Set(all.map((u) => u.technology_detail).filter((t) => t && t !== "Other"))].sort().join(", ")}.`);
      }
      if (args.station) base = named(base, args.station);
      const inYears = (u) => (args.from_year == null && args.to_year == null) || (yearOf(u) != null && yearOf(u) >= (args.from_year ?? 0) && yearOf(u) <= (args.to_year ?? 9999));
      const status = wanted(args.status ? [args.status] : KIND[kind]), mine = base.filter((u) => status.includes(u.status));
      const undated = mine.filter((u) => yearOf(u) == null), needsYear = closing || args.from_year != null || args.to_year != null;
      const found = mine.filter((u) => inYears(u) && !(closing && yearOf(u) == null));
      const elsewhere = wanted(KIND[closing ? "new_projects" : "closures"]).filter((s) => !status.includes(s)), others = args.station ? base.filter((u) => elsewhere.includes(u.status)) : [];
      const list = (rows) => { const s = [...new Set(rows.map((u) => u.station))]; return `${s.slice(0, 5).join("; ")}${s.length > 5 ? `; and ${s.length - 5} more` : ""}`; };
      if (!found.length) {
        const more = [];
        if (undated.length && needsYear) more.push(`${count(undated.length, "matching unit")} ${undated.length === 1 ? "has" : "have"} no ${closing ? "expected closure year" : "date"} in AEMO's list (${list(undated)}).`);
        if (others.length) more.push(`Ask for kind: ${closing ? "new_projects" : "closures"}, which has ${count(others.length, "matching unit")} (${list(others)}).`);
        throw new AskError(`Nothing in AEMO's list of ${doc.published.generation_information} matches that.${more.length ? ` ${more.join(" ")}` : " Check the name, or ask for fewer things at once."}`);
      }

      const dated = (u) => (closing ? u.closure_date || `${u.closure_year}-99` : u.full_use_date || "9999");   // a year alone sorts after the dates within it
      const byName = (a, b) => a.station.localeCompare(b.station) || String(a.unit).localeCompare(String(b.unit), "en", { numeric: true });
      const inOrder = (rows) => rows.sort((a, b) => (sort === "size" ? b.mw - a.mw || dated(a).localeCompare(dated(b)) : dated(a).localeCompare(dated(b)) || b.mw - a.mw) || byName(a, b));
      const technology = (u) => [u.technology_detail === "Other" ? null : u.technology_detail, u.turbine_fuel && u.turbine_fuel.replace(/; /g, " or ").replace("/ ", "/")].filter(Boolean).join(", ") || u.technology;
      const answer = { kind, regions: regs.map((r) => REGIONS[r]), published: doc.published, updated: "about every three months", detail, ...(detail === "totals" ? {} : { sort }),
        units_found: found.length, total_mw: mw(found), ...(mwh(found) != null ? { total_mwh: mwh(found) } : {}),
        mw_by_status: by(found, "status", status), mw_by_fuel: by(found, "fuel", ["coal", "gas", "hydro", "wind", "solar", "battery", "other"]) };

      let rows, columns, per;
      const PLACE = ["station", "unit", "duid", "region", "fuel", "technology", "dispatch_type", "mw", "mwh", "site_max_mw", "status"];
      if (detail === "unit") {
        columns = [...PLACE, ...(closing ? ["closure_year", "closure_date"] : ["full_use_date", "closure_year"]), "owner"]; per = UNITS_PER_PAGE;
        rows = inOrder(found).map((u) => { const x = { ...u, region: REGIONS[u.region], technology: technology(u) }; return columns.map((c) => x[c] ?? null); });
      } else if (detail === "station") {
        // The owner is part of what makes a station: AEMO lists two different projects by the one name in places.
        columns = ["station", "region", "fuel", "technology", "units", "mw", "mwh", "site_max_mw", "status", ...(closing ? ["closure_year", "closure_date"] : ["full_use_first", "full_use_last"]), "owner"]; per = STATIONS_PER_PAGE;
        const sites = group(found, (u) => [u.region, u.station, u.owner, u.site_max_mw, u.fuel, u.status, ...(closing ? [u.closure_year, u.closure_date] : [])]).map((g) => {
          const uses = g.map((u) => u.full_use_date).filter(Boolean).sort();
          return { ...g[0], unit: "", region: REGIONS[g[0].region], technology: [...new Set(g.map(technology))].join("; "), units: g.length, mw: mw(g), mwh: mwh(g), full_use_date: uses[0] || null, full_use_first: uses[0] || null, full_use_last: uses[uses.length - 1] || null };
        });
        rows = inOrder(sites).map((s) => columns.map((c) => s[c] ?? null));
      }
      const notes = [];
      if (rows) {
        const pages = Math.max(1, Math.ceil(rows.length / per));
        if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
        Object.assign(answer, { ...(detail === "station" ? { stations_found: rows.length } : {}), page, pages, next_page: page < pages ? page + 1 : null, columns, rows: rows.slice((page - 1) * per, page * per) });
      } else {
        if (page > 1) throw new AskError("There is 1 page; ask for page 1.");
        const fuels = Object.keys(answer.mw_by_fuel), line = (g) => [g.length, mw(g), mwh(g)], place = (a, b) => status.indexOf(a.status) - status.indexOf(b.status) || fuels.indexOf(a.fuel) - fuels.indexOf(b.fuel);
        answer.total_columns = ["region", "fuel", "status", "units", "mw", "mwh"];
        answer.totals = group(found, (u) => [u.region, u.fuel, u.status]).sort(([a], [b]) => regs.indexOf(a.region) - regs.indexOf(b.region) || place(a, b)).map((g) => [REGIONS[g[0].region], g[0].fuel, g[0].status, ...line(g)]);
        answer.year_columns = ["year", "fuel", "status", "units", "mw", "mwh"];
        answer.by_year = group(found, (u) => [yearOf(u), u.fuel, u.status]).sort(([a], [b]) => (yearOf(a) ?? 9999) - (yearOf(b) ?? 9999) || place(a, b)).map((g) => [yearOf(g[0]) ?? null, g[0].fuel, g[0].status, ...line(g)]);
      }

      const proposed = found.filter((u) => u.status === "Publicly Announced");
      if (proposed.length && proposed.length < found.length) notes.push(`${mw(proposed).toLocaleString("en-AU")} MW of the ${answer.total_mw.toLocaleString("en-AU")} MW is only publicly announced.`);
      if (undated.length && needsYear) notes.push(`Left out: ${count(undated.length, "unit")} (${mw(undated).toLocaleString("en-AU")} MW) for which AEMO's list gives no ${closing ? "expected closure year" : "date"}: ${list(undated)}.`);
      const gone = closing && !args.status ? base.filter((u) => u.status === "Withdrawn" && inYears(u)) : [];
      if (gone.length) notes.push(`Left out: already closed (status: withdrawn): ${gone.map((u) => `${u.station}, ${u.unit}, ${u.mw} MW, closed ${u.closure_date}`).join("; ")}.`);
      if (others.length) notes.push(`${closing ? "New projects" : "Plant already there"} by that name too: ask for kind: ${closing ? "new_projects" : "closures"} (${list(others)}).`);
      const far = closing ? found.filter((u) => u.closure_year >= FAR_YEAR) : [];
      if (far.length) notes.push(`${count(far.length, "unit")} (${mw(far).toLocaleString("en-AU")} MW) ${far.length === 1 ? "has" : "have"} a closure year of ${FAR_YEAR} or later, as AEMO lists it: ${list(far)}.`);
      const long = found.filter((u) => u.fuel === "battery" && u.mw > 0 && u.mwh > u.mw * LONG_HOURS);
      if (long.length) notes.push(`Storage as AEMO lists it, but far more than batteries of that power hold, so it may be a slip in the list: ${long.map((u) => `${u.station}, ${u.mwh.toLocaleString("en-AU")} MWh for ${u.mw} MW`).join("; ")}.`);
      const LABEL = { status: "status", closure_year: "closure year", closure_date: "closure date", duid: "unit code" };
      for (const d of doc.differences) if (found.some((u) => u.region === d.region && u.station === d.station && u.unit === d.unit)) notes.push(`AEMO's two lists differ on the ${LABEL[d.figure]} of ${d.station}, ${d.unit}: ${d.generation_information} (used here) and ${d.closure_list}.`);
      if (daysBetween(doc.published.generation_information, nemToday(now)) > STALE_DAYS) notes.push("AEMO may have put out newer lists since: these are the newest on hand.");
      if (notes.length) answer.notes = notes;

      return {
        answer,
        definitions: {
          kind: closing ? "closures: plant already there (AEMO's statuses Announced Withdrawal, In Service and In Commissioning), by when it's expected to close" : "new_projects: plant not yet in full service (AEMO's statuses In Commissioning, Committed, Committed*, Anticipated and Publicly Announced)",
          published: "the day AEMO put out each list: generation_information is its NEM Generation Information, closure_list its Generating Unit Expected Closure Year",
          units_found: "generating units that match, over all pages; a wind farm, solar farm or battery is usually one or a few", stations_found: "rows that match, over all pages",
          total_mw: "their capacity added up, MW", total_mwh: "the storage AEMO gives for them added up, MWh: batteries and pumped hydro, though not every one has a figure", mw_by_status: "that capacity by AEMO's status", mw_by_fuel: "that capacity by fuel",
          columns: "what each value in a row is, in order", rows: detail === "station" ? `a row for each station, fuel and status${closing ? " and closing date" : ""}` : "a row for each generating unit; a station can have several, each with its own capacity",
          total_columns: "what each value in a row of totals is, in order", totals: "by region, fuel and status, over everything that matches; AEMO's own summary leaves out non-scheduled units, which are in here", year_columns: "what each value in a row of by_year is, in order",
          by_year: `by year of ${closing ? "closing" : "being ready for full commercial use"}, fuel and status; null where AEMO gives no date`, year: closing ? "the year of closing" : "the year of full commercial use",
          station: "the site's name in AEMO's list", unit: "AEMO's name for the generating unit", duid: "AEMO's unit code, which other tools take; null until it has one. Units dispatched together share a code", units: "how many generating units are in the row",
          fuel: "AEMO's technology group: coal; gas (AEMO's Gas Turbine group, a few of which burn diesel, landfill gas or plant waste: see technology); hydro (with pumped hydro); wind; solar (solar farms); battery; other",
          technology: "AEMO's words for the technology, and what a gas turbine burns. CCGT: combined-cycle gas turbine; OCGT: open-cycle gas turbine", dispatch_type: "how AEMO dispatches it: scheduled, semi-scheduled (wind and solar farms), or non-scheduled",
          mw: "nameplate capacity, MW AC", mwh: "nameplate storage, MWh; null where AEMO gives none", site_max_mw: "the most the whole site may send out, MW, which can be less or more than its units' nameplate capacity; for a site with several units, the same figure on each",
          status: `AEMO's words. ${Object.keys(answer.mw_by_status).map((s) => `${s}: ${MEANS[s]}`).join(". ")}`,
          closure_year: "the year its owner expects it to close", closure_date: "the closing date its owner has formally given AEMO; null where there's only a year",
          full_use_date: "when its developer expects it to be ready for full commercial use, all tests done; for some, still being built or tested, that day has passed", full_use_first: "the first of its units' dates for full commercial use", full_use_last: "the last of them",
          owner: "the company AEMO lists as the site's owner", notes: "what is left out, and figures of AEMO's to take care with",
        },
        note: PLANS, page: `${SITE_URL}/developers`,
      };
    });
}
