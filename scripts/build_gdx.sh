#!/usr/bin/env bash
# Build gdxdump and the GDX library from GAMS's open-source GDX API (MIT licence), at a pinned
# commit. They read CSIRO's .gdx input files; no GAMS installation or licence is involved.
#
#   scripts/build_gdx.sh <install dir>      # puts gdxdump and libgdxcclib64.so in <install dir>
#
# Needs git, cmake and a C++17 compiler. The commit is the one in models/pyomo/inputs.py.
set -euo pipefail
DEST=${1:?usage: build_gdx.sh <install dir>}
REPO=https://github.com/GAMS-dev/gdx
COMMIT=ed834e7e3829df7d38bf31394a0d70fc9463bb9f  # 5 December 2026
SRC=$(mktemp -d)
trap 'rm -rf "$SRC"' EXIT
git -C "$SRC" init -q
git -C "$SRC" fetch -q --depth 1 "$REPO" "$COMMIT"
git -C "$SRC" checkout -q FETCH_HEAD
test "$(git -C "$SRC" rev-parse HEAD)" = "$COMMIT"
cmake -S "$SRC" -B "$SRC/build" -DCMAKE_BUILD_TYPE=Release -DNO_TESTS=ON -DNO_EXAMPLES=ON > /dev/null
cmake --build "$SRC/build" -j "$(nproc)" --target gdxdump gdxcclib64 > /dev/null
mkdir -p "$DEST"
install -m 0755 "$SRC/build/src/tools/gdxdump/gdxdump" "$DEST/gdxdump"
install -m 0644 "$SRC/build/libgdxcclib64.so" "$DEST/libgdxcclib64.so"
install -m 0644 "$SRC/LICENSE" "$DEST/GDX-LICENSE"
echo "$COMMIT" > "$DEST/GDX-COMMIT"
echo "gdxdump from $REPO at $COMMIT in $DEST"
