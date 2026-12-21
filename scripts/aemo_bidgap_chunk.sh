#!/usr/bin/env bash
# One job's share of the bid gap chain (.github/workflows/aemo-bidgap.yml): months FROM to TO in order, each
# copied down, built and copied up before the next starts, until BUDGET minutes have gone. Writes next=<month>
# to $GITHUB_OUTPUT when it stops early, so the next job carries on. Stops the whole run on the first refusal
# (exit 3), failure (2) or failed copy-up (1).
set -uo pipefail
m="$1"; last="$2"; budget=$(( $3 * 60 )); start=$(date +%s)
carry="$STORE/runs/bidgap/carry/latest"
mkdir -p record
next=""
while [[ "$m" < "$last" || "$m" == "$last" ]]; do
  if (( $(date +%s) - start > budget )); then next="$m"; break; fi
  python3 -I scripts/aemo_r2.py pull --store "$STORE" --months "$m" --also runs/bidgap/carry/ --out "record/pull-$m.json" \
    || { echo "copy-down failed before $m: stopped"; exit 1; }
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
