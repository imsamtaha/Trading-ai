#!/usr/bin/env bash
# Prepare the offline ATLAS PAPER Council zipapp inside Ubuntu (including Ubuntu-on-Termux).
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
OUTPUT="${ATLAS_COUNCIL_OUTPUT:-$ROOT/dist/ATLAS_Paper_Council.pyz}"
JOURNAL=""

usage() {
  cat <<'USAGE'
Usage: bash scripts/setup_atlas_termux_ubuntu.sh [--journal PATH]

Builds and self-tests the offline, PAPER-only ATLAS Council zipapp.
Requires Python 3.10+ and the repository checkout. No broker or API credentials
are required. The optional journal must be a local settled PAPER JSONL copy.
USAGE
}

while (($#)); do
  case "$1" in
    --journal)
      (($# >= 2)) || { echo "Missing path after --journal" >&2; exit 2; }
      JOURNAL="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

command -v "$PYTHON_BIN" >/dev/null 2>&1 || {
  echo "Python 3 is required. In Ubuntu run: sudo apt update && sudo apt install -y python3" >&2
  exit 1
}

"$PYTHON_BIN" - <<'PY'
import sys
if sys.version_info < (3, 10):
    raise SystemExit("ATLAS mobile Council requires Python 3.10 or newer; found " + sys.version.split()[0])
print("Python runtime:", sys.version.split()[0])
PY

mkdir -p "$(dirname -- "$OUTPUT")"
if [[ -e "$OUTPUT" ]]; then
  echo "Refusing to overwrite existing artifact: $OUTPUT" >&2
  echo "Choose another path with ATLAS_COUNCIL_OUTPUT=/path/to/new-file.pyz" >&2
  exit 1
fi

cd "$ROOT"
"$PYTHON_BIN" scripts/build_atlas_mobile_council.py --output "$OUTPUT"
"$PYTHON_BIN" "$OUTPUT"

if [[ -n "$JOURNAL" ]]; then
  [[ -f "$JOURNAL" ]] || { echo "Journal not found: $JOURNAL" >&2; exit 1; }
  "$PYTHON_BIN" "$OUTPUT" --journal "$JOURNAL"
fi

printf '\nATLAS PAPER Council ready: %s\n' "$OUTPUT"
printf 'Run: %q %q\n' "$PYTHON_BIN" "$OUTPUT"
printf 'This offline tool calibrates from settled PAPER records only; it does not connect to a broker.\n'
