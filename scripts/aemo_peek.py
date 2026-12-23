"""One look at the newest pre-dispatch files: the order and size of their tables, and the files themselves, in the log."""
import base64, io, re, sys, time, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import nemweb  # noqa: E402
for folder, pattern in (("Reports/Current/PredispatchIS_Reports/", "^PUBLIC_PREDISPATCHIS_"), ("Reports/Current/Predispatch_Reports/", "^PUBLIC_PREDISPATCH_")):
    time.sleep(2)
    try:
        listing = [f for f in nemweb.list_folder(nemweb.HOST + folder, nemweb.get) if re.search(pattern, f.name)]
        f = sorted(listing, key=lambda f: (f.when, f.name))[-1]; time.sleep(2); data = nemweb.get(f.url)
    except nemweb.Refused as e:
        print("REFUSED", e.code); sys.exit(3)
    text = zipfile.ZipFile(io.BytesIO(data)).open(zipfile.ZipFile(io.BytesIO(data)).namelist()[0]).read()
    print("FILE", f.name, f.when, len(data), len(text)); at = 0; last = None
    for line in text.split(b"\n"):
        k = b",".join(line.split(b",")[:3])
        if k != last: print("  TABLE", at, k.decode()); last = k
        at += len(line) + 1
    print("NAMES", [x.name + " " + str(x.when) for x in sorted(listing, key=lambda f: f.name)[-50:]])
    b = base64.b64encode(data).decode(); print("B64START", f.name)
    for i in range(0, len(b), 4000): print("B64 " + b[i:i + 4000])
    print("B64END")
