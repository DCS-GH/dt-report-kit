# Design system reference — Telekom Scale for reports and portals

Source of truth: `@telekom/scale-components` (npm, MPL-2.0, `next` dist-tag = 3.x beta) and `@telekom/design-tokens`.
`fetch_scale.py` vendors `dist/scale-components.css` (contains the `@font-face` for TeleNeoWeb and every `--telekom-*`
custom property, light + dark) and `dist/fonts/`. Only the CSS and fonts are used; no web components are instantiated.

**Golden format.** The kit repo (github.com/DCS-GH/dt-report-kit) is the reference for this look. Its kit-owned files are
pinned in `assets/kit-manifest.json` and checked in projects with `dtkit.py verify`. The rendered result (HTML landmark
skeleton of the report, defect, document and portal pages, plus the Word style fonts, sizes and colours) is recorded in the
repo's `tests/golden/` and compared on every CI run. Anything on this page changes only through a kit release (ADOPTING.md §F).

## Page anatomy

### Report page (`scale-template.html` + `scale-report.css`)

```
<body data-mode="light">
  header.scl-app-bar        sticky, white surface, app-bar shadow; magenta T logo (SVG inline) · app name + small subtitle · right-aligned author/classification
  div.scl-doc-header        canvas-subtle band, bottom hairline; .scl-kicker (uppercase magenta caption) → h1.scl-doc-title → .scl-doc-subtitle → .scl-doc-meta chips (classification=primary chip, date, author)
  main                      72rem max width; pandoc body incl. TOC (depth 2) and the injected ::: {.plain-language} callout first
  footer.scl-footer         ui-extra-strong (near-black) band, white text, small logo · "Org — Project · Classification · Generated date" · muted "Design: Telekom Scale · TeleNeoWeb"
```

Body typography: `--telekom-typography-font-family-sans` (TeleNeoWeb), body size token, standard line spacing.
h1 headline-2 extra-bold · h2 headline-3 with bottom hairline · h3 callout bold · h4 body bold.
Tables: caption-size text, surface-subtle header row with border-standard underline, faint row dividers, hover fill.
Code: Consolas/SF Mono stack at 0.8125rem, surface-subtle background, small radius; `pre` gets a faint border.
Blockquote = informational notification (informational-subtle background, bold informational left rule).

### Portal page (`build_portal.py` + `portal.css`)

```
div.layout (flex)
  nav.side                  16rem sticky sidebar, surface background, right hairline; .brand (logo + short name + status line); .grp uppercase group labels; a.active magenta left rule
  div.content
    div.hero#overview       surface, inset magenta left rule; .kicker · h1 · .sub · .verdict pill (class notrun|pass|partial|fail|blocked)
    section (repeated)      raised card: surface, radius-large, shadow-raised-standard, margin 8/10 spacing; h2 first
    footer.scl-footer       same as report
```

Section building blocks (all classes below exist in `portal.css`):

| Block | Markup | Use |
|---|---|---|
| Big numbers | `.big` + child `span` for the "/ total" | 3–4 headline figures side by side |
| KPI tiles | `.kpis > .kpi.<status> > .n + .l` | one tile per status present |
| Stacked bar | `.bar > .seg.<status>[style=width:%]` | distribution; also inside tables |
| Cards grid | `.cards > .card[.defect] > .card-head(.tag[.fail] + .date/.sev) + h3 + .stat + p + details.plain + .links > a.lnk` | phase reports, defect records |
| Facts grid | `.facts > .fact > h4 + p` | architecture, methodology bullets (magenta left rule) |
| Timeline | `ul.timeline > li > .tdate + span` | dated events |
| Explorer | `.toolbar (input#q, select…)` + `table#mx` with `tr.row` / `tr.detail td.wrap` | filterable CSV table with click-to-expand |
| Badge | `span.badge.<status>` | any status word in a table cell |
| Notes | `p.note` | secondary sentences under headings/tables |
| Plain panel | `details.plain > summary "In plain terms" + .pl-title + .pl-sev + p×3` | collapsed by default on cards |
| Inline plain | `div.pl-inline` (+ `i` for the "found" part) | one-liners under table cells |
| Start-here | `section.starthere` + `p.lead` | the plain-language landing section (magenta left rule) |

## Status → class → token map (fixed)

| Class | Meaning (default vocabulary) | Badge/KPI background → text | Bar segment |
|---|---|---|---|
| `pass` | PASS, OK, Ready | `functional-success-subtle` → `text-and-icon-on-subtle-success` | `functional-success-standard` |
| `partial` | PASS-WITH-LIMITATION, PARTIAL, Ready with conditions, candidate | `functional-warning-subtle` → `on-subtle-warning` | `functional-warning-standard` |
| `fail` | FAIL, DEFECT, DEFECT-CANDIDATE, Not ready | `functional-danger-subtle` → `on-subtle-danger` | `functional-danger-standard` |
| `blocked` | BLOCKED, LESSON, disruptive marker | `functional-informational-subtle` → `on-subtle-informational` | `functional-informational-standard` |
| `inconclusive` | INCONCLUSIVE, RETEST, Unconfirmed, Insufficient evidence | `ui-subtle` → `text-and-icon-additional` | `ui-strong` |
| `ns` | NOT-APPLICABLE, NOT-SUPPORTED, Out of scope | `additional-violet-subtle` → `on-subtle-violet` | `on-subtle-violet` |
| `notrun` | NOT-RUN, planned | `ui-faint` → `text-and-icon-additional` | `ui-faint` |

