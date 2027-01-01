#!/bin/sh
# build.sh ORIGINAL.hbc OUT.hbc [python]: builds the patched app from your own Kindle's app (5.19.2).
# Optional: COVER_UUID and COVER_IMAGE (path on the Kindle) give one collection its own cover.
set -e
D=$(cd "$(dirname "$0")" && pwd); PY=${3:-python3}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
sha() { sha256sum "$1" | cut -d' ' -f1; }
expected() { sed -n "s/^$1=//p" "$D/kindle/interface.sh"; }
patch() { "$PY" "$D/patches/$1" "$T/app" "$T/next" "$2" "$3"; mv "$T/next" "$T/app"; }
[ "$(sha "$1")" = "$(expected ORIG)" ] || { echo "This is not the 5.19.2 app"; exit 1; }
"$PY" "$D/patches/1_library_only.py" "$1" "$T/1"
"$PY" "$D/patches/2_store_gap.py" "$1" "$T/1" "$T/app"
patch 3_design.py
patch 4_all_button.py
[ -z "$COVER_UUID" ] || patch 5_folder_cover.py "$COVER_UUID" "$COVER_IMAGE"
patch 6_delete_without_asking.py
H=$(sha "$T/app")
if [ -n "$COVER_UUID" ]; then echo "Your own build: set PATCHED=$H in kindle/interface.sh"
elif [ "$H" != "$(expected PATCHED)" ]; then echo "Unexpected result: $H"; exit 1; fi
cp "$T/app" "$2"; echo "OK: $2"
