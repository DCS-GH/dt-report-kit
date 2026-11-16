#!/usr/bin/env bash
# Install (copy) the dt-report-kit skill into agent skill folders.
#   bash install.sh [--link] [--uninstall] [--path <repo>] [vscode|claude|codex|repo|all ...]
#   vscode -> ~/.agents/skills/dt-report-kit   (VS Code Copilot, Copilot CLI, most agents)   [default]
#   claude -> ~/.claude/skills/dt-report-kit   (Claude Code)
#   codex  -> ~/.codex/skills/dt-report-kit    (OpenAI Codex CLI)
#   repo   -> <path>/.github/skills/dt-report-kit  (repo-scoped; --path defaults to the current directory)
#   all    -> vscode + claude + codex
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"; SRC="$HERE/skills/dt-report-kit"
[ -f "$SRC/SKILL.md" ] || { echo "skill source not found at $SRC" >&2; exit 1; }
LINK=0; UNINSTALL=0; REPO_PATH="$PWD"; TARGETS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --link) LINK=1 ;; --uninstall) UNINSTALL=1 ;; --path) shift; REPO_PATH="$1" ;;
    vscode|claude|codex|repo) TARGETS+=("$1") ;; all) TARGETS+=(vscode claude codex) ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac; shift
done
[ ${#TARGETS[@]} -gt 0 ] || TARGETS=(vscode)
dest_for() { case "$1" in vscode) echo "$HOME/.agents/skills/dt-report-kit" ;; claude) echo "$HOME/.claude/skills/dt-report-kit" ;; codex) echo "$HOME/.codex/skills/dt-report-kit" ;; repo) echo "$REPO_PATH/.github/skills/dt-report-kit" ;; esac; }
for t in "${TARGETS[@]}"; do
  d="$(dest_for "$t")"; rm -rf "$d"
  if [ $UNINSTALL -eq 1 ]; then echo "removed  $d"; continue; fi
  mkdir -p "$(dirname "$d")"
  if [ $LINK -eq 1 ]; then ln -s "$SRC" "$d"; echo "linked   $d -> $SRC"; else cp -r "$SRC" "$d"; find "$d" -name __pycache__ -type d -prune -exec rm -rf {} +; echo "installed $d"; fi
done
[ $UNINSTALL -eq 1 ] || printf '\nNext: open your agent and ask e.g. "adopt the DT report kit golden format in this repo". Step-by-step: ADOPTING.md\n'
