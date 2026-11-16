#!/usr/bin/env bash
# Bring a project to the dt-report-kit golden format (wrapper around skills/dt-report-kit/assets/scripts/dtkit.py).
#   bash adopt.sh init    ~/src/my-repo                                  new repo: docs root = repo root
#   bash adopt.sh init    ~/src/my-repo/docs/architecture --name "My project" --author "Jane Doe"
#   bash adopt.sh upgrade ~/src/my-repo --dry-run                        older / hand-copied kit: see what would change
#   bash adopt.sh verify  ~/src/my-repo                                  exit 1 if the project drifted from the golden format
# Step-by-step guide: ADOPTING.md.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
exec "${PYTHON:-python3}" "$HERE/skills/dt-report-kit/assets/scripts/dtkit.py" "$@"
