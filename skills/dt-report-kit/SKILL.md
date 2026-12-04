---
name: dt-report-kit
description: 'Publish project documentation in the Deutsche Telekom / Telekom Scale look & feel: every Markdown report or document becomes a .md + .html + .docx triplet (pandoc, TeleNeoWeb, magenta design tokens, DT-branded Word reference), a plain-language "In plain terms" box is injected into every report, a single-page portal (sidebar, hero verdict, KPI tiles, cards, explorer, timeline) is generated from YAML + CSV, Mermaid diagrams render once for HTML and Word with style presets (dt magenta, dt-colour Telekom palette, azure Microsoft Learn look), named colour classes, the official Azure architecture icon set, coloured/curved arrows, an optional editable Visio copy and an optional animated step-by-step walkthrough over a diagram, and the build fails on stale artefacts, unlinked reports, missing plain-language entries or unknown diagram presets/icons/walkthrough ids. Runs on bash/WSL and native PowerShell. Use when a project needs reports, assessments, validation results, defect records, architecture documents or project documents for management and provider audiences, when drawing Azure or network architecture diagrams with official icons, when setting up reports/ in a new repo, when asked for "the DT report look", when adopting, upgrading or verifying the golden report format in a new or existing repo, or when an existing pipeline drifts from this standard.'
argument-hint: 'e.g. "set up the DT report kit in this repo", "add a portal", "rebuild the docs", "add a defect record with plain-language note", "draw the Azure target architecture with official icons", "export the diagrams to Visio", "animate the request path step by step"'
---

# DT report kit

Markdown is the source; `.html`, `.docx` and the portal are generated and never hand-edited. The kit ships as
[assets/](assets/) (scripts, CSS, pandoc template, Word reference, brand images, example configs) plus references:
[configuration.md](references/configuration.md) (every YAML key), [design-system.md](references/design-system.md)
(tokens, classes, badge colours, diagram palette), [writing-conventions.md](references/writing-conventions.md) (front matter, skeletons,
plain-language style, diagram styles), [azure-icons.md](references/azure-icons.md) (every `azure:<name>` icon),
[agents-snippet.md](references/agents-snippet.md) (paste into the project's AGENTS.md).

## Rules (non-negotiable)

0. **Every output file is standalone.** A single `.html` or `.docx` can be mailed or copied anywhere and keeps its exact look: HTML inlines CSS, TeleNeo fonts, logos and diagrams (and the optional Visio copy of each diagram); DOCX embeds images, logos and styles. Links to other reports stay links.
1. **Triplet rule.** Every `.md` matched by `publish.yaml` has an `.html` and `.docx` beside it, no older than the `.md`. Build fails otherwise.
2. **One design system.** Only `--telekom-*` tokens from the vendored `@telekom/scale-components` bundle (TeleNeoWeb offline). No raw colours, no other fonts/frameworks. Word uses `dt-reference.docx`. Diagrams colour only through the kit's named classes and presets (`mermaid-styles.json`); the single vendor exception is the `azure` preset / `az-*` classes (Microsoft's diagram palette) and the official Azure icons, which are embedded unchanged.
3. **Plain-language layer is mandatory.** Each report/defect has a `what / found / why` entry in `plain-language.yaml`, written for a product manager (no IDs, no jargon). Missing entry = failed build.
4. **Numbers are computed, never typed.** KPIs, bars and counts come from CSV; YAML prose never restates counts.
5. **Portal links everything.** Every built report is reachable from `reports/index.html`; every portal href resolves.
6. **No secrets in artefacts.** The build scans for PSKs, private keys, passwords, bearer tokens.
7. **Fixed result vocabulary/colours** (design-system): `PASS` green · `PASS-WITH-LIMITATION`/`PARTIAL` amber · `FAIL`/`DEFECT*` red · `BLOCKED` blue · `INCONCLUSIVE`/`RETEST` grey · `NOT-APPLICABLE` violet · `NOT-RUN` faint. Extend via `portal.yaml → status`, never with new colours.
8. **The kit is copied in, not linked out.** A project builds standalone from its own `scripts/` and `reports/assets/`.
9. **This kit is the golden format.** Kit-owned files are never edited in a project; they are installed, upgraded and
   verified only with `assets/scripts/dtkit.py` (`init` / `upgrade` / `verify`). Look changes are made in the kit repo.

## A. Adopt in a project (new or existing) — follow ADOPTING.md

The step-by-step guide is `ADOPTING.md` in the kit repo (github.com/DCS-GH/dt-report-kit). Pick the path:
**A** new repo · **B** existing Markdown docs (kept in place, any folder) · **C** older or hand-copied kit → upgrade ·
**D** several doc sets in one repo. The commands are the same on every path (`ROOT` = folder that holds `scripts/` + `reports/`):

```bash
KIT=<path to this skill folder>/assets/scripts/dtkit.py
python3 "$KIT" init ROOT --name "<Project>" --author "<You>" --org "<Org>"   # A/B: kit files, configs (only if missing), stamp, .gitignore
python3 "$KIT" upgrade ROOT [--dry-run]                                    # C: refresh kit-owned files only; never YAML/CSV/MD
python3 "$KIT" verify ROOT                                                 # exit 1 on drift from the golden format
cd ROOT && python3 scripts/fetch_scale.py && bash scripts/build-docs.sh     # PowerShell: python scripts\fetch_scale.py; .\scripts\build-docs.ps1
```

