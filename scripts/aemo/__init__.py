"""AEMO NEMWEB data: fetch, parse, check and store as Parquet (docs: ops repo docs/aemo-data-plan.md).

Modules:
  aemocsv  split AEMO's multi-table CSV files (C/I/D rows, zips inside zips) into one CSV per table
  schema   the catalogue of tables we keep (data/aemo/catalog.json) and their column types
           (data/aemo/schemas.json); type inference for a version we haven't seen
  nemweb   polite HTTP, directory listings, partial (range) reads of remote zips, archive URLs
  store    write Parquet partitions with DuckDB, the manifest, coverage, and query views
  checks   completeness checks on the store
  daily    the daily update (NEMWEB daily bundles and next-day files)
  monthly  the monthly update from AEMO's monthly archive (MMSDM), compared with the daily files
"""
