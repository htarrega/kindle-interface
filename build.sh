#!/bin/sh
# build.sh ORIGINAL.hbc OUT.hbc: the original interface, unchanged (5.19.2).
set -e
ORIG=789c66aaeb37550042ca59e055a6d3ef2e849a49a31b017afcaaf9d93d8d8c48
[ "$(sha256sum "$1" | cut -d' ' -f1)" = "$ORIG" ] || { echo "This is not the 5.19.2 app"; exit 1; }
cp "$1" "$2"; echo "OK: $2"
