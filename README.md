# NEM 2050 scenario explorer

An independent, open replication of the 2050 electricity-system modelling in CSIRO's GenCost report, with tests of its assumptions and a public scenario explorer.

**Status:** Phase 0, setting up. There are no results yet.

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

Run HiGHS (highspy) with `MALLOC_ARENA_MAX=2`; the Dockerfile sets it. HiGHS 1.16.1's interior point solver builds a new factorisation object every iteration and resizes buffers for about 1.2 million supernodes on several threads, and glibc's per-thread memory arenas fragment under that churn. On SEM's Ren70 scenario, memory grew about 107 MB per iteration with glibc's default and about 7 MB with `MALLOC_ARENA_MAX=2`, at the same speed. Outside the container, set it in the environment before Python starts: `MALLOC_ARENA_MAX=2 python ...`.

CSIRO's model files are not stored here. [data/sem/README.md](data/sem/README.md) explains how to download them and which version matches which GenCost report.

## Independence and attribution

This project is not affiliated with or endorsed by CSIRO or AEMO.

It builds on CSIRO's Simple Electricity Model, © CSIRO, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): version 5 (DOI [10.25919/kqv8-7m04](https://doi.org/10.25919/kqv8-7m04)) for GenCost 2026-27 and version 4 (DOI [10.25919/6zbv-bk18](https://doi.org/10.25919/6zbv-bk18)) for GenCost 2025-26. Changes to CSIRO's model and data will be listed in this repository.

AEMO data is used under [AEMO's copyright permission](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions), with attribution to AEMO as its author.

## Licence

The licence for this project's own code is still to be decided.
