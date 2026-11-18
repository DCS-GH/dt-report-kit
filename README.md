# dt-report-kit

An AI-agent **skill** that gives any project the Deutsche Telekom / Telekom Scale documentation look & feel — reports, defect
records, project documents and a portal — from plain Markdown, YAML and CSV. Works in VS Code Copilot, Copilot CLI, Claude Code,
Codex and any agent that reads `SKILL.md`; the build runs on bash/WSL/macOS/Linux **and** native PowerShell.

## What you get

| Output | Produced from | Look |
|---|---|---|
| `<report>.html` | `<report>.md` + pandoc template | Scale app bar with magenta T logo, kicker/title/chips header, "In plain terms" box, body, dark footer (optional DCS co-brand), T favicon |
| `<report>.docx` | same `.md` + `dt-reference.docx` | Scale look in Word: T-logo header, magenta kicker, chips, "In plain terms" box, badge colours, Scale tables, dark footer with page numbers; TeleNeo Office font (Arial fallback) |
| `reports/index.html` | `portal.yaml` + CSV registers | Single-page portal: sidebar with scroll-spy, hero verdict, KPI tiles, distribution bars, cards, interactive explorer, timeline, glossary |
| `plain-language-guide.*` | `plain-language.yaml` | Non-technical companion: every report/defect in *what / found / why* |
| `reports/assets/mermaid-out/*.svg\|png` | ```` ```mermaid ```` fences in any report | Diagrams: SVG inlined in HTML, PNG embedded in Word (one render, identical). Three presets per fence — `dt` (magenta, default), `dt-colour` (Telekom palette for zones/tiers/status), `azure` (Microsoft Learn look) — plus named colour classes and the official Azure icon set (`azure:<name>`, 633 icons, offline) |
| `reports/assets/mermaid-out/*.vsdx` (opt-in) | same fences, `mermaid.visio: true` | Editable Visio copy of every diagram — native shapes, icon groups, connectors glued to their boxes — offered as "Open in Visio" under the HTML figure (inlined, page stays standalone) |
| `build OK` | the checks | Fails on stale `.html`/`.docx`, missing plain-language entry, unlinked report, dangling link, unrendered diagram, unknown diagram preset or icon, possible secret |

**See it:** [examples/](examples/) has lorem-ipsum sample output of every artefact (portal, report, defect, document, index,
plain-language guide, kitchen sink, diagram styles, Azure architecture) as `.md` + `.html` + `.docx`, with screenshots.

<table>
  <tr>
    <th>Azure architecture (preset <code>azure</code>, official icons)</th>
    <th>Diagram styles cheat sheet (<code>dt</code> · <code>dt-colour</code> · <code>azure</code>)</th>
  </tr>
  <tr>
    <td><a href="examples/screenshots/azure-architecture.png"><img src="examples/screenshots/azure-architecture.png" alt="Azure architecture report with official icons" width="400"></a></td>
    <td><a href="examples/screenshots/diagram-styles.png"><img src="examples/screenshots/diagram-styles.png" alt="Diagram styles cheat sheet" width="400"></a></td>
  </tr>
</table>

![Sample portal: sidebar, hero verdict, KPI tiles and the plain-language "Start here" section](examples/screenshots/portal-top.png)

<table>
  <tr>
    <th>Report (HTML)</th>
    <th>Same report in Word, page 1</th>
    <th>Word, page 2</th>
  </tr>
  <tr>
    <td><a href="examples/screenshots/report.png"><img src="examples/screenshots/report.png" alt="Technical report in HTML" width="260"></a></td>
    <td><a href="examples/screenshots/word-report-p1.png"><img src="examples/screenshots/word-report-p1.png" alt="Technical report in Word, page 1" width="260"></a></td>
    <td><a href="examples/screenshots/word-report-p2.png"><img src="examples/screenshots/word-report-p2.png" alt="Technical report in Word, page 2" width="260"></a></td>
  </tr>
  <tr>
    <th>Defect record (HTML)</th>
    <th>Defect record in Word</th>
    <th>Plain-language guide (HTML)</th>
  </tr>
  <tr>
    <td><a href="examples/screenshots/defect.png"><img src="examples/screenshots/defect.png" alt="Defect record in HTML" width="260"></a></td>
    <td><a href="examples/screenshots/word-defect-p1.png"><img src="examples/screenshots/word-defect-p1.png" alt="Defect record in Word" width="260"></a></td>
    <td><a href="examples/screenshots/plain-language-guide.png"><img src="examples/screenshots/plain-language-guide.png" alt="Plain-language guide" width="260"></a></td>
  </tr>
  <tr>
    <th>Kitchen sink: every element (HTML)</th>
    <th>Kitchen sink in Word, page 1</th>
    <th>Kitchen sink in Word, page 2</th>
  </tr>
  <tr>
    <td><a href="examples/screenshots/kitchen-sink.png"><img src="examples/screenshots/kitchen-sink.png" alt="Kitchen sink in HTML" width="260"></a></td>
    <td><a href="examples/screenshots/word-kitchen-sink-p1.png"><img src="examples/screenshots/word-kitchen-sink-p1.png" alt="Kitchen sink in Word, page 1" width="260"></a></td>
    <td><a href="examples/screenshots/word-kitchen-sink-p2.png"><img src="examples/screenshots/word-kitchen-sink-p2.png" alt="Kitchen sink in Word, page 2" width="260"></a></td>
  </tr>
</table>

<details>
<summary>Full portal (every section type)</summary>

![Full sample portal](examples/screenshots/portal.png)

</details>

**Every output file is standalone**: one `.html` (CSS, TeleNeo fonts, logos, diagrams inlined) or `.docx` can be mailed or copied anywhere and keeps its look.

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

Then in your project ask the agent: *"Adopt the DT report kit golden format in this repo."*

## This repo is the golden format

The look is defined here and only here. Projects take it with `dtkit.py init` (new repo or existing Markdown kept in place),
`dtkit.py upgrade` (older or hand-copied kit) and prove it with `dtkit.py verify`. **Step-by-step for every case:
[ADOPTING.md](ADOPTING.md).** Changes to the look are made in this repo, recorded in `assets/kit-manifest.json` and
`tests/golden/`, and rolled out with `upgrade`.

## Repository layout

```
skills/dt-report-kit/           the skill (this folder is what gets installed)
  SKILL.md                      rules, install, per-change workflow, quality gate
  references/                   configuration.md · design-system.md · writing-conventions.md · azure-icons.md (generated) · agents-snippet.md
  assets/scripts/               build-docs.sh · build-docs.ps1 · publish.py · build_portal.py · plain_language.py · kitlib.py · fetch_scale.py · render_mermaid.py · svg2vsdx.py (Mermaid SVG → Visio) · filters/mermaid.lua · dtkit.py (init/upgrade/verify)
  assets/kit-manifest.json      version + hashes of every kit-owned file (what `dtkit.py verify` checks against)
  assets/report-assets/         scale-report.css · portal.css · scale-template.html · dt-reference.docx · mermaid-config.json · mermaid-styles.json (diagram presets + named classes) · diagram-icons/azure.json (Azure icon pack) · brand/ (favicons, DCS co-brand)
  assets/config/                example publish.yaml · portal.yaml · plain-language.yaml
tools/build_reference_docx.py   regenerates dt-reference.docx (Word styles, header, footer) from the Scale tokens
tools/build_icon_pack.py        regenerates diagram-icons/azure.json + references/azure-icons.md from tools/icon-src/azure/ (official Azure SVGs, V25)
brand/                          all T and DCS logo/favicon files (see brand/README.md)
tests/                          smoke tests (bash + PowerShell) — scaffold a throw-away project, build, assert
tests/golden/                   recorded golden look: HTML landmark skeletons + Word style snapshot (tests/golden.py)
install.sh · install.ps1        copy/link the skill into agent skill folders
adopt.sh · adopt.ps1            init / upgrade / verify a project (wrappers around dtkit.py)
examples/                       lorem-ipsum sample of every artefact (built with the kit, checked in CI) + screenshots
ADOPTING.md                     step-by-step: new repo, existing docs, upgrade, several doc sets, CI gate, changing the look
plugin.json                     agent-plugins manifest (Copilot CLI)
USAGE.md                        user guide: where to install, how to set up a project, daily use, troubleshooting
```

## Requirements (build machine)

pandoc ≥ 3 · Python 3.9+ with `pyyaml` · internet once per project for `fetch_scale.py` (downloads `@telekom/scale-components`, ~2 MB; build-time only) · mermaid-cli (`npm i -g @mermaid-js/mermaid-cli`; ≥ 11.10 for `azure:` icons) when reports contain ```` ```mermaid ```` fences. The Azure icon pack is part of the kit — no download at build time.

## Development

```bash
bash tests/smoke-test.sh            # or: pwsh tests/smoke-test.ps1
```
Both scaffold a project with `dtkit.py init`, fetch Scale, build, assert the key markup, compare the output with
`tests/golden/`, check that `verify` catches a drifted kit file and `upgrade` repairs it, and assert that an unlinked report
fails the build. CI runs them on Ubuntu and Windows. After an intentional look change: `python .../dtkit.py manifest`, then
in a kept fixture (`-Keep` / `SMOKE_KEEP=1`) `python ../../golden.py --update`, bump `plugin.json` and regenerate the manifest.
After replacing the Azure icon sources: `python tools/build_icon_pack.py` (CI runs it with `--check`).

## Licence

Kit code: MIT (see [LICENSE](LICENSE)). Brand assets under `brand/` are Deutsche Telekom / DCS trademarks for internal use.
Telekom Scale (`@telekom/scale-components`, MPL-2.0) and TeleNeoWeb fonts are downloaded at install time and are not part of this repository.
