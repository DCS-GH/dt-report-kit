# dt-report-kit

An AI-agent **skill** that gives any project the Deutsche Telekom / Telekom Scale documentation look & feel — reports, defect
records, project documents and a portal — from plain Markdown, YAML and CSV. Works in VS Code Copilot, Copilot CLI, Claude Code,
Codex and any agent that reads `SKILL.md`; the build runs on bash/WSL/macOS/Linux **and** native PowerShell.

## What you get

| Output | Produced from | Look |
|---|---|---|
| `<report>.html` | `<report>.md` + pandoc template | Scale app bar with magenta T logo, kicker/title/chips header, "In plain terms" box, body, dark footer (optional DCS co-brand), T favicon |
| `<report>.docx` | same `.md` + `dt-reference.docx` | Arial theme, magenta headings, TOC, Consolas code |
| `reports/index.html` | `portal.yaml` + CSV registers | Single-page portal: sidebar with scroll-spy, hero verdict, KPI tiles, distribution bars, cards, interactive explorer, timeline, glossary |
| `plain-language-guide.*` | `plain-language.yaml` | Non-technical companion: every report/defect in *what / found / why* |
| `reports/assets/mermaid-out/*.svg\|png` | ```` ```mermaid ```` fences in any report | Diagrams: live Mermaid (Scale-themed) in HTML with SVG fallback, PNG embedded in Word |
| `build OK` | the checks | Fails on stale `.html`/`.docx`, missing plain-language entry, unlinked report, dangling link, unrendered diagram, possible secret |

Design principles the skill enforces: Markdown is the only source · only official `--telekom-*` tokens (TeleNeoWeb offline) ·
numbers are computed from CSV, never typed · every report has a plain-language box · fixed result vocabulary and badge colours.

## Install

```powershell
git clone https://github.com/DCS-GH/dt-report-kit.git; cd dt-report-kit; .\install.ps1          # Windows → ~/.agents/skills
```
```bash
git clone https://github.com/DCS-GH/dt-report-kit.git && cd dt-report-kit && bash install.sh     # bash/WSL/macOS
```

Other options (plugin packaging, ZIP copy, repo-scoped, Claude/Codex folders, submodule) and the full walkthrough:
**[USAGE.md](USAGE.md)**.

Then in your project ask the agent: *"Set up the DT report kit in this repo."*

## Repository layout

```
skills/dt-report-kit/           the skill (this folder is what gets installed)
  SKILL.md                      rules, install, per-change workflow, quality gate
  references/                   configuration.md · design-system.md · writing-conventions.md · agents-snippet.md
  assets/scripts/               build-docs.sh · build-docs.ps1 · publish.py · build_portal.py · plain_language.py · kitlib.py · fetch_scale.py · render_mermaid.py · filters/mermaid.lua
  assets/report-assets/         scale-report.css · portal.css · scale-template.html · dt-reference.docx · brand/ (favicons, DCS co-brand)
  assets/config/                example publish.yaml · portal.yaml · plain-language.yaml
brand/                          all T and DCS logo/favicon files (see brand/README.md)
tests/                          smoke tests (bash + PowerShell) — scaffold a throw-away project, build, assert
install.sh · install.ps1        copy/link the skill into agent skill folders
plugin.json                     agent-plugins manifest (Copilot CLI)
USAGE.md                        user guide: where to install, how to set up a project, daily use, troubleshooting
```

## Requirements (build machine)

pandoc ≥ 3 · Python 3.9+ with `pyyaml` · internet once per project for `fetch_scale.py` (downloads `@telekom/scale-components`, ~2 MB, and `mermaid`, ~3 MB) · mermaid-cli (`npm i -g @mermaid-js/mermaid-cli`) when reports contain ```` ```mermaid ```` fences.

## Development

```bash
bash tests/smoke-test.sh            # or: pwsh tests/smoke-test.ps1
```
Both scaffold a project from the skill assets, fetch Scale, build, assert the key markup, and assert that an unlinked report fails
the build. CI runs them on Ubuntu and Windows.

## Licence

Kit code: MIT (see [LICENSE](LICENSE)). Brand assets under `brand/` are Deutsche Telekom / DCS trademarks for internal use.
Telekom Scale (`@telekom/scale-components`, MPL-2.0) and TeleNeoWeb fonts are downloaded at install time and are not part of this repository.
