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
| Walkthrough player (opt-in) | ```` ```walkthrough ```` fence after a flowchart fence | Step-by-step tour over the diagram in the HTML: active hop in magenta with a travelling packet, step text and figure, Back / Replay / Play all / Next; Word gets the diagram plus the numbered steps |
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

## Diagrams (since 1.3.0)

A ```` ```mermaid ```` fence is the only diagram source. Three independent layers decide how it looks — all chosen inside the fence, no raw colours, no hand-made SVG:

| Layer | What it controls | How to choose it |
|---|---|---|
| **Preset** | defaults for nodes, groups, lines, labels | first fence line `%% style: dt` (magenta, default — existing diagrams unchanged) · `%% style: dt-colour` (Telekom palette for zones, tiers, status) · `%% style: azure` (Microsoft Learn look: Azure-blue borders, icon cards, numbered-step pills). Project default: `publish.yaml → mermaid.style` |
| **Named classes** | colour of one node, group or arrow | `class vnet az-vnet` · `db:::fail` · `tier:::dt-blue` · arrows via an id: `A e1@-- "1" --> B` + `class e1 link-azure`. Sets: `dt-*`, status `pass/partial/fail/blocked/…`, Azure containers `az-cloud/region/rg/vnet/subnet/zone/onprem/external/service`, edges `link-*` |
| **Icons** | the picture inside a node | `web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }` (flowchart) · `service web(azure:app-services)[App Service]` (`architecture-beta`). Official Azure architecture icons, V25, 633 names + aliases (`vm`, `aks`, `sql`, `keyvault`, `vnet`, `front-door`, …), embedded unchanged, offline |
| **Lines** | shape of the arrows | `%% curve: basis` (smooth) · `monotoneX` · `natural` · `step` · `linear` — second fence line or `publish.yaml → mermaid.curve`; default is rounded orthogonal |
| **Visio** | an editable copy | `publish.yaml → mermaid: { visio: true }` writes `mermaid-out/<hash>.vsdx` per diagram (native shapes, icon groups, connectors glued where Mermaid drew them) and adds "Open in Visio" under the HTML figure |
| **Walkthrough** (since 1.4.0) | a guided tour, hop by hop | a ```` ```walkthrough ```` fence directly after the flowchart: YAML steps with `edge: e1` / `nodes: [web]`, `title`, `text`, `figure`. HTML gets a Scale-styled step player (the hop lights up in magenta, a packet travels the arrow, Back / Replay / Play all / Next); Word gets the diagram and the numbered steps. `mode: autoplay` or `publish.yaml → mermaid.walkthrough` for self-running tours. Unknown ids fail the build |

Everything combines: `dt` + a shaded group and a red node, `dt-colour` + Azure icons for a hybrid landscape, `azure` + `az-*` + icons for the Learn look, any preset + coloured/curved arrows. The build fails on an unknown preset, curve or icon name. The cheat sheet with every combination rendered is [examples/reports/diagram-styles.md](examples/reports/diagram-styles.md) ([HTML](examples/reports/diagram-styles.html)); a worked architecture report is [azure-architecture.md](examples/reports/azure-architecture.md). Catalogue of icon names: [azure-icons.md](skills/dt-report-kit/references/azure-icons.md).

This fence in a report …

````markdown
```mermaid
%% style: azure
%% curve: monotoneX
flowchart LR
  user([Users]) e1@-- "1" --> fd@{ icon: "azure:front-door", label: "Front Door", pos: "b", h: 56 }
  fd e2@-- "2" --> web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }
  web e3@-- "3" --> sql@{ icon: "azure:sql-database", label: "SQL Database", pos: "b", h: 56 }
  web e4@-- "secrets" --> kv@{ icon: "azure:key-vaults", label: "Key Vault", pos: "b", h: 56 }
  web e5@-. "telemetry" .-> mon@{ icon: "azure:monitor", label: "Azure Monitor", pos: "b", h: 48 }
  class e1,e2,e3 link-azure
  class e4 link-azure-security
  class e5 link-grey
