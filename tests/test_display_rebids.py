"""AEMO's daily file of rebids, as the data site's collectors keep it (scripts/display/rebids.py)."""
from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from aemo import r2  # noqa: E402
from display import rebids  # noqa: E402

CSV = "\r\n".join([
    "C,NEMP.WORLD,NEXT_DAY_OFFER,AEMO,PUBLIC",
    "I,BIDS,BIDDAYOFFER,1,DUID,BIDTYPE,SETTLEMENTDATE,OFFERDATE,VERSIONNO,REBIDEXPLANATION,PRICEBAND1,MR_FACTOR",
    'D,BIDS,BIDDAYOFFER,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/21 11:00:00",1,"said, so",-1000,',
    'D,BIDS,BIDDAYOFFER,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",2,"0405P change",-1000,',
    "I,BIDS,BIDOFFERPERIOD,1,DUID,BIDTYPE,TRADINGDATE,OFFERDATETIME,PERIODID,MAXAVAIL",
    'D,BIDS,BIDOFFERPERIOD,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",121,50',
    'D,BIDS,BIDOFFERPERIOD,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",122,50',
    "C,END OF REPORT,9"]) + "\r\n"


class Look(unittest.TestCase):
    def test_what_a_file_holds(self):
        with tempfile.TemporaryDirectory() as t:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("X.CSV", CSV)
            site = r2.LocalBucket(os.path.join(t, "site"))
            site.put_bytes("_collect/rebids/2026-12-23.zip", buf.getvalue())
            r = rebids.look(site, "2026-12-23", os.path.join(t, "work"))
        a, b = r["tables"]
        self.assertEqual((a["subtype"], a["rows"], a["offers"], a["trading_days"], a["blank"]), ("BIDDAYOFFER", 2, 2, {"2026/12/22": 2}, ["MR_FACTOR"]))
        self.assertEqual((b["subtype"], b["rows"], b["offers"], b["distinct_periodid"]), ("BIDOFFERPERIOD", 2, 1, 2))
        self.assertEqual(r["offers_in_both"], {"BIDS,BIDDAYOFFER and BIDS,BIDOFFERPERIOD": 1}, "one of the two offers changed something by the interval")
        self.assertNotIn("said", str(r), "none of a company's words")


if __name__ == "__main__":
    unittest.main()
