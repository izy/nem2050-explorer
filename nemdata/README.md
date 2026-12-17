# The data site: nemdata.gencost2050.au

A second Cloudflare Worker, separate from the explorer's, for figures worked out from AEMO's
published data about the National Electricity Market. For now it serves a placeholder page, hidden
from search engines, while the ready-made data files and views are built.

## How it deploys

Cloudflare's Git integration (Workers Builds) is connected to this repository with root directory
`nemdata`, Worker name `nemdata` and build watch paths `nemdata/*`. It runs `npx wrangler deploy` on
every push to main that changes this folder, so merging to main is how the data site deploys, and
changes elsewhere in the repository don't redeploy it. The Custom Domain comes from `wrangler.jsonc`.

## What it keeps to (checked by `tests/test_nemdata.py`)

- **One way in:** the Custom Domain only; no workers.dev address and no preview addresses.
- **No path to the raw data:** no binding to `nem2050-aemo`, the private bucket of converted AEMO
  files. No Wrangler file in this repository may name it, except a later Worker for named analysts
  behind a sign-in.
- **Only listed files from `/data/`:** names of lower-case letters, digits and hyphens ending in
  `.json`, `.csv` or `.png`, each sent with a fixed content type, `nosniff` and a content-security
  header that lets nothing run. Anything else answers 404 without the bucket being asked, so a stray
  HTML or SVG file can never be served as a page.
- **Code first for `/health` and `/data/*`:** no static file may sit at either address.
- **Hidden until it goes public:** every page carries `noindex`, `robots.txt` disallows everything,
  and the pages run no scripts.

## Files

- `wrangler.jsonc`: the Worker's settings.
- `src/index.js`: `/health` and the `/data/` route; everything else goes to the static files.
- `public/`: the pages, the styles (the explorer's, cut down) and the fonts (Montserrat, under the SIL
  Open Font Licence).
