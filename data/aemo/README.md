# AEMO 2026 ISP demand traces

The traces are not stored in this repository (45 zips, 24.3 GB). `isp2026-traces.csv` lists each
zip of AEMO's "ISP Demand Trace Data - Sub-Regional" (2026 ISP), with its size in bytes, SHA-256 and
public URL. The hashes come from copies downloaded in a browser on 14 December 2026 (Brisbane).

```
python scripts/fetch_aemo_traces.py --list
python scripts/fetch_aemo_traces.py --dest <folder> --max-files 5      # a batch of 5
GH_TOKEN=... python scripts/fetch_aemo_traces.py --dest <folder> --github-release OWNER/REPO TAG
```

A download is kept only if its size and SHA-256 match the list. Each run writes `manifest.json`
(the files held, with hashes) and `last-run.json` beside the files. Exit code 3 means AEMO refused
the download; the script does not try to get round a refusal. AEMO refuses script downloads (HTTP 403 on 14 Dec 2026), so the project keeps copies of the browser downloads as assets of a private GitHub release and fetches from there with `--github-release`; the SHA-256 check is the same.

Each zip holds half-hourly CSVs for reference years 2011-2025 at POE10, POE50 and POE90
(OPSO_MODELLING, OPSO_MODELLING_PVLITE, PV_TOT).

Source: Australian Energy Market Operator (AEMO), 2026 Integrated System Plan,
[2026 ISP Traces](https://www.aemo.com.au/energy-systems/major-publications/integrated-system-plan-isp/2026-integrated-system-plan-isp).
© AEMO. Used under [AEMO's copyright permission](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions),
with attribution to AEMO as its author. This project is not affiliated with or endorsed by AEMO.
