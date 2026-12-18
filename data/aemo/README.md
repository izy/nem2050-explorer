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

`scripts/build_demand.py` turns them into SEM's 2050 demand for test C14 (`models/pyomo/demand.py` says how).

Source: Australian Energy Market Operator (AEMO), 2026 Integrated System Plan,
[2026 ISP Traces](https://www.aemo.com.au/energy-systems/major-publications/integrated-system-plan-isp/2026-integrated-system-plan-isp).
© AEMO. Used under [AEMO's copyright permission](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions),
with attribution to AEMO as its author. This project is not affiliated with or endorsed by AEMO.

# AEMO market data pipeline (phase 1)

`scripts/aemo/` fetches AEMO's public NEM data from NEMWEB, converts it to Parquet with DuckDB, and
checks it (plan: the ops repository's `docs/aemo-data-plan.md`). It keeps the essential tables listed
in `catalog.json`: prices, regional demand, unit output and dispatch, final bids, interconnectors,
binding constraints, rooftop solar, operational demand, and the registration tables.

- `catalog.json`: the tables kept, how each is checked, and the daily sources.
- `schemas.json`: each table version's column types, inferred from a whole month of AEMO's data
  (`scripts/aemo_schemas.py`). A version or column not listed is still stored and is reported.
- `known-gaps.csv`: days (or months) a chat has checked and found missing at AEMO, with the reason,
  so the checks stop reporting them.
- `queries/`: saved questions (SQL) for `scripts/aemo_query.py`.

```
python3 -I scripts/aemo_daily.py   --store STORE [--days 60] --record daily.json
python3 -I scripts/aemo_monthly.py --store STORE --month 2026-11 [--tables DISPATCHPRICE,...] --record monthly.json
python3 -I scripts/aemo_query.py   --store STORE --sql data/aemo/queries/coal_units_running_share.sql --out out.csv
```

Needs `pip install -r requirements-aemo.txt` (DuckDB only). The store stays private: no workflow here
uploads AEMO data. Until the Cloudflare R2 bucket exists, `aemo-daily` and `aemo-monthly` run by hand
as trials on a fresh store and upload only their run records; the ops repository's `aemo-perishable`
job meanwhile saves the reports AEMO deletes.

Source: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright
permission, with AEMO as the author. This project is not affiliated with or endorsed by AEMO.

## Reports held only in the ops backup

A few perishable reports AEMO has deleted were saved before the bucket existed and are held only in
the ops repo's private release `aemo-perishable-2026-12`, where they stay.
They are listed, with name, AEMO date, size, SHA-256, the bundle that holds each, and where the same
data can be found, in `held-in-ops-release.csv` here and in the bucket at
`raw/manifest/held-in-ops-release.csv`, which aemo-daily keeps to the ones the bucket lacks.