Primary accent everywhere: `--telekom-color-primary-standard` (magenta) for logo, kicker, active nav, `.tag`, `.big`, card `.stat`, link buttons, left rules. Text links: `--telekom-color-text-and-icon-link-standard`.

## Tokens actually used (do not stray)

- Colour: `background-canvas`, `background-canvas-subtle`, `background-surface`, `background-surface-subtle`, `ui-faint`, `ui-subtle`, `ui-strong`, `ui-extra-strong`, `ui-border-standard`, `ui-state-fill-hovered`, `primary-standard`, `primary-hovered`, `primary-subtle` (fallback `#fdf0f7`), `text-and-icon-{standard,additional,primary-standard,white-standard,link-standard,link-hovered,functional-danger}`, `functional-{success,warning,danger,informational}-{standard,subtle}`, `text-and-icon-on-subtle-{success,warning,danger,informational,violet}`, `additional-violet-subtle`, `functional-focus-standard`.
- Typography: `font-family-sans`, `font-family-mono`, `font-size-{small,caption,body,callout,headline-1,headline-2,headline-3}`, `font-weight-{regular,medium,bold,extra-bold}`, `line-spacing-{tight,moderate,standard}`.
- Spacing: `spacing-composition-space-{02..17}`.
- Shape/elevation: `radius-{small,standard,large,pill}`, `line-weight-{standard,bold,highlight}`, `shadow-app-bar-top-flat`, `shadow-raised-standard`, `shadow-raised-hover`.

## Diagram palette (`mermaid-config.json` + `mermaid-styles.json`)

Mermaid cannot read CSS custom properties, so the diagram files carry the **token values** (hex) — the same materialisation
`mermaid-config.json` has always done for the magenta theme. Nobody writes colours in a `.md`: a fence chooses a preset
(`%% style: …`) and applies named classes; `render_mermaid.py` merges the preset over the base config and appends the
`classDef` lines for the classes used.

Presets (theme variables plus CSS that overrides Mermaid 12's "neo" look, which otherwise paints every node and cluster
border with its own grey gradient; `dt` = base config, byte-identical to 1.2):

| Preset | Node fill / border | Lines | Cluster fill / border | Extras |
|---|---|---|---|---|
| `dt` | `primary-subtle` `#fdf0f7` / `primary-standard` `#e20074` | `#595959` | white / theme default | — |
| `dt-colour` | `background-surface` / `ui-strong` `#747478` | `ui-strong` | `background-canvas-subtle` `#fbfbfb` / `ui-regular` `#929296` | bold cluster labels; edge labels as magenta-bordered pills; icon labels without box |
| `azure` | white / Azure blue `#0078d4` | `#323130` | white / Azure blue `#0078d4` (1.5 px) | bold cluster labels; edge labels as Azure-blue pills; icon labels without box; architecture groups blue |

Named classes (`classDef` values; fill / stroke / text):

| Class | Tokens |
|---|---|
| `dt-group` | `primary-subtle` / `primary-standard` / `text-and-icon-standard` |
| `dt-neutral` | `ui-subtle` / `ui-regular` (dashed) / standard |
| `dt-emphasis` | `primary-standard` / `primary-standard` / `text-and-icon-white-standard` |
| `dt-blue` `dt-teal` `dt-green` `dt-olive` `dt-yellow` `dt-orange` `dt-red` `dt-violet` `dt-cyan` `dt-brown` | `additional-<colour>-subtle` / `additional-<colour>-600` / `additional-<colour>-800` |
| `pass` `partial` `fail` `blocked` | `functional-{success,warning,danger,informational}-subtle` / `-standard` / `text-and-icon-on-subtle-*` — identical to the badge map above |
| `inconclusive` · `ns` · `notrun` | `ui-subtle` / `ui-strong` · `additional-violet-subtle` / `on-subtle-violet` · white / `ui-faint` / `ui-regular` |
| `link-magenta` `link-grey` `link-blue` `link-teal` `link-green` `link-orange` `link-red` `link-violet` (edges) | stroke + label 2 px: `primary-standard`, `ui-strong`, `additional-<colour>-600` |
| `link-pass` `link-partial` `link-fail` `link-blocked` (edges) | stroke `functional-*-standard`, label `text-and-icon-on-subtle-*` — same meaning as the badges |
| `link-bold` | 3 px stroke, colour unchanged |