Prereqs: `pandoc` ≥ 3 on PATH, Python 3.9+ with `pyyaml`; mermaid-cli for ```` ```mermaid ```` fences (≥ 11.10 when
`azure:` icons are used) ([configuration.md §Mermaid](references/configuration.md)).

After `init`: edit `reports/publish.yaml` (subtitle, classification, globs pointing at the existing Markdown, documents,
kickers, optional `cobrand_logo`; `mermaid.style` = default diagram preset, `azure` for an Azure-centred project,
`mermaid.visio: true` when editable Visio copies are wanted), `reports/portal.yaml` (hero, CSV sources, sections) and `reports/plain-language.yaml`
(intro, one entry per report). Paste the agents snippet into AGENTS.md. `init` already ignores `<assets_dir>/scale/` and
(`fetch_scale.py` recreates it; build-time only); `reports/assets/mermaid-out/` **is committed** as part of the triplet.
Chat sandbox (ChatGPT / Claude project, skill downloaded from the public repo or uploaded as a ZIP): install Scale, pandoc and the
diagram renderer as in [chat-sandbox.md](references/chat-sandbox.md), then continue here.
Commit `.dt-report-kit.json` (the version stamp `verify` checks against). For existing docs (path B), also retire the
previous HTML/Word generators: one look only.

## B. Every change to a report or document

1. Write/update the `.md` (front matter per writing-conventions; `documents:` get metadata from `publish.yaml`).
   Procedures are never squeezed into a paragraph or table cell: heading + **Who** line per step group, numbered steps one
   action per line, UI paths in **bold**, form values in a *Field | Value* table ([writing-conventions §Procedures](references/writing-conventions.md)).
   Diagrams go in ```` ```mermaid ```` fences — the build renders them once (inline SVG in HTML, PNG in Word); never paste raw SVG/HTML.
   Pick the look per diagram ([writing-conventions §Diagram styles](references/writing-conventions.md)): nothing = `dt`
   (magenta, as always) · `%% style: dt-colour` as the first fence line = Telekom palette for zones/tiers/status ·
   `%% style: azure` = Microsoft Learn look. Colour single nodes/groups only with the named classes (`class vnet az-vnet`,
   `db:::fail`, `tier:::dt-blue`; edges via an id: `A e1@--> B` + `class e1 link-blue`), never `style`/`classDef`.
   `%% curve: basis` as the second line gives smooth lines. Azure services: `web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }`
   (names in [azure-icons.md](references/azure-icons.md)); the build fails on unknown presets or icons. `publish.yaml → mermaid.visio: true`
   adds an editable `.vsdx` per diagram ("Open in Visio" under the HTML figure) for manual touch-ups; the fence stays the source.
   To explain a flow hop by hop (a request path, a failover, a reproducer), add a ```` ```walkthrough ```` fence directly
   after the flowchart fence: a YAML list of steps, each with `edge: e1` (the diagram's `A e1@--> B` id) and/or `nodes: [web]`,
   a `title`, optional `text` and `figure` ("~20 ms"). The HTML figure becomes a step player (active hop in magenta with a
   travelling packet, Back / Replay / Play all / Next); Word gets the diagram plus the numbered steps. Unknown ids fail the
   build ([writing-conventions §Walkthroughs](references/writing-conventions.md)).
2. Add/update its `plain-language.yaml` entry (`what / found / why`; defects also `title`, `severity_plain`).
3. Register it in `portal.yaml` (`cards` item with `report:` or a `links` item).
4. Update CSV registers; never counts in prose.
5. Build: `bash scripts/build-docs.sh` or `.\scripts\build-docs.ps1` (single file: pass its path; checks only: `--check` / `-Check`).
6. Done only when the build prints `build OK`. Commit `.md`, `.html`, `.docx`, YAML and CSV together.

## C. Adapting the look (rare — ask first; only in the kit repo, then `dtkit.py manifest`, `tests/golden.py --update`, version bump)

- Change **which token** is used in `scale-report.css` / `portal.css`; never add raw values (`#fdf0f7` fallback is the single allowed literal).
- App bar, footer organisation, portal link, co-brand logo: `publish.yaml → project`, not the template.
- Word styles: `dt-reference.docx` is generated from the Scale tokens by `tools/build_reference_docx.py` in the kit repo; change it there, never by hand.
- Diagram presets and named classes live in `mermaid-styles.json` (token values; design-system §Diagram palette); the Azure icon pack
  `diagram-icons/azure.json` and `references/azure-icons.md` are generated by `tools/build_icon_pack.py` from `tools/icon-src/azure/`.

## Quality gate

- [ ] `python scripts/dtkit.py verify .` prints `golden format (...): OK`
- [ ] build prints `build OK`
- [ ] portal opens offline: TeleNeoWeb renders, magenta T logo, favicon in tab, sidebar scroll-spy and explorer filters work
- [ ] report HTML: app bar → kicker/title/chips → "In plain terms" box → body → dark footer (co-brand if configured)
- [ ] `.docx`: T-logo header, magenta kicker, title, chips, "In plain terms" box, badge colours, dark footer with page numbers
- [ ] every `.html` is standalone: copy one file anywhere and it still looks identical (the build checks for external asset references)
- [ ] diagrams: the right preset for the picture (`dt` flows · `dt-colour` zones/tiers/status · `azure` Azure workloads with `azure:<icon>` nodes), colours only via named classes, every arrow ends on its target in the rendered PNG, a legend line when line/border semantics are introduced
- [ ] `git status` shows `.md`, `.html`, `.docx` (and `reports/assets/mermaid-out/`) changing together
