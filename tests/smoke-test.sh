#!/usr/bin/env bash
# Smoke test (bash): scaffold a throw-away project from the skill, build it, assert markup, assert an orphan report fails.
#   bash tests/smoke-test.sh [existing reports/assets/scale dir]     (pass a vendored scale dir to skip the download)
#   SMOKE_KEEP=1 bash tests/smoke-test.sh                            keep the output in tests/.out for inspection
set -eu
[ -d "$HOME/bin" ] && export PATH="$HOME/bin:$PATH"
HERE="$(cd "$(dirname "$0")" && pwd)"; PY="${PYTHON:-python3}"
OUT="$HERE/.out/bash"
if [ $# -gt 0 ]; then
	SCALE_PATH="$(cd "$1" && pwd)"
	"$PY" "$HERE/smoke_fixture.py" "$OUT" --scale "$SCALE_PATH"
else
	"$PY" "$HERE/smoke_fixture.py" "$OUT"
fi
cd "$OUT"
if [ ! -d reports/assets/scale ]; then $PY scripts/fetch_scale.py
elif [ ! -f reports/assets/mermaid/mermaid.min.js ]; then $PY scripts/fetch_scale.py --mermaid-only; fi
out="$(bash scripts/build-docs.sh 2>&1)" || { echo "$out"; echo "SMOKE FAIL: build exited non-zero"; exit 1; }
echo "$out" | tail -6
echo "$out" | grep -q '^build OK$' || { echo "SMOKE FAIL: no 'build OK'"; exit 1; }
$PY "$HERE/smoke_assert.py"
$PY "$HERE/golden.py"
DTKIT="$HERE/../skills/dt-report-kit/assets/scripts/dtkit.py"
$PY "$DTKIT" manifest --check
$PY "$DTKIT" verify .
echo '/* local drift */' >> reports/assets/portal.css
if $PY scripts/dtkit.py verify . >/dev/null; then echo "SMOKE FAIL: verify passed with a drifted kit file"; exit 1; fi
$PY "$DTKIT" upgrade . && $PY "$DTKIT" verify .
echo "drifted kit file detected and repaired by upgrade"
printf -- '---\ntitle: "x"\ndate: 2026-01-15\nauthor: "a"\nclassification: "Internal"\n---\n\n# x\n' > reports/orphan.md
if bash scripts/build-docs.sh >/dev/null 2>&1; then echo "SMOKE FAIL: build passed with an orphan report"; exit 1; fi
echo "orphan report correctly fails the build"
[ -n "${SMOKE_KEEP:-}" ] || rm -rf "$OUT"
echo "SMOKE OK"
