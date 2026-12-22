#!/usr/bin/env python3
"""Switch the data site's live panel, or the collectors beside it, off or on: put or remove the switch-off file
(live/off.json or _collect/off.json) in the public bucket, then check. Each one's timer does nothing while its file
is there; the collectors also wait while the panel is off.

    python3 -I scripts/live_switch.py off [panel | collectors]
    python3 -I scripts/live_switch.py on [panel | collectors]
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import r2  # noqa: E402
from display import build  # noqa: E402

OFF = {"panel": ("live/off.json", "live panel"), "collectors": ("_collect/off.json", "collectors")}


def switch(site, how: str, now: datetime | None = None, what: str = "panel") -> None:
    if what not in OFF:
        raise SystemExit("say panel or collectors")
    key, name = OFF[what]
    if how == "off":
        when = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
        site.put_bytes(key, (json.dumps({"off_since": when}) + "\n").encode())
        if key not in site.list(key):
            raise SystemExit("the switch-off file didn't land")
        print(f"{name} switched off: nothing more is asked of AEMO from the next run")
    elif how == "on":
        if key in site.list(key):
            site.delete([key])
        if key in site.list(key):
            raise SystemExit("the switch-off file is still there")
        print(f"{name} switched on: running again from the next 5-minute mark")
    else:
        raise SystemExit("say off or on")


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (1, 2):
        raise SystemExit(__doc__)
    k, s = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not k or not s:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    switch(r2.R2Bucket(k, s, bucket=build.SITE_BUCKET), args[0].strip().lower(), what=args[1].strip().lower() if len(args) == 2 else "panel")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