Visio copies (`mermaid.visio`) reuse the rendered colours and the TeleNeo Office font; the "Open in Visio" link under a
figure is `.mermaid-figure .mermaid-visio` (small, link token, right-aligned, hidden in print).

**Walkthrough player** (`figure.mermaid-figure.walkthrough`, `walkthrough.js`): a two-column figure — diagram left,
`.wt-panel` right (`background-canvas-subtle`, `ui-faint` border, `radius-standard`), stacked under 56 rem. Panel: kicker
in `text-and-icon-primary-standard` uppercase (same as the document kicker), step counter in `additional`, step title bold,
text in `additional`, figure as a pill (`primary-subtle` fill, `text-and-icon-primary-standard`, `radius-pill`). Controls
follow the Scale button look: secondary = `background-surface` with `ui-border-standard`, primary (Next) = `primary-standard`
fill with `text-and-icon-white-standard`, hover `primary-hovered`; progress dots `ui-regular` → done `ui-strong` → active
`primary-standard`. Diagram state: active edge stroke `primary-standard` 3 px, done edges 75 %, other edges 30 %, nodes not
involved 55 %, active node full with a `primary-standard` drop shadow, packet = `primary-standard` circle with a
`background-surface` ring. Transitions use `--telekom-motion-duration-transition` / `easing-enter`;
`prefers-reduced-motion` removes the packet and the fade; print shows every step as a numbered list under the full diagram.

**Vendor exception.** The `azure` preset, the edge classes `link-azure` (`#0078d4`) / `link-azure-security` (`#a4262c`) and the `az-*` classes (`az-cloud` `#f3f9fd`/`#0078d4`, `az-region` dotted,
`az-rg` grey dashed, `az-vnet` `#e5f1fb`/`#0078d4` dashed, `az-subnet` white/`#0078d4`, `az-zone` dotted, `az-onprem`
`#f3f2f1`/`#605e5c` dashed, `az-external`, `az-service`, `az-security`, `az-highlight`) use Microsoft's Azure diagram palette so
that Azure pictures look like the Learn reference architectures. They exist only in `mermaid-styles.json`; nothing else in the
kit may use them. The icons themselves (`diagram-icons/azure.json`, generated from the official SVGs by `tools/build_icon_pack.py`)
are embedded unchanged in every preset — Microsoft's terms forbid recolouring or reshaping them.

## Word (`dt-reference.docx`)

pandoc reference document generated from the Scale tokens by `tools/build_reference_docx.py` (kit repo). Font **TeleNeo Office** (the DT Office font; Word falls back to Arial where it is not installed), A4, 2 cm margins. Mirrors the HTML: header = T logo + app name/subtitle + author/classification over a hairline; footer = dark `ui-extra-strong` band with white T, org · classification · date and `Page n of m`; `Kicker` (magenta caps) above `Title` 26 pt bold; `Subtitle` 13 pt additional-grey; `Doc Meta` chips (`Chip Primary` magenta, `Chip` ui-subtle); headings black bold 20/15/12.5/10.5 pt, `Heading2` with a faint hairline; `Plain Language Title/–/Note` = pink box with magenta border; `Badge Pass|Partial|Fail|Blocked|Inconclusive|Ns|Notrun` = the badge colours below; `Table` = surface-subtle header row, faint row lines; `Source Code`/`Verbatim Char` Consolas on surface-subtle; `Block Text` = informational note; `Hyperlink` link-standard blue. `filters/docx-scale.lua` maps `.badge.*` spans and the `.plain-language` div onto these styles; `docxlib.py` fills the header/footer and builds the kicker + chips. pandoc is run with `--toc --toc-depth=2`; Word shows the TOC after "Update field" (F9) on first open — say so in hand-over notes.

## Logo, favicons, co-brand

- T logo: inline SVG, viewBox `0 0 32 38`, single path, `fill: var(--telekom-color-primary-standard)` (white in the footer). Kept in `kitlib.py` (`T_LOGO`) and in `scale-template.html`; never as a raster. The same path is saved as `brand/t-logo.svg` in the kit repo.
- Favicons: `<assets_dir>/brand/favicon/T_favicon.ico`, `T_favicon_192x192px.png`, `T_favicon_180x180px.png` (apple-touch-icon). Linked by `kitlib.favicon_links()` in every report (`$favicons$` template variable) and in the portal `<head>`.
- Co-brand (optional): `publish.yaml → project.cobrand_logo` (path from repo root, e.g. `reports/assets/brand/dcs/DCS-logo-horizontal-RGB-invert.png`) + `cobrand_alt`. Rendered as `<img class="scl-cobrand">` (1.5rem high) in report and portal footers between the generated line and the "Design:" note. Use the inverted (white) variant on the dark footer.

## Responsive / print

- ≤ 56rem: sidebar becomes a top block, sections lose margins.
- ≤ 40rem: app bar meta hidden, paddings collapse.
- Print: app bar static, colours forced on badges/headers/blockquotes, links inherit colour.
