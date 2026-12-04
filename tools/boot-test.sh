#!/usr/bin/env bash
# Boot test: package Khemet with a real tModLoader, start a dedicated server on a new small world and prove the mod loads and the structure is placed.
# Usage: TML_DIR=/path/to/tModLoader tools/boot-test.sh   (TML_DOTNET overrides the dotnet used to run tModLoader.dll)
# Exit 0 only if: the mod packages, the server loads it without an error, the world is generated, and the log holds a PLACED line for every structure.
set -u
: "${TML_DIR:?set TML_DIR to the tModLoader folder}"
DOTNET="${TML_DOTNET:-}"
if [ -z "$DOTNET" ]; then
  if [ -x "$TML_DIR/dotnet/dotnet" ]; then DOTNET="$TML_DIR/dotnet/dotnet"
  elif [ -x "$TML_DIR/dotnet/dotnet.exe" ]; then DOTNET="$TML_DIR/dotnet/dotnet.exe"
  else DOTNET=dotnet; fi
fi
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SAVE="${BOOT_SAVE:-$(mktemp -d)}"
LOG="$SAVE/server.log"
mkdir -p "$SAVE/Mods"
export DOTNET_ROOT="$(dirname "$DOTNET")"
cd "$TML_DIR" || exit 2
echo "== packaging"
"$DOTNET" tModLoader.dll -server -build "$REPO/Khemet" -tmlsavedirectory "$SAVE" > "$SAVE/build.log" 2>&1
grep -E "Compilation finished|error" "$SAVE/build.log" | head -5
[ -f "$SAVE/Mods/Khemet.tmod" ] || { echo "FAIL: no Khemet.tmod"; tail -20 "$SAVE/build.log"; exit 1; }
rm -f "$TML_DIR"/tModLoader-Logs/server.log 2>/dev/null
echo "== booting a dedicated server on a new small world"
"$DOTNET" tModLoader.dll -server -tmlsavedirectory "$SAVE" -world "$SAVE/Worlds/Boot.wld" -autocreate 1 -worldname Boot -seed khemet -port 7798 -players 1 > "$LOG" 2>&1 < /dev/null &
PID=$!
for i in $(seq 1 180); do
  if grep -q -E "An error occurred while loading|Listening on port" "$LOG" 2>/dev/null; then break; fi
  kill -0 $PID 2>/dev/null || break
  sleep 5
done
RESULT=0
if grep -q "An error occurred while loading" "$LOG"; then echo "FAIL: mod load error"; grep -A3 "An error occurred while loading" "$LOG" | head -8; RESULT=1; fi
grep -q "Listening on port" "$LOG" || { echo "FAIL: server never reached Listening"; RESULT=1; }
for S in GrandPyramid; do
  L="$(grep -h "PLACED $S" "$SAVE"/Logs/*.log "$TML_DIR"/tModLoader-Logs/server.log 2>/dev/null | tail -1)"
  if [ -n "$L" ] && echo "$L" | grep -q "chests=0/"; then echo "FAIL: no chest was placed: $L"; RESULT=1; elif [ -n "$L" ]; then echo "ok: $L"; else echo "FAIL: no PLACED line for $S"; RESULT=1; fi
done
kill $PID 2>/dev/null
[ $RESULT -eq 0 ] && echo "BOOT TEST PASSED" || echo "BOOT TEST FAILED (logs in $SAVE)"
exit $RESULT
