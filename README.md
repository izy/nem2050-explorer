# NEM 2050 scenario explorer

An independent, open replication of the 2050 electricity-system modelling in CSIRO's GenCost report, with tests of its assumptions and a public scenario explorer.

**Status:** our copy of CSIRO's model reproduces its thirteen published 2050 scenarios. Assumption tests are under way, and the public website is in [`site/`](site/).

## What this project does

1. Reproduces CSIRO's published base case with CSIRO's Simple Electricity Model (SEM) before changing anything.
2. Tests contested assumptions in both directions, each value with a source.
3. Publishes a website where anyone can choose assumptions and see the 2050 system cost and generation mix, with a stated confidence for every answer.

## Principles

- Replicate before changing anything.
- Every input has a source, shown beside CSIRO's default.
- Results are shown as ranges, not one right answer.
- Code, inputs and every scenario run are public, versioned and re-runnable.

## Getting started

Python 3.12. Install the pinned packages with `pip install -r requirements.txt`, or build the container image from `Dockerfile`.

### Memory

Run HiGHS (highspy) with jemalloc as the memory allocator; the Dockerfile installs it and preloads it (`LD_PRELOAD`). HiGHS 1.16.1's interior point solver builds a new factorisation object every iteration and resizes buffers for about 1.2 million supernodes, and the allocator's speed shows. On SEM's Ren70 scenario, against glibc with `MALLOC_ARENA_MAX=2`, jemalloc took 7.2 s per iteration on 6 threads (glibc 8.5) and 9.5 s on 1 thread (glibc 13.0), and memory stayed flat. On 1 thread, glibc's grew about 228 MB per iteration. With glibc's default arenas memory grew about 107 MB per iteration on 6 threads, so the Dockerfile also sets `MALLOC_ARENA_MAX=2` in case jemalloc is not loaded. Outside the container, install jemalloc (`libjemalloc2` on Debian and Ubuntu) and start Python with it preloaded: `LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2 python ...`.

CSIRO's model files are not stored here. [data/sem/README.md](data/sem/README.md) explains how to download them and which version matches which GenCost report.

## Website

[`site/`](site/) is the public website: one static page that reads `site/data/site.json`. No framework and no build step on the host.

- `python3 scripts/build_site.py` rebuilds `site/data/site.json` from the page's words and settings ([`data/site/content.json`](data/site/content.json)), CSIRO's published results ([`data/targets/`](data/targets/)) and our stored runs ([`data/runs/`](data/runs/)). `tests/test_site.py` fails if the committed file is stale.
- To look at it locally: `cd site && python3 -m http.server`, then open http://localhost:8000.
- Hosting: Cloudflare Workers static assets, configured in [`wrangler.jsonc`](wrangler.jsonc). Cloudflare's Git integration deploys on every push to `main`, so merging is the only way to deploy.

## Independence and attribution

This project is not affiliated with or endorsed by CSIRO or AEMO.

It builds on CSIRO's Simple Electricity Model, © CSIRO, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): version 5 (DOI [10.25919/kqv8-7m04](https://doi.org/10.25919/kqv8-7m04)) for GenCost 2026-27 and version 4 (DOI [10.25919/6zbv-bk18](https://doi.org/10.25919/6zbv-bk18)) for GenCost 2025-26. Changes to CSIRO's model and data will be listed in this repository.

AEMO data is used under [AEMO's copyright permission](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions), with attribution to AEMO as its author.

## Licence

The project's own code is under the [MIT licence](LICENSE). Its results, data and text are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-results.md](LICENSE-results.md). CSIRO's and AEMO's material keeps its own terms and credits, above.
