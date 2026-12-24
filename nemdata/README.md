# The data site: nemdata.gencost2050.au

A Cloudflare Worker, separate from the explorer's, for figures about the National Electricity Market worked out from
AEMO's published data. It serves the pages, the ready-made data files, the MCP server at `/mcp`, and the reader behind
Make a chart. The [developers page](https://nemdata.gencost2050.au/developers) lists every file and every MCP tool.

## How it deploys

Cloudflare's Git integration (Workers Builds) runs `npx wrangler deploy` from this folder on every push to main that
changes it. The dev branch deploys the development site, nemdata-dev.gencost2050.au, in the same way. The addresses,
timers, limits and bindings are all in `wrangler.jsonc`.

## Where the data comes from

- **The files under `/data/`** are built each morning by the repository's workflows (`scripts/aemo/`, then
  `scripts/display/`) into a public bucket, which this Worker reads.
- **Today's figures** are collected from AEMO's website every 5 minutes by this Worker's own two timers (`src/live.js`
  and `src/collect.js`), a few requests at a time. If AEMO refuses a request, the timers wait, and stop if it keeps refusing.

## What it keeps to (checked by the tests)

- **One way in:** the Custom Domain only, with no workers.dev address and no preview addresses.
- **No path to the raw data:** the private bucket of converted AEMO files, `nem2050-aemo`, isn't bound to this Worker.
- **Only listed files from `/data/`:** names of lower-case letters, digits and hyphens ending in `.json`, `.csv` or
  `.png`, each sent with a fixed content type, `nosniff` and a content-security header that lets nothing run. Anything
  else answers 404 without the bucket being asked.
- **Open to search engines, except the data files,** which carry `noindex`.
- **Scripts from this site only:** the pages' content-security header allows no inline scripts and none from elsewhere.
- **Limits:** requests are limited per address, and the AI reader has a monthly spending cap (`src/budget.js`).
- **Private pages:** `/admin` needs a sign-in, which the Worker checks for itself (`src/admin.js`).
- **The development site writes nothing:** it reads the live files without being able to change them, and its answers are
  kept apart from the live site's (`src/dev.js`, `src/cache.js`).

## Alerts

An outside check runs every 10 minutes on GitHub (`scripts/monitor.py`) and emails when something fails. If the check
itself stops, this Worker emails instead (`src/alertmail.js`).

## Files

- `wrangler.jsonc`: the Worker's settings.
- `src/index.js`: where each request goes.
- `src/mcp.js` and `src/more/`: the MCP server's tools.
- `log/schema.sql`: the private request log's tables.
- `public/`: the pages, their styles and scripts, and the fonts (Montserrat, under the SIL Open Font Licence).