```
````

… builds to this (inline SVG in the HTML, PNG in Word, optional `.vsdx`):

![Azure preset with official icons, coloured request/security/telemetry arrows and smooth lines](examples/reports/assets/mermaid-out/da75a8f99a7f2888.png)

(The icon pack and presets live in the kit, so GitHub's own Mermaid preview cannot show this fence — the build can.)

Add a ```` ```walkthrough ```` fence under it and the same figure becomes a step player — one hop at a time, the active
arrow in magenta with a travelling packet, step title, text and a figure pill, Back / Replay / Play all / Next:

![Walkthrough: the request path played step by step beside the diagram](examples/screenshots/request-walkthrough.png)

Worked sample: [request-walkthrough.md](examples/reports/request-walkthrough.md) ([HTML](examples/reports/request-walkthrough.html) — open locally to play it).

## Install

```powershell
git clone https://github.com/DCS-GH/dt-report-kit.git; cd dt-report-kit; .\install.ps1          # Windows → ~/.agents/skills
```
```bash
git clone https://github.com/DCS-GH/dt-report-kit.git && cd dt-report-kit && bash install.sh     # bash/WSL/macOS
```

Other options (plugin packaging, ZIP copy, repo-scoped, Claude/Codex folders, submodule) and the full walkthrough:
**[USAGE.md](USAGE.md)**. ChatGPT / Claude project? The repo is public: the assistant downloads the skill from GitHub and
installs pandoc, Scale and the diagram renderer itself ([USAGE.md §2E](USAGE.md)).

Then in your project ask the agent: *"Adopt the DT report kit golden format in this repo."*

## This repo is the golden format

The look is defined here and only here. Projects take it with `dtkit.py init` (new repo or existing Markdown kept in place),
`dtkit.py upgrade` (older or hand-copied kit) and prove it with `dtkit.py verify`. **Step-by-step for every case:
[ADOPTING.md](ADOPTING.md).** Changes to the look are made in this repo, recorded in `assets/kit-manifest.json` and
`tests/golden/`, and rolled out with `upgrade`.

### Upgrading a project to 1.4.x

```bash
cd <kit checkout> && git pull && bash install.sh            # Windows: .\install.ps1
python ~/.agents/skills/dt-report-kit/assets/scripts/dtkit.py upgrade <docs root>
cd <docs root> && bash scripts/build-docs.sh                # .\scripts\build-docs.ps1 — re-renders every diagram once
```

