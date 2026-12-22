"""The data site's readers of AEMO's listings and files take short cuts (the end of a listing, no rows nobody reads) to stay well
inside a run's processing time. Each must give what reading everything gives."""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "nemdata/src").as_uri()
JS = r"""
import * as L from "%s/live.js";
import * as C from "%s/collect.js";
const pad = (n, w) => String(n).padStart(w, "0"), out = {};
const row = (name, m) => { const d = new Date(Date.UTC(2026, 11, 20) + m * 60e3), h = d.getUTCHours();
  return `<br> ${["Sunday", "Monday", "Tuesday", "Wednesday"][d.getUTCDay() %% 4]}, December ${d.getUTCDate()}, 2026  ${h %% 12 || 12}:${pad(d.getUTCMinutes(), 2)} ${h < 12 ? "A" : "P"}M        20152 <A HREF="/REPORTS/CURRENT/x/${name}">${name}</A>`; };
const stamp = (m) => new Date(Date.UTC(2026, 11, 20) + m * 60e3).toISOString().replace(/[-T:]/g, "").slice(0, 12);
const five = (prefix) => Array.from({ length: 900 }, (_, k) => [`${prefix}_${stamp(k * 5)}_${pad(501234000 + k, 16)}.zip`, k * 5]);   // three days and three hours
const now = Date.UTC(2026, 11, 20) - 36e6 + 899 * 5 * 60e3 + 60e3, slow = (listing) => { let best = null; for (const m of listing.matchAll(/PUBLIC_DISPATCHIS_(\d{12})_\d+\.zip/gi)) if (!best || m[0] > best) best = m[0]; return best; };
const d = five("PUBLIC_DISPATCHIS"), whole = d.map(([n, m]) => row(n, m)).join(""), mixed = [...d.slice(450), ...d.slice(0, 450)].map(([n, m]) => row(n, m)).join("");
const day = Object.fromEntries(d.filter(([, m]) => m >= 899 * 5 + 1 - 1440).map(([n, m]) => [new Date(Date.UTC(2026, 11, 20) + m * 60e3).toISOString().slice(0, 16), n]));
out.newest = [L.newest(whole, "PUBLIC_DISPATCHIS").name, L.newest(mixed, "PUBLIC_DISPATCHIS").name, slow(whole)];
const same = (a, b) => JSON.stringify(Object.entries(a).sort()) === JSON.stringify(Object.entries(b).sort());
out.names = [same(L.namesIn(whole, "PUBLIC_DISPATCHIS", now), day), same(L.namesIn(mixed, "PUBLIC_DISPATCHIS", now), day), Object.keys(day).length];
const notes = Array.from({ length: 1700 }, (_, k) => [`NEMITWEB1_MKTNOTICE_${stamp(k * 4).slice(0, 8)}.R${145000 + k}`, k * 4]), nl = notes.map(([n, m]) => row(n, m)).join("");
out.notices = [0, 145003, 146000, 146690, 146699].map((last) => { const g = C.noticeNames(nl, last).filter(([id]) => id > last); return g.length === 146699 - Math.max(last, 144999) && g.every(([id, n], i) => id === 146699 - g.length + 1 + i && n.endsWith(`.R${id}`)); });
const daily = Array.from({ length: 400 }, (_, k) => [`PUBLIC_DAILY_${stamp(k * 10).slice(0, 8)}0000_${pad(k, 14)}.zip`, k * 10]);
out.landed = [C.newestLanded(daily.map(([n, m]) => row(n, m)).join("")), C.newestLanded([...daily.slice(200), ...daily.slice(0, 200)].map(([n, m]) => row(n, m)).join(""))];
out.long = [whole, nl].map((t) => t.length);
const lines = ['D,A,B,1,"2026/12/18 09:05:00",x', 'D,A,B,1,"a, b",2', 'D,A,B,1,"say ""hi""' + '",', 'D,A,B,1,"",3', 'D,A,B,1,,,"END"', 'D,A,B,1,un"quoted,1', 'D,A,B,1,"open,1', ''];
out.fields = lines.map((l) => L.fields(l));
const csv = ["I,DISPATCH,CONSTRAINT,5,SETTLEMENTDATE,CONSTRAINTID,INTERVENTION,RHS,MARGINALVALUE,VIOLATIONDEGREE,LHS", 'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00","SLACK",0,1,0,0,1', 'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00","BIND",0,1,-5.5,0,1', 'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00","OVER",0,1,0,2,3', 'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00","BLANK",0,1,,,1'].join("\r\n");
out.constraints = C.readAll(csv).constraints;
process.stdout.write(JSON.stringify(out));
""".replace("%%", "%").replace("%s", SRC)


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class LightReaders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "--input-type=module", "-e", JS], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_the_listings_are_long_enough_to_cut(self):
        self.assertTrue(all(n > 100000 for n in self.r["long"]), self.r["long"])

    def test_the_newest_file_and_a_day_s_files(self):
        """In a listing in order of its names, and in one that isn't, which is read whole."""
        self.assertEqual(len(set(self.r["newest"])), 1)
        self.assertEqual(self.r["names"], [True, True, 288])

    def test_notices_after_the_last_one_read(self):
        self.assertEqual(self.r["notices"], [True] * 5, "the whole list where the end doesn't reach back to it")

    def test_the_newest_file_to_land(self):
        a, b = self.r["landed"]
        self.assertEqual(a, b)
        self.assertEqual((a["at"], a["bytes"]), ("2026-12-22T18:30", 20152))

    def test_quotes_and_commas(self):
        self.assertEqual(self.r["fields"], [["D", "A", "B", "1", "2026/12/18 09:05:00", "x"], ["D", "A", "B", "1", "a, b", "2"], ["D", "A", "B", "1", 'say "hi"', ""], ["D", "A", "B", "1", "", "3"],
                                            ["D", "A", "B", "1", "", "", "END"], ["D", "A", "B", "1", "unquoted,1"], ["D", "A", "B", "1", "open,1"], [""]])

    def test_only_binding_or_exceeded_limits(self):
        self.assertEqual(self.r["constraints"], [["BIND", -5.5, 1, 1, 0], ["OVER", 0, 1, 3, 2]])


if __name__ == "__main__":
    unittest.main()
