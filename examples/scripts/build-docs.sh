#!/usr/bin/env bash
# dt-report-kit entry point (bash / WSL / macOS / Linux): build every .md → .html + .docx triplet, the plain-language guide
# and the portal, then run the consistency checks.
#   bash scripts/build-docs.sh                      full build + checks
#   bash scripts/build-docs.sh reports/x.md ...     rebuild the given files only (no checks)
#   bash scripts/build-docs.sh --check              checks only
# Requires: pandoc >= 3 on PATH (or in $PANDOC_DIR), python3 + pyyaml. Design system vendored by scripts/fetch_scale.py.
# Reports with ```mermaid fences additionally need mermaid-cli (`npm i -g @mermaid-js/mermaid-cli`, or set MMDC).
set -eu
[ -n "${PANDOC_DIR:-}" ] && export PATH="$PANDOC_DIR:$PATH"
[ -d "$HOME/bin" ] && export PATH="$HOME/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && [ -z "${MMDC:-}" ] && ! command -v mmdc >/dev/null && { export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh" >/dev/null; }
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
"$PY" -c 'import pathlib, sys; [p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n")) for p in map(pathlib.Path, sys.argv[1:])]' scripts/*.py scripts/*.sh scripts/filters/*.lua
ASSETS="$($PY -c 'import yaml; print(yaml.safe_load(open("reports/publish.yaml"))["reports"].get("assets_dir","reports/assets"))')"
[ -f "$ASSETS/scale/dist/scale-components.css" ] || { echo "Scale assets missing — run: $PY scripts/fetch_scale.py" >&2; exit 1; }
[ -f "$ASSETS/dt-reference.docx" ] || { echo "$ASSETS/dt-reference.docx missing — copy report-assets/ from the dt-report-kit skill" >&2; exit 1; }
[ -d "$ASSETS/brand/favicon" ] || { echo "$ASSETS/brand/ missing — copy report-assets/brand/ from the dt-report-kit skill" >&2; exit 1; }
[ -f scripts/filters/mermaid.lua ] || { echo "scripts/filters/mermaid.lua missing — copy scripts/ from the dt-report-kit skill" >&2; exit 1; }
command -v pandoc >/dev/null || { echo "pandoc not on PATH (set PANDOC_DIR or install pandoc >= 3)" >&2; exit 1; }
if [ "${1:-}" = "--check" ]; then exec $PY scripts/publish.py --check; fi
if [ $# -gt 0 ]; then exec $PY scripts/publish.py --only "$@"; fi
exec $PY scripts/publish.py
