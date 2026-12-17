#!/usr/bin/env python3
"""Switch the data site's live panel off or on: put or remove the switch-off file live/off.json in the
public bucket, then check. The panel's timer does nothing while the file is there.

    python3 -I scripts/live_switch.py off
    python3 -I scripts/live_switch.py on
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import r2  # noqa: E402
from display import build  # noqa: E402

OFF = "live/off.json"


def switch(site, how: str, now: datetime | None = None) -> None:
    if how == "off":
        when = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
        site.put_bytes(OFF, (json.dumps({"off_since": when}) + "\n").encode())
        if OFF not in site.list(OFF):
            raise SystemExit("the switch-off file didn't land")
        print("live panel switched off: it asks AEMO for nothing from its next run")
    elif how == "on":
        if OFF in site.list(OFF):
            site.delete([OFF])
        if OFF in site.list(OFF):
            raise SystemExit("the switch-off file is still there")
        print("live panel switched on: it runs again from its next 5-minute mark")
    else:
        raise SystemExit("say off or on")


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        raise SystemExit(__doc__)
    k, s = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not k or not s:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    switch(r2.R2Bucket(k, s, bucket=build.SITE_BUCKET), args[0].strip().lower())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
