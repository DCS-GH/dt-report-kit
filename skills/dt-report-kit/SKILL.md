---
name: dt-report-kit
description: 'Publish project documentation in the Deutsche Telekom / Telekom Scale look & feel: every Markdown report or document becomes a .md + .html + .docx triplet (pandoc, TeleNeoWeb, magenta design tokens, DT-branded Word reference), a plain-language "In plain terms" box is injected into every report, a single-page portal (sidebar, hero verdict, KPI tiles, cards, explorer, timeline) is generated from YAML + CSV, and the build fails on stale artefacts, unlinked reports or missing plain-language entries. Runs on bash/WSL and native PowerShell. Use when a project needs reports, assessments, validation results, defect records or project documents for management and provider audiences, when setting up reports/ in a new repo, when asked for "the DT report look", or when an existing pipeline drifts from this standard.'
argument-hint: 'e.g. "set up the DT report kit in this repo", "add a portal", "rebuild the docs", "add a defect record with plain-language note"'
---

# DT report kit

Markdown is the source; `.html`, `.docx` and the portal are generated and never hand-edited. The kit ships as
[assets/](assets/) (scripts, CSS, pandoc template, Word reference, brand images, example configs) plus references:
[configuration.md](references/configuration.md) (every YAML key), [design-system.md](references/design-system.md)
(tokens, classes, badge colours), [writing-conventions.md](references/writing-conventions.md) (front matter, skeletons,
plain-language style), [agents-snippet.md](references/agents-snippet.md) (paste into the project's AGENTS.md).

## Rules (non-negotiable)

1. **Triplet rule.** Every `.md` matched by `publish.yaml` has an `.html` and `.docx` beside it, no older than the `.md`. Build fails otherwise.
2. **One design system.** Only `--telekom-*` tokens from the vendored `@telekom/scale-components` bundle (TeleNeoWeb offline). No raw colours, no other fonts/frameworks. Word uses `dt-reference.docx`.
3. **Plain-language layer is mandatory.** Each report/defect has a `what / found / why` entry in `plain-language.yaml`, written for a product manager (no IDs, no jargon). Missing entry = failed build.
4. **Numbers are computed, never typed.** KPIs, bars and counts come from CSV; YAML prose never restates counts.
5. **Portal links everything.** Every built report is reachable from `reports/index.html`; every portal href resolves.
6. **No secrets in artefacts.** The build scans for PSKs, private keys, passwords, bearer tokens.
7. **Fixed result vocabulary/colours** (design-system): `PASS` green · `PASS-WITH-LIMITATION`/`PARTIAL` amber · `FAIL`/`DEFECT*` red · `BLOCKED` blue · `INCONCLUSIVE`/`RETEST` grey · `NOT-APPLICABLE` violet · `NOT-RUN` faint. Extend via `portal.yaml → status`, never with new colours.
8. **The kit is copied in, not linked out.** A project builds standalone from its own `scripts/` and `reports/assets/`.

## A. Install into a project (once)

Prereqs: `pandoc` ≥ 3 on PATH, Python 3.9+ with `pyyaml`. Reports with ```` ```mermaid ```` fences also need
mermaid-cli (`npm i -g @mermaid-js/mermaid-cli`; see [configuration.md §Mermaid](references/configuration.md)).

```bash
SKILL=<path to this skill folder>           # bash / WSL / macOS
mkdir -p scripts reports && cp "$SKILL"/assets/scripts/* scripts/ && cp -r "$SKILL"/assets/report-assets reports/assets
cp -n "$SKILL"/assets/config/*.yaml reports/
python3 scripts/fetch_scale.py && bash scripts/build-docs.sh
```
```powershell
$SKILL='<path to this skill folder>'        # PowerShell
New-Item -ItemType Directory -Force scripts,reports | Out-Null
Copy-Item "$SKILL\assets\scripts\*" scripts\; Copy-Item -Recurse "$SKILL\assets\report-assets" reports\assets
Get-ChildItem "$SKILL\assets\config\*.yaml" | ForEach-Object { if (-not (Test-Path "reports\$($_.Name)")) { Copy-Item $_ reports\ } }
python scripts\fetch_scale.py; .\scripts\build-docs.ps1
```

Then edit `reports/publish.yaml` (project name, author, org, globs, documents, optional `cobrand_logo`), `reports/portal.yaml`
(hero, CSV sources, sections) and `reports/plain-language.yaml` (intro, entries). Paste the agents snippet into AGENTS.md.
Add `reports/assets/scale/` and `reports/assets/mermaid/` to `.gitignore` (≈2 MB MPL-2.0 + ≈3 MB MIT; `fetch_scale.py` recreates both).
`reports/assets/mermaid-out/` (rendered SVG/PNG) **is committed** — it is part of the triplet.

## B. Every change to a report or document

1. Write/update the `.md` (front matter per writing-conventions; `documents:` get metadata from `publish.yaml`).
   Diagrams go in ```` ```mermaid ```` fences — the build renders them (live in HTML, PNG in Word); never paste raw SVG/HTML.
2. Add/update its `plain-language.yaml` entry (`what / found / why`; defects also `title`, `severity_plain`).
3. Register it in `portal.yaml` (`cards` item with `report:` or a `links` item).
4. Update CSV registers; never counts in prose.
5. Build: `bash scripts/build-docs.sh` or `.\scripts\build-docs.ps1` (single file: pass its path; checks only: `--check` / `-Check`).
6. Done only when the build prints `build OK`. Commit `.md`, `.html`, `.docx`, YAML and CSV together.

## C. Adapting the look (rare — ask first)

- Change **which token** is used in `scale-report.css` / `portal.css`; never add raw values (`#fdf0f7` fallback is the single allowed literal).
- App bar, footer organisation, portal link, co-brand logo: `publish.yaml → project`, not the template.
- Word styles: edit `dt-reference.docx` in Word (Title 28 pt, Heading 1–4 magenta `E20074`, `VerbatimChar` Consolas); keep pandoc style names.

## Quality gate

- [ ] build prints `build OK`
- [ ] portal opens offline: TeleNeoWeb renders, magenta T logo, favicon in tab, sidebar scroll-spy and explorer filters work
- [ ] report HTML: app bar → kicker/title/chips → "In plain terms" box → body → dark footer (co-brand if configured)
- [ ] `.docx`: Title/Subtitle/Author/Date, magenta headings, TOC, Consolas code
- [ ] `git status` shows `.md`, `.html`, `.docx` changing together
