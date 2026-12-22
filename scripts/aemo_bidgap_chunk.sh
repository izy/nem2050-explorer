#!/usr/bin/env bash
# One job's share of the bid gap chain (the bidgap mode of .github/workflows/aemo-backfill.yml): months FROM to TO in order, each
# copied down, built and copied up before the next starts, until BUDGET minutes have gone. Writes next=<month>
# to $GITHUB_OUTPUT when it stops early, so the next job carries on. Stops the whole run on the first refusal
# (exit 3), failure (2) or failed copy-up (1). Before the first gap month, the newer layout's check (August 2024
# against AEMO's own finals) must have passed, or it runs first.
set -uo pipefail
m="$1"; last="$2"; budget=$(( $3 * 60 )); start=$(date +%s)
carry="$STORE/runs/bidgap/carry/latest"
mkdir -p record
next=""
pull() {  # the month's store copy, the bid gap's own files, the price setters and dispatch targets for the spot check, and AEMO's registration
  python3 -I scripts/aemo_r2.py pull --store "$STORE" --months "$1" --also runs/bidgap/ \
    --data-table PRICESETTER --data-table DISPATCHLOAD --snapshot-table DUDETAILSUMMARY --out "record/pull-$1.json"
}
# No gap month is written before the newer layout's check (August 2024, which has AEMO's finals) has passed.
if [[ "$m" < "2024-08" ]]; then
  pull 2024-08 || { echo "copy-down failed before the layout check: stopped"; exit 1; }
  if ! python3 -c "import json, sys; sys.exit(0 if json.load(open(sys.argv[1])).get('passed') else 1)" "$STORE/runs/bidgap/layout-check.json" 2>/dev/null; then
    python3 -I scripts/aemo_bidgap.py month --month 2024-08 --check --store "$STORE" --program bin/bidstream \
      --tmp /mnt/bidgap --record record/layout-check-2024-08.json
    rc=$?
    [[ "$rc" -eq 0 || "$rc" -eq 2 ]] && python3 -I scripts/aemo_r2.py push --store "$STORE" --reserve-gb 2 --out record/push-layout-check.json
    [[ "$rc" -eq 3 ]] && { echo "AEMO refused or slowed the downloads in the layout check: stopped (no retry, nowhere else)"; exit 3; }
    [[ "$rc" -ne 0 ]] && { echo "the newer layout's check did not pass (exit $rc): stopped before any gap month"; exit "$rc"; }
  fi
fi
while [[ "$m" < "$last" || "$m" == "$last" ]]; do
  if (( $(date +%s) - start > budget )); then next="$m"; break; fi
  pull "$m" || { echo "copy-down failed before $m: stopped"; exit 1; }
  python3 -I scripts/aemo_bidgap.py month --month "$m" --store "$STORE" --carry "$carry" --program bin/bidstream \
    --tmp /mnt/bidgap --record "record/month-$m.json"
  rc=$?
  if [[ "$rc" -eq 0 ]]; then
    python3 -I scripts/aemo_r2.py push --store "$STORE" --reserve-gb 2 --out "record/push-$m.json" \
      || { echo "copy-up failed after $m: stopped"; exit 1; }
  fi
  [[ "$rc" -eq 3 ]] && { echo "AEMO refused or slowed the downloads at $m: stopped (no retry, nowhere else)"; exit 3; }
  [[ "$rc" -ne 0 ]] && { echo "$m failed (exit $rc): stopped"; exit "$rc"; }
  m=$(python3 -c "import sys; y, n = map(int, sys.argv[1].split('-')); print(f'{y + n // 12}-{n % 12 + 1:02d}')" "$m")
done
echo "next=$next" >> "${GITHUB_OUTPUT:-/dev/null}"
echo "done to ${next:-$last}"
