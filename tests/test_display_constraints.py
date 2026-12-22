"""The limits binding in each 5-minute interval (scripts/display/constraints.py), with AEMO's words for each."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, constraints  # noqa: E402


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql, table, part, name="data.parquet"):
        path = os.path.join(root, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    rows = """(VALUES
        (TIMESTAMP '2026-11-05 18:30:00', 'V>>SML_NIL_1', 0, 500.0, 499.99, -320.456, 0.0, TIMESTAMP '2026-01-01', 2, TIMESTAMP '2026-11-06'),
        (TIMESTAMP '2026-11-05 18:30:00', 'F_I+NIL_RREG', 0, 220.0, 220.0, 12.0, 0.0, TIMESTAMP '2025-01-01', 1, TIMESTAMP '2026-11-06'),
        (TIMESTAMP '2026-11-05 18:30:00', 'V>>SML_NIL_1', 1, 1.0, 1.0, -9.0, 0.0, TIMESTAMP '2026-01-01', 2, TIMESTAMP '2026-11-06'),
        (TIMESTAMP '2026-11-05 18:35:00', 'V>>SML_NIL_1', 0, 400.0, 410.0, -1000.0, 10.0, TIMESTAMP '2026-01-01', 1, TIMESTAMP '2026-11-06'),
        (TIMESTAMP '2026-11-06 00:00:00', 'OLD_ONE', 0, 5.0, 5.0, 1.0, 0.0, TIMESTAMP '2020-01-01', 1, TIMESTAMP '2026-11-07'))
        v(SETTLEMENTDATE, CONSTRAINTID, INTERVENTION, RHS, LHS, MARGINALVALUE, VIOLATIONDEGREE, GENCONID_EFFECTIVEDATE, GENCONID_VERSIONNO, LASTCHANGED)"""
    write(f"SELECT * FROM {rows}", "DISPATCHCONSTRAINT", "month=2026-11")
    # An older layout, without the constraint's version or what was dispatched.
    write("SELECT TIMESTAMP '2010-02-01 00:05:00' AS SETTLEMENTDATE, 'OLD_ONE' AS CONSTRAINTID, 0 AS INTERVENTION, 7.0 AS RHS, 3.0 AS MARGINALVALUE, 0.0 AS VIOLATIONDEGREE", "DISPATCHCONSTRAINT", "month=2010-02")
    defs = "SELECT * FROM (VALUES {}) v(GENCONID, EFFECTIVEDATE, VERSIONNO, DESCRIPTION, LIMITTYPE, REASON)"
    write(defs.format("""('V>>SML_NIL_1', TIMESTAMP '2026-01-01', 1, 'Avoid overload, first  version', 'Thermal', 'Line A'),
        ('V>>SML_NIL_1', TIMESTAMP '2026-01-01', 2, 'Avoid overload of line A', 'Thermal', 'Trip of line B'),
        ('F_I+NIL_RREG', TIMESTAMP '2025-01-01', 1, 'NEM raise regulation requirement', 'FCAS', NULL)"""), "GENCONDATA", "snapshot=2026-11")
    write(defs.format("('OLD_ONE', TIMESTAMP '2015-01-01', 1, 'A limit no longer listed', NULL, NULL)"), "GENCONDATA", "snapshot=2009-07")


class Constraints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        cls.rec = constraints.run(r2.LocalBucket(raw), cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def doc(self, day):
        return json.loads(self.site.get_bytes(f"constraints/{day}.json"))

    def test_the_names_are_allowed(self):
        self.assertEqual(sorted(self.site.list("")), ["constraints/2010-02-01.json", "constraints/2026-11-05.json", "constraints/words.json"])
        words = json.loads(self.site.get_bytes("constraints/words.json"))["constraints"]
        day = json.loads(self.site.get_bytes("constraints/2026-11-05.json"))["constraints"]
        self.assertEqual({c[0]: words[c[0]] for c in day if any(c[1:])}, {c[0]: c[1:] for c in day if any(c[1:])}, "the newest day's words for each")
        for k in self.site.list(""):
            self.assertRegex(k, build.SITE_KEYS)

    def test_each_interval_s_binding_limits(self):
        d = self.doc("2026-11-05")
        named = [[[d["constraints"][r[0]][0], *r[1:]] for r in d["intervals"][i]] for i in (221, 222, 287)]
        self.assertEqual(named[0], [["V>>SML_NIL_1", -320.46, 500.0, 499.99], ["F_I+NIL_RREG", 12.0, 220.0, 220.0]], "the pricing run only, largest first")
        self.assertEqual(named[1], [["V>>SML_NIL_1", -1000.0, 400.0, 410.0, 10.0]], "violated by 10")
        self.assertEqual(named[2], [["OLD_ONE", 1.0, 5.0, 5.0]], "the interval ending at midnight is the day's last")
        self.assertEqual(sum(len(x) for x in d["intervals"]), 4)

    def test_aemo_s_words_for_the_version_in_force(self):
        d = self.doc("2026-11-05")
        words = {(c[0], c[1]) for c in d["constraints"]}
        self.assertEqual(words, {("V>>SML_NIL_1", "Avoid overload of line A"), ("V>>SML_NIL_1", "Avoid overload, first version"),
                                 ("F_I+NIL_RREG", "NEM raise regulation requirement"), ("OLD_ONE", "A limit no longer listed")})
        self.assertEqual([m["constraints_without_words"] for m in self.rec["months"]], [0, 0], "an older table is read for a limit the newest no longer lists")

    def test_each_table_is_looked_in_once(self):
        """AEMO's monthly table has only what was added or changed that month: older ones are read for the rest, and not again."""
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            raw, site = os.path.join(t, "raw"), r2.LocalBucket(os.path.join(t, "site"))
            make(raw)
            defs = lambda snap, cid, text: (os.makedirs(os.path.join(raw, "parquet", "GENCONDATA", "version=1", f"snapshot={snap}"), exist_ok=True), duckdb.connect().execute(  # noqa: E731
                f"COPY (SELECT '{cid}' AS GENCONID, TIMESTAMP '2015-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO, '{text}' AS DESCRIPTION, NULL AS LIMITTYPE, NULL AS REASON) TO "
                f"'{os.path.join(raw, 'parquet', 'GENCONDATA', 'version=1', f'snapshot={snap}', 'data.parquet')}' (FORMAT parquet)"))
            for f in ("snapshot=2009-07",):
                os.remove(os.path.join(raw, "parquet", "GENCONDATA", "version=1", f, "data.parquet"))
            defs("2009-07", "SOMETHING_ELSE", "x"), defs("2015-01", "OLD_ONE", "A limit from 2015")
            run = lambda: constraints.run(r2.LocalBucket(raw), site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"])  # noqa: E731
            words = lambda: json.loads(site.get_bytes("constraints/words.json"))  # noqa: E731
            old = lambda: next(c for c in json.loads(site.get_bytes("constraints/2026-11-05.json"))["constraints"] if c[0] == "OLD_ONE")  # noqa: E731
            self.assertEqual((run()["tables_read"], old()[1], words()["not_found"]), (2, "A limit from 2015", []), "newest first, no further than it has to")
            self.assertEqual((run()["tables_read"], old()[1]), (1, "A limit from 2015"), "kept from the build before")
            site.put_bytes("constraints/words.json", b"{}")
            os.remove(os.path.join(raw, "parquet", "GENCONDATA", "version=1", "snapshot=2015-01", "data.parquet"))
            self.assertEqual((run()["tables_read"], old()[1], words()["not_found"]), (2, None, ["OLD_ONE"]))
            self.assertEqual((run()["tables_read"], words()["not_found"]), (1, ["OLD_ONE"]), "not looked for again until there is a newer table")
            defs("2026-12", "OLD_ONE", "Described at last")
            self.assertEqual((run()["tables_read"], old()[1], words()["not_found"]), (1, "Described at last", []))

    def test_an_older_layout(self):
        d = self.doc("2010-02-01")
        self.assertEqual((d["constraints"], d["intervals"][0]), ([["OLD_ONE", "A limit no longer listed", None, None]], [[0, 3.0, 7.0]]))


if __name__ == "__main__":
    unittest.main()
