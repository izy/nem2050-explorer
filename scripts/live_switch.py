#!/usr/bin/env python3
"""Switch the data site's live panel, the collectors beside it, or the use of the collectors' figures for today, off or on:
put or remove the switch-off file (live/off.json, _collect/off.json or _collect/present.json) in the public bucket, then
check. The panel's and the collectors' timers do nothing while their file is there; the collectors also wait while the
panel is off. With today off, pages, downloads and the AI connection read today from the live panel alone, within 20 seconds.

    python3 -I scripts/live_switch.py off [panel | collectors | today]
    python3 -I scripts/live_switch.py on [panel | collectors | today]
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import r2  # noqa: E402
from display import build  # noqa: E402

OFF = {"panel": ("live/off.json", "live panel"), "collectors": ("_collect/off.json", "collectors"),
       "today": ("_collect/present.json", "today from the collectors")}


def switch(site, how: str, now: datetime | None = None, what: str = "panel") -> None:
    if what not in OFF:
        raise SystemExit("say panel, collectors or today")
    key, name = OFF[what]
    if how == "off":
        when = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
        site.put_bytes(key, (json.dumps({"off_since": when}) + "\n").encode())
        if key not in site.list(key):
            raise SystemExit("the switch-off file didn't land")
        print(f"{name} switched off: " + ("today is the live panel's figures alone, within 20 seconds" if what == "today" else "nothing more is asked of AEMO from the next run"))
    elif how == "on":
        if key in site.list(key):
            site.delete([key])
        if key in site.list(key):
            raise SystemExit("the switch-off file is still there")
        print(f"{name} switched on" + ("" if what == "today" else ": running again from the next 5-minute mark"))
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