Existing diagrams render identically (`dt` is the default); the presets, classes, icons, curves, the Visio export and the
walkthrough player are opt-in per fence or per `publish.yaml`. 1.4.0 adds one kit file (`reports/assets/walkthrough.js`). Azure icons need mermaid-cli ≥ 11.10 (`npm i -g @mermaid-js/mermaid-cli@latest`).
The upgrade adds the icon pack (`reports/assets/diagram-icons/azure.json`, ~1.5 MB) and `mermaid-styles.json` once per
project; commit them with the rebuilt triplets and `.dt-report-kit.json`. Full path: [ADOPTING.md §C](ADOPTING.md#c-existing-repo-with-an-older-or-hand-copied-kit).

## Repository layout

```
skills/dt-report-kit/           the skill (this folder is what gets installed)
  SKILL.md                      rules, install, per-change workflow (incl. diagram presets/classes/icons, walkthroughs), quality gate
  references/                   configuration.md · design-system.md · writing-conventions.md · azure-icons.md (generated) · agents-snippet.md
  assets/scripts/               build-docs.sh · build-docs.ps1 · publish.py · build_portal.py · plain_language.py · kitlib.py · fetch_scale.py · render_mermaid.py · svg2vsdx.py (Mermaid SVG → Visio) · filters/mermaid.lua · dtkit.py (init/upgrade/verify)
  assets/kit-manifest.json      version + hashes of every kit-owned file (what `dtkit.py verify` checks against)
  assets/report-assets/         scale-report.css · portal.css · scale-template.html · dt-reference.docx · mermaid-config.json · mermaid-styles.json (diagram presets + named classes) · diagram-icons/azure.json (Azure icon pack) · walkthrough.js (step player) · brand/ (favicons, DCS co-brand)
  assets/config/                example publish.yaml · portal.yaml · plain-language.yaml
tools/build_reference_docx.py   regenerates dt-reference.docx (Word styles, header, footer) from the Scale tokens
tools/build_icon_pack.py        regenerates diagram-icons/azure.json + references/azure-icons.md from tools/icon-src/azure/
tools/icon-src/azure/           official Azure architecture icons (V25 download, unchanged) + Microsoft terms; see its README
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

Kit code: MIT (see [LICENSE](LICENSE)). Brand assets under `brand/` (and their copy in the skill) are Deutsche Telekom / DCS
trademarks, not covered by the MIT licence; use them only for Deutsche Telekom / DCS work.
Telekom Scale (`@telekom/scale-components`, MPL-2.0) and TeleNeoWeb fonts are downloaded at install time and are not part of this repository.
Azure architecture icons (`tools/icon-src/azure/`, `diagram-icons/azure.json`) are © Microsoft and used under Microsoft's icon
terms (architecture diagrams, training material and documentation only; never cropped, recoloured or used for other products —
see [tools/icon-src/azure/README.md](tools/icon-src/azure/README.md)).

## Changelog

| Version | Changes |
|---|---|
| **1.4.0** | Walkthrough player (opt-in): a ```` ```walkthrough ```` fence after a flowchart turns the HTML figure into a step-by-step tour — active edge in Telekom magenta with a travelling packet, lit target node, step title/text/figure, Back / Replay / Play all / Next, progress dots, keyboard arrows, `prefers-reduced-motion` honoured; Word and print get the diagram plus the numbered steps. `mode: autoplay` per fence or `publish.yaml → mermaid.walkthrough`. `--check` fails on an orphan walkthrough, a non-flowchart, a missing title or an edge/node id not in the diagram. New kit file `walkthrough.js`; new sample page `request-walkthrough`. Diagrams without a walkthrough render byte-identical to 1.3. |
| 1.3.2 | Repo is public: chat assistants (ChatGPT / Claude projects) download the skill straight from GitHub at a version tag; the uploaded ZIP is only the fallback. Brand note reworded (trademarks, not covered by the MIT licence). CI tags `v<version>` on every version bump. |
| 1.3.1 | `dtkit.py verify` names the cause when a project is stamped with the kit's version but files differ (pre-release copy / local edit) and prints the upgrade command; CI refuses kit-owned changes without a version bump. |
| 1.3.0 | Diagram style presets `dt` / `dt-colour` / `azure` (`%% style:`), named node/group classes (`dt-*`, status, `az-*`), official Azure icon pack (`azure:<name>`, 633 icons, offline), edge colours (`link-*` on `A e1@--> B`) and curve shapes (`%% curve:`), optional Visio export (`mermaid.visio`, editable `.vsdx` + "Open in Visio"), `--check` fails on unknown preset/curve/icon, new sample pages `diagram-styles` and `azure-architecture`. `dt` output byte-identical to 1.2. |
| 1.2.0 | Standalone outputs (fonts, CSS, logos, diagrams inlined in every `.html`; everything embedded in `.docx`), Telekom Scale look in Word (`dt-reference.docx` generated from tokens), co-brand logo, sample gallery in `examples/`. |
| 1.1.0 | Golden-format tooling: `dtkit.py init / upgrade / verify`, kit manifest, recorded golden look (`tests/golden`), ADOPTING.md; Mermaid pre-rendering with mmdc (SVG in HTML, PNG in Word). |
| 1.0.0 | Portable kit: Markdown → `.html` + `.docx` triplets, plain-language box and guide, YAML/CSV portal, fail-on-drift build, bash + PowerShell. |
