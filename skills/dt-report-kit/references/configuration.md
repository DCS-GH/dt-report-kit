# Configuration reference

Three YAML files under `reports/` drive the build. All paths are relative to the repo root (the folder containing `scripts/`).
Example files: [assets/config/](../assets/config/).

## `publish.yaml` — build configuration (`publish.py`)

| Key | Required | Meaning |
|---|---|---|
| `project.name` | yes | App-bar name (bold) on every report and in the portal footer. |
| `project.subtitle` | no | Small line under the app-bar name; also used in the generated guide subtitle. |
| `project.org` | no | Footer organisation line. |
| `project.author` | yes | Author chip on project documents and the generated guide (reports use their own front matter). |
| `project.classification` | yes | Classification chip / footer text (e.g. `Internal`). |
| `project.portal` | no | Path of the portal; the T logo links to it. Omit to disable the link. |
| `project.cobrand_logo` | no | Second logo in every footer (report + portal). Path from repo root, e.g. `reports/assets/brand/dcs/DCS-logo-horizontal-RGB-invert.png`. Use the white/inverted variant (dark footer). |
| `project.cobrand_alt` | no | `alt` text for the co-brand logo. |
| `reports.globs` | yes | Markdown files that are reports (triplet rule + plain-language audit + portal link check). First glob's directory is the key prefix for `entries`. |
| `reports.exclude` | no | Globs to skip (e.g. `reports/README.md`). |
| `reports.assets_dir` | no | Where CSS, template, Word reference, `brand/` and `scale/` live. Default `reports/assets`. |
| `documents[]` | no | Markdown **without** front matter: `{path, title, subtitle}`. Author/date/classification come from `project`. Triplet rule applies; no plain-language entry needed. |
| `kickers[]` | no | `{match: <glob>, kicker: <text>}` — uppercase label above the title; first match wins. |
| `default_kicker` | no | Kicker when nothing matches. Default `Report`. |
| `plain_language.file` | no | The plain-language YAML. Default `reports/plain-language.yaml`. |
| `plain_language.guide` | no | Output path of the generated guide `.md` (then built as a triplet). `null` disables it. |
| `plain_language.exempt` | no | Report globs that need no entry and get no callout (index pages, the guide itself). |
| `plain_language.defect_id` | no | Regex; when a report path contains a match, the entry key is the ID (e.g. `EX-\d{3}`), otherwise the path under `reports/` without extension. |
| `plain_language.areas_source` / `areas_col` | no | CSV + column whose distinct values must each have an `areas.<value>` entry. Omit to skip. |
| `portal.config` | no | Portal YAML. Default `reports/portal.yaml`. |
| `portal.output` | no | Portal HTML. Default `reports/index.html`. |
| `hooks.pre[]` / `hooks.post[]` | no | Shell commands run before the triplets / after the checks (e.g. regenerate an index `.md` from registers). A failing post hook fails the build. |
| `checks.secrets[]` | no | Globs scanned for `PSK=`, `PRIVATE KEY`, `password=`, `Authorization: Bearer`. Binary extensions are skipped. |
| `checks.pandoc_toc_depth` | no | TOC depth for HTML and DOCX. Default `2`. |
| `mermaid.png_scale` | no | `mmdc -s` scale factor for the Word PNG. Default `2`. |
| `mermaid.style` | no | Default diagram preset for fences without a `%% style:` line: `dt` (default), `dt-colour` or `azure`. |
| `mermaid.curve` | no | Default flowchart line shape for fences without a `%% curve:` line: `basis`, `monotoneX`, `monotoneY`, `natural`, `cardinal`, `catmullRom`, `step`, `stepAfter`, `stepBefore`, `linear`, `bumpX`, `bumpY`. Unset = Mermaid's rounded orthogonal lines. |
| `mermaid.visio` | no | `true`: every diagram also gets an editable `<hash>.vsdx` (`scripts/svg2vsdx.py`, no extra tool) and the HTML figure an "Open in Visio" download; `--check` then requires the `.vsdx` too. Default `false`. |
| `mermaid.walkthrough` | no | Default playback of ```` ```walkthrough ```` step players: `manual` (default — reader presses Next) or `autoplay` (runs once when the figure scrolls into view). A fence overrides it with `mode:` in its YAML. |
| `mermaid.css` | no | Optional project CSS file appended to the preset CSS (becomes Mermaid `themeCSS`, embedded in every SVG). |
| `mermaid.icon_packs[]` | no | Extra Iconify JSON files (prefix read from the file) in addition to `<assets_dir>/diagram-icons/*.json`. |

CLI: `publish.py` (full build + checks) · `--only <md>...` (rebuild given files, no checks) · `--check` (checks only).
Checks: triplet freshness · every portal href resolves · every report linked from the portal · plain-language audit · secrets · every Mermaid fence rendered (+ `.vsdx` when `mermaid.visio`), every diagram preset and icon name known, every walkthrough step valid (follows a flowchart, has a title, names edge/node ids that exist).

## Mermaid diagrams (`render_mermaid.py` + `filters/mermaid.lua`)

A ```` ```mermaid ```` fence in any report/document is the diagram source. During the build `scripts/render_mermaid.py` hashes
each fence (sha1 of the trimmed source, 16 hex chars) and renders missing `<assets_dir>/mermaid-out/<hash>.svg` + `.png`
with mermaid-cli (`mmdc`), pruning orphans. `scripts/filters/mermaid.lua` then rewrites the fence per output format:
HTML → `<figure class="mermaid-figure">` with the SVG inlined (no JavaScript; the text uses the page's TeleNeo font);
DOCX → the PNG. Both come from one render. `mermaid-out/` is committed (part of the triplet). `render_mermaid.py --check`
verifies without `mmdc`.

The look of a diagram is assembled per fence from kit-owned files (all under `<assets_dir>/`; changing any of them, or
`mermaid.css`, re-renders every diagram via `mermaid-out/.theme`):

| File | Role |
|---|---|
| `mermaid-config.json` | base Mermaid config = the `dt` look (TeleNeoWeb, magenta Scale theme variables, `architecture.iconSize`). |
| `mermaid-styles.json` | `presets` (`dt`, `dt-colour`, `azure`: theme-variable overlays + CSS lines merged over the base into a temp config per render) and `classes` (named `classDef` values: `dt-*`, `pass`/`partial`/`fail`/…, `az-*`, and `link-*` for edges). A fence selects a preset with `%% style: <name>` in its first three lines, else `mermaid.style`, else `dt`; `%% curve: <shape>` in the same place sets the flowchart line shape (else `mermaid.curve`). Classes a fence uses (`class x name`, `x:::name`, `class e1 link-blue` on an edge id `A e1@--> B`) are appended as `classDef` lines for flowchart/graph/state diagrams — authors never write `classDef` or `style` themselves. |
| `diagram-icons/azure.json` | Iconify pack of the official Azure architecture icons (prefix `azure`, 633 icons + aliases, see `references/azure-icons.md`). Passed to `mmdc --iconPacksNamesAndUrls azure#file:///…` only for fences that reference `azure:`, so projects without icons work with any mermaid-cli version. Icon fences need mermaid-cli ≥ 11.10. |

Unknown preset names, unknown curve names and unknown `azure:<name>` references fail `--check` and the build with a message naming the fence's file.

### Visio copies (`mermaid.visio: true`, `scripts/svg2vsdx.py`)

For manual touch-ups — a one-off management slide, a provider's own template — every rendered diagram can also be written
as `<assets_dir>/mermaid-out/<hash>.vsdx`. `svg2vsdx.py` converts the rendered SVG (stdlib only, no Visio needed) into
native, editable Visio shapes: subgraphs → rectangles with the title on top; nodes → rectangle / rounded rectangle /
ellipse / exact polygon with the label as shape text; icon nodes and `architecture-beta` services → a group of the icon's
vector paths with the label beneath; edges → 1-D connectors with arrowheads, dash pattern and **dynamic glue** to their
source and target (move a box, the lines follow); edge labels → text boxes. Other diagram types (sequence, state, …)
come through as plain geometry and text. Colours are the rendered ones (gradients in icons become their middle colour);
the font is TeleNeo Office (Arial fallback). `mermaid-out/.visio` records the converter version so a kit upgrade
regenerates the `.vsdx` files without re-running mmdc.

The HTML figure gets `<a class="mermaid-visio" download>Open in Visio</a>`; `kitlib.make_standalone` inlines the file as a
`data:` URI so the page remains a single file (≈ 5–40 KB per diagram). Word gets no link — the `.vsdx` sits in
`mermaid-out/` next to the SVG/PNG, committed with the triplet. The Markdown stays the source: a `.vsdx` edited by hand is
overwritten on the next render of that fence (the hash changes when the fence changes), so hand edits belong in a copy.

### Walkthroughs (```` ```walkthrough ```` fence, `walkthrough.js`)

A ```` ```walkthrough ```` fence placed directly after a `flowchart` / `graph` fence holds the steps of a guided tour over
that diagram, as YAML — either the bare list or `mode: autoplay|manual` plus `steps:`:

```yaml
- edge: e1                      # id declared in the diagram: user e1@-- "1" --> fd
  title: Request reaches **Front Door**
  text: TLS terminates at the edge; the WAF policy runs here.   # Markdown inlines allowed
  figure: "~20 ms"              # latency, count, condition — shown as a pill
- edges: [e2, e3]               # several hops in one step (packets run in sequence)
  nodes: [web]                  # node ids to light up; without it the edge's target node lights up
  title: …
```

`filters/mermaid.lua` folds the pair into one figure. HTML: `<figure class="mermaid-figure walkthrough" data-walkthrough="manual|autoplay">`
with the diagram in `.wt-stage` and a `.wt-panel` (kicker, step counter, `ol.wt-steps`, Back / Replay / Play all / Next);
`<assets_dir>/walkthrough.js` (kit-owned, inlined once per page by `make_standalone`) shows one step at a time, marks the
step's edges `.wt-active` (Telekom magenta, 3 px) and earlier edges `.wt-done`, dims the rest, lights the named or
targeted nodes and sends a packet (`<circle class="wt-packet">` + SMIL `animateMotion` along the edge path) — no
library, honours `prefers-reduced-motion` (highlight only). Without JavaScript or in print, every step is listed beside
the diagram. DOCX: the PNG followed by the steps as a numbered list (*title — text (figure)*). The walkthrough does not
change the diagram hash; the SVG/PNG are the same files as without it.

`render_mermaid.py --check` fails the build when a walkthrough fence does not directly follow a mermaid fence, the
diagram is not a flowchart, the YAML is not a list of maps, a step lacks a `title` or highlights nothing, or an `edge` /
`node` id is not in the diagram source (edges must be declared with the `e1@` syntax).

Install mermaid-cli once: `npm i -g @mermaid-js/mermaid-cli`. Linux CI/WSL additionally needs the headless-Chromium
libraries (`libnss3 libnspr4 libatk1.0 libatk-bridge2.0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2
libgbm1 libasound2 libpango-1.0 libcairo2`); on Windows `build-docs.ps1` falls back to `npx -y @mermaid-js/mermaid-cli`
automatically. Puppeteer downloads its browser into `~/.cache/puppeteer` (override with `PUPPETEER_CACHE_DIR`).

## `portal.yaml` — single-page portal (`build_portal.py`)

Placeholders in any text: `{total}` `{evidenced}` `{pct}` (primary source), `{n:<source>}`, `{sections:<type>}`, `{items:<section-id>}`, `{today}`.

### `hero`
`short` (sidebar brand line) · `status_line` · `kicker` · `title` · `subtitle` · `verdict` · `verdict_class` (`notrun|pass|partial|fail|blocked`) · `classification` · `org` (fall back to `project.*`).

### `sources`
Named CSV files: `{file, status_col, not_run}`. The **first** source is primary and drives `{total}`/`{evidenced}`. Rows with an empty status get `not_run` (default `NOT-RUN`). `evidenced` = rows whose status ≠ `not_run`.

### `status`
`value → class` map; order = KPI tile / bar segment order. Classes: `pass partial fail inconclusive blocked ns notrun`. Prefix-tolerant (`Out-for-now (owner)` matches `Out-for-now`). Add project vocabularies here.

### `sections[]`
Each item has `id`, `type`, `title`, optional `nav` (sidebar label), `note` (paragraph above/below). `- group: <label>` inserts a sidebar group header.

| type | keys | renders |
|---|---|---|
| `kpis` | `source`, `figures[] {label, measure, source?, section?}`, `note` | big figures + one tile per status + distribution bar. Measures: `total`, `evidenced`, `evidenced_of_total`, `items` (count of a section's items), `count:<source>:<col>:<prefix1\|prefix2>`. |
| `breakdown` | `source`, `by` (column), `render: cards\|table`, `labels {value: label}`, `plain_areas: true` | per-group evidenced/total with bars; table variant shows top-4 statuses, optional plain-language area text. |
| `cards` | `items[] {id\|tag, title, severity\|date, area\|stat, summary, report, plain}`, `defect: true`, `empty`, `after[] {title, items[] {title, report\|text}}` | report cards with HTML/Word/Markdown links (shown if the files exist) and an "In plain terms" panel from `entries.<plain\|id\|report>`. |
| `table` | `source` **or** `items[]`, `columns` (list or `{key: header}`), `badge {col: status\|finding}`, `code [cols]`, `count_sep {col: ";"}`, `plain_col`, `empty` | data table; `finding` classifier: DEFECT→fail, CANDIDATE→partial, LESSON→blocked, NOT-SUPPORTED/OUT→ns. `plain_col` appends the one-liner `entries.<first column>` under that cell. |
| `explorer` | `source`, `columns {key: header}`, `id_col`, `status_col`, `filters []`, `search []`, `detail {key: label}`, `flag {col, value, label, on}` | interactive table: search box, one select per filter, click a row for the detail fields, badge on `on` column when `col == value`. |
| `facts` | `items[] {title, body}` | fact tiles (body is HTML). |
| `timeline` | `items[] {date, text}` | vertical timeline. |
| `list` | `items[]` (strings), `empty` | bullet list. |
| `links` | `items[] {title, report\|text}`, `note` | list with HTML/Word/Markdown links; `report` is a base path relative to the portal without extension. |
| `html` | `body` | raw HTML with placeholders. |
| `plain_language` | — | intro, how-to-read, levels and results tables from `plain-language.yaml`, link to the guide. Gets the "start here" styling. |
| `glossary` | — | table from `plain-language.yaml → glossary`. |

## `plain-language.yaml` — non-technical layer (`plain_language.py`)

| Key | Meaning |
|---|---|
| `intro` | Lead paragraph of the "Start here" section and the guide. |
| `how_to_read` | Paragraph explaining result + confidence level. |
| `results {LABEL: text}` | Meaning of each result word (rendered as badges). |
| `levels {LEVEL: text}` | Confidence levels (e.g. `UI`, `CFG`, `DP`). |
| `glossary {term: text}` | Every term used in the portal. |
| `areas {value: {what, found, why}}` | One per distinct `areas_col` value in `areas_source`. `found` may be empty. |
| `entries {key: {...}}` | One per report (key = path under `reports/` without extension) or defect (key = ID). Fields `what`, `found`, `why` required; `title` optional; `severity_plain` marks a defect. A plain **string** value is a one-liner for a table row ID (not audited). |

Outputs: the `::: {.plain-language}` callout injected after the front matter of every non-exempt report, the "In plain terms"
panels on portal cards, and the generated guide (`plain_language.guide`) with results, levels, defects, areas, reports, one-liners, glossary.
Audit fails on: report without entry · empty `what/found/why` · entry without report · area value without `areas` entry.

## Front matter of a report

`title`, `date`, `author`, `classification` required; `subtitle` optional. See [writing-conventions.md](writing-conventions.md).

## Environment variables (entry points)

| Variable | Used by | Meaning |
|---|---|---|
| `PANDOC_DIR` | `build-docs.sh`, `build-docs.ps1` | Directory prepended to PATH when pandoc is not globally installed. |
| `PYTHON` | both | Interpreter to use (default `python3` / `python`). |
| `MMDC` | `render_mermaid.py` | mermaid-cli command (default `mmdc`; e.g. `npx -y @mermaid-js/mermaid-cli`). `build-docs.sh` sources `~/.nvm/nvm.sh` when `mmdc` is not on PATH. |
| `PUPPETEER_CACHE_DIR` | mermaid-cli | Where puppeteer keeps the headless browser (default `~/.cache/puppeteer`). |
| `MMDC_NO_SANDBOX` | `render_mermaid.py` | Set to `1` to launch headless Chromium with `--no-sandbox` (CI runners and containers that report "No usable sandbox"). Leave unset on workstations. |
