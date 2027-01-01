#!/bin/sh
# build.sh ORIGINAL.hbc OUT.hbc [python]: builds the patched app from your own Kindle's app (5.19.2).
set -e
D=$(cd "$(dirname "$0")" && pwd); PY=${3:-python3}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
sha() { sha256sum "$1" | cut -d' ' -f1; }
expected() { sed -n "s/^$1=//p" "$D/kindle/interface.sh"; }
[ "$(sha "$1")" = "$(expected ORIG)" ] || { echo "This is not the 5.19.2 app"; exit 1; }
"$PY" "$D/patches/1_library_only.py" "$1" "$T/1"
"$PY" "$D/patches/2_store_gap.py" "$1" "$T/1" "$T/2"
"$PY" "$D/patches/3_delete_without_asking.py" "$T/2" "$T/3"
[ "$(sha "$T/3")" = "$(expected PATCHED)" ] || { echo "The result is not the one tested on the Kindle"; exit 1; }
cp "$T/3" "$2"; echo "OK: $2"
