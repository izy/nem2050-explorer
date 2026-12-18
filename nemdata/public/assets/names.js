// Station names as people write them. AEMO's register has some in capitals ("LOY YANG A POWER STATION");
// those are shown in normal case ("Loy Yang A Power Station"), keeping acronyms and codes as AEMO writes
// them. A name with any lower-case letter is left exactly as AEMO has it. The pages always show AEMO's
// unit code beside the name.
(function () {
  "use strict";

  // Acronyms and codes found in the register's names in capitals, kept as they are.
  const KEEP = new Set(["AGL", "AGLE", "AS", "DR", "BESS", "NSW", "QLD", "SA", "TAS", "VIC", "ACT", "ENOC", "MASP", "MSAP", "VPP",
    "HRL", "HT", "PS", "GT", "WF", "SF", "PV", "BHAS", "AES", "TEP", "II", "III", "IV", "BP", "CSR", "LNG", "LFG", "UWS", "SCSF",
    "ENGIE", "ENELX", "VIOTAS", "OZVPPQ", "VIOTASWDR", "HYDROTASVPP", "FIRMGRID", "PAPOWERMG", "ACLESGA", "DIAMD", "POWERSYNC",
    "ENLOC", "SL", "VL", "WDR", "CCGT", "OCGT", "ESS", "SHPS", "KV", "MW", "AGLSOM", "DALBYSGA", "BRAEMARA", "JINDABYNESHPS",
    "DLINK", "LKBONNY"]);
  const SMALL = new Set(["OF", "AND", "THE", "AT", "ON", "IN", "TO"]);

  function word(w, first) {
    if (!/[A-Z]/.test(w) || /[0-9_.]/.test(w) || KEEP.has(w) || w.length === 1) return w;
    if (SMALL.has(w) && !first) return w.toLowerCase();
    if (w.includes("-")) return w.split("-").map((p, i) => word(p, first && i === 0)).join("-");
    if (w.includes("'")) {
      const i = w.indexOf("'"), a = w.slice(0, i), b = w.slice(i + 1);
      return word(a, first) + "'" + (b.length > 1 ? b[0] + b.slice(1).toLowerCase() : b);
    }
    const bare = w.replace(/[^A-Z]+$/, ""), tail = w.slice(bare.length);  // "HALLET," keeps its comma
    if (bare !== w) return word(bare, first) + tail;
    if (w.startsWith("MC") && w.length > 3) return "Mc" + w[2] + w.slice(3).toLowerCase();
    return w[0] + w.slice(1).toLowerCase();
  }

  function station(name) {
    if (!name || /[a-z]/.test(name)) return name;
    return name.trim().split(/ +/).map((p, i) => word(p, i === 0)).join(" ");
  }

  window.NameCase = { station };
})();
