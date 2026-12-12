#!/usr/bin/env bash
# Build gdxdump and the GDX library from GAMS's open-source GDX API (MIT licence), at a pinned
# commit. They read CSIRO's .gdx input files; no GAMS installation or licence is involved.
#
#   scripts/build_gdx.sh <install dir>      # puts gdxdump and libgdxcclib64.so in <install dir>
#
# Needs git, cmake and a C++17 compiler. The commit is the one in models/pyomo/inputs.py.
# The library needs zlib: the system's if its headers are installed (zlib1g-dev), otherwise zlib's
# own sources at a pinned release (zlib licence), which the GDX build compiles in.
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
# GDX_VENDOR_ZLIB=1 uses zlib's sources even where the system has zlib (for testing).
vendor_zlib=${GDX_VENDOR_ZLIB:-}
if [[ -z "$vendor_zlib" ]] && ! echo '#include <zlib.h>' | cc -E - > /dev/null 2>&1; then vendor_zlib=1; fi
cmake_extra=()
if [[ "$vendor_zlib" == 1 ]]; then
  ZLIB_COMMIT=51b7f2abdade71cd9bb0e7a373ef2610ec6f9daf  # v1.3.1, 22 January 2024
  git -C "$SRC" init -q zlib
  git -C "$SRC/zlib" fetch -q --depth 1 https://github.com/madler/zlib "$ZLIB_COMMIT"
  git -C "$SRC/zlib" checkout -q FETCH_HEAD
  test "$(git -C "$SRC/zlib" rev-parse HEAD)" = "$ZLIB_COMMIT"
  cmake_extra=(-DCMAKE_DISABLE_FIND_PACKAGE_ZLIB=TRUE)
  echo "building zlib v1.3.1 ($ZLIB_COMMIT) into the library"
fi
cmake -S "$SRC" -B "$SRC/build" -DCMAKE_BUILD_TYPE=Release -DNO_TESTS=ON -DNO_EXAMPLES=ON "${cmake_extra[@]}" > /dev/null
cmake --build "$SRC/build" -j "$(nproc)" --target gdxdump gdxcclib64 > /dev/null
mkdir -p "$DEST"
install -m 0755 "$SRC/build/src/tools/gdxdump/gdxdump" "$DEST/gdxdump"
install -m 0644 "$SRC/build/libgdxcclib64.so" "$DEST/libgdxcclib64.so"
install -m 0644 "$SRC/LICENSE" "$DEST/GDX-LICENSE"
echo "$COMMIT" > "$DEST/GDX-COMMIT"
if [[ "$vendor_zlib" == 1 ]]; then install -m 0644 "$SRC/zlib/LICENSE" "$DEST/ZLIB-LICENSE"; echo "$ZLIB_COMMIT" > "$DEST/ZLIB-COMMIT"; fi
echo "gdxdump from $REPO at $COMMIT in $DEST"
