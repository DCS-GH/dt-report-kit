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
| `mermaid.version` | no | npm dist-tag or version of `mermaid` vendored by `fetch_scale.py` into `<assets_dir>/mermaid/`. Default `latest`. |
| `mermaid.png_scale` | no | `mmdc -s` scale factor for the Word PNG. Default `2`. |
| `mermaid.css` | no | Optional CSS file passed to `mmdc --cssFile` when pre-rendering. |

CLI: `publish.py` (full build + checks) · `--only <md>...` (rebuild given files, no checks) · `--check` (checks only).
Checks: triplet freshness · every portal href resolves · every report linked from the portal · plain-language audit · secrets · every Mermaid fence rendered.

## Mermaid diagrams (`render_mermaid.py` + `filters/mermaid.lua`)

A ```` ```mermaid ```` fence in any report/document is the diagram source. During the build `scripts/render_mermaid.py` hashes
each fence (sha1 of the trimmed source, 16 hex chars) and renders missing `<assets_dir>/mermaid-out/<hash>.svg` + `.png`
with mermaid-cli (`mmdc`), pruning orphans. `scripts/filters/mermaid.lua` then rewrites the fence per output format:
HTML → `<figure class="mermaid-figure"><pre class="mermaid">…</pre><noscript><img …svg></noscript></figure>` (rendered live
by the vendored `mermaid.min.js`, themed with Scale tokens); DOCX → the PNG. `mermaid-out/` is committed (part of the
triplet), `mermaid/` (the JS) is fetched like `scale/`. `render_mermaid.py --check` verifies without `mmdc`.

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
