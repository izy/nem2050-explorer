"""Command line for scripts/aemo/handoff.py: fetch archive months into the bucket's hand-off folder.

Standard library only, for a machine without boto3 or DuckDB. Needs R2_ACCESS_KEY_ID and
R2_SECRET_ACCESS_KEY (a key that can write to the bucket). Exit codes: 0 every month complete,
3 refused (stopped at once), 4 stopped for quiet hours (run again later to carry on), 1 other.

    python3 -I scripts/aemo_handoff.py --month 2026-08 [--month 2023-11] --work /tmp/handoff --record record.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from aemo import handoff  # noqa: E402

ACCOUNT_ID = "732e03784574ac9dc6ee07b3d0b380a4"  # as scripts/aemo/r2.py
BUCKET = "nem2050-aemo"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--month", action="append", required=True, help="YYYY-MM; repeat for more than one, fetched in turn")
    p.add_argument("--work", required=True, help="a scratch folder (each file is deleted once it is in the bucket)")
    p.add_argument("--rate-kb", type=float, default=250, help="average kB/s in each direction")
    p.add_argument("--pause-seconds", type=float, default=8.0)
    p.add_argument("--record", default="")
    a = p.parse_args(argv)
    catalog = json.loads((ROOT.parent / "data" / "aemo" / "catalog.json").read_text())
    bucket = handoff.Bucket.from_env(ACCOUNT_ID, BUCKET)
    # Prove the key before any request to AEMO: write a small file and read it back.
    stamp = handoff.datetime.now(handoff.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    probe = f"runs/handoff/key-check-{stamp}.json"
    body = json.dumps({"at": stamp, "months": a.month}).encode()
    bucket.put_bytes(probe, body)
    if bucket.get(probe) != body or bucket.size(probe) != len(body):
        print("the bucket key could not write and read back a test file: nothing fetched")
        return 1
    print(f"bucket key works (wrote and read {probe})")
    throttles = (handoff.Throttle(a.rate_kb * 1000), handoff.Throttle(a.rate_kb * 1000))
    out, code = {"months": {}}, 0
    for month in a.month:
        rec = handoff.fetch_month(month, catalog, bucket, os.path.join(a.work, month), rate=a.rate_kb * 1000,
                                  pause=a.pause_seconds, throttles=throttles)
        out["months"][month] = rec
        n = len(rec["files"])
        print(f"{month}: {n} files, {'complete' if rec['complete'] else 'NOT complete'}"
              + (f"; refused {rec['refused']['code']} at {rec['refused']['url']}" if rec["refused"] else "")
              + (f"; {rec['stopped']}" if rec["stopped"] else "")
              + f"; {rec['bytes_down'] / 1e6:.0f} MB down, {rec['bytes_up'] / 1e6:.0f} MB up so far")
        if rec["refused"]:
            code = 3
            break  # the first refusal stops everything
        if rec["stopped"]:
            code = 4
            break
    if a.record:
        os.makedirs(os.path.dirname(os.path.abspath(a.record)), exist_ok=True)
        with open(a.record, "w") as fh:
            json.dump(out, fh, indent=1)
    bucket.put_bytes(f"runs/handoff/{stamp}.json", json.dumps(out, indent=1).encode())
    return code


if __name__ == "__main__":
    sys.exit(main())
