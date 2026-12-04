# Adopting the golden format

This repository **is** the reference for the DT report look and feel. That covers the Markdown → `.html` + `.docx` triplets,
the "In plain terms" box, the portal, the Telekom Scale tokens, TeleNeoWeb, the magenta Word styles and the diagram rendering
(Mermaid presets `dt` / `dt-colour` / `azure`, named classes, the Azure icon pack, optional Visio copies, optional step-by-step walkthroughs).
A project has the golden format when `dtkit verify` passes and its build prints `build OK`.

To see the target result first, open [examples/](examples/README.md): lorem-ipsum samples of every artefact.

Find your situation and follow its steps in order:

| You have | Follow |
|---|---|
| A new repo, or a repo with no generated docs yet | [A. New repo](#a-new-repo) |
| A repo with Markdown docs in another format (plain `.md`, MkDocs, hand-made HTML, Word files) | [B. Existing docs](#b-existing-repo-with-markdown-docs) |
| A repo that already copied this kit (by hand or with an older version) | [C. Upgrade](#c-existing-repo-with-an-older-or-hand-copied-kit) |
| Several independent doc sets in one repo (e.g. architecture and training) | [D. Several doc sets](#d-several-doc-sets-in-one-repo) |

Each path is shown three ways: **agent prompt** (Copilot / Claude with the skill installed), **PowerShell** and **bash**.

---

## 0. Once per machine

1. Install the skill (see [USAGE.md §2](USAGE.md#2-getting-the-skill-there--pick-one)):
   ```powershell
   git clone https://github.com/DCS-GH/dt-report-kit; .\dt-report-kit\install.ps1 -Target vscode,claude
   ```
   ```bash
   git clone https://github.com/DCS-GH/dt-report-kit && bash dt-report-kit/install.sh vscode claude
   ```
2. Install the build prerequisites: pandoc ≥ 3, Python 3.9+ with `pyyaml`, and mermaid-cli if you use diagrams
   (≥ 11.10 for Azure icons; [USAGE.md §3](USAGE.md#3-prerequisites-for-the-build-per-machine)).
3. Set a variable for the skill path. The commands below use it:
   ```powershell
   $SKILL = "$HOME\.agents\skills\dt-report-kit"; $KIT = "$SKILL\assets\scripts\dtkit.py"
   ```
   ```bash
   SKILL=~/.agents/skills/dt-report-kit; KIT="$SKILL/assets/scripts/dtkit.py"
   ```
   From a kit checkout you can use `adopt.ps1` / `adopt.sh` instead of `python $KIT`. They take the same arguments.

**Docs root.** This is the folder that will contain `scripts/` and `reports/`. It is usually the repo root, but it can be
any sub-folder (for example `docs/architecture`). All paths in `reports/publish.yaml` are relative to it.

---

## A. New repo

> **Agent:** *"Adopt the DT report kit golden format in this repo for project `<name>`, author `<you>` (ADOPTING.md path A)."*

| # | Step | PowerShell | bash |
|---|---|---|---|
| 1 | Scaffold kit files, configs, stamp and `.gitignore` | `python $KIT init . --name "<Project>" --subtitle "<Line>" --author "<You>" --org "<Org>" --classification "Internal"` | `python3 "$KIT" init . --name "<Project>" --subtitle "<Line>" --author "<You>" --org "<Org>" --classification "Internal"` |
| 2 | Vendor Scale CSS and TeleNeoWeb fonts (internet once; build-time only) | `python scripts\fetch_scale.py` | `python3 scripts/fetch_scale.py` |
| 3 | Edit `reports/publish.yaml`: subtitle, classification, report `globs`, `documents`, `kickers`, optional `cobrand_logo`; under `mermaid:` pick the default diagram preset (`style: dt`, or `azure` for an Azure project) and `visio: true` if Visio copies are wanted | | |
| 4 | Edit `reports/portal.yaml`: hero, CSV sources, sections (delete the examples you don't need) | | |
| 5 | Edit `reports/plain-language.yaml`: intro, plus one `what / found / why` entry per report | | |
| 6 | Write the first report: `reports/<name>.md` with front matter ([writing-conventions](skills/dt-report-kit/references/writing-conventions.md)); diagrams as ```` ```mermaid ```` fences — `%% style: azure` + `azure:<icon>` nodes for Azure pictures, `dt-colour` + `dt-*` classes for zones/tiers, nothing for plain flows ([cheat sheet](examples/reports/diagram-styles.md)) | | |
| 7 | Build | `.\scripts\build-docs.ps1` | `bash scripts/build-docs.sh` |
| 8 | Prove the golden format | `python $KIT verify .` | `python3 "$KIT" verify .` |
| 9 | Paste [agents-snippet.md](skills/dt-report-kit/references/agents-snippet.md) into `AGENTS.md` / `.github/copilot-instructions.md` | | |
| 10 | Optional: add the CI gate ([§E](#e-ci-gate-optional-recommended)) | | |
| 11 | Commit `scripts/`, `reports/` (`.md`, `.html`, `.docx`, YAML, `assets/` minus the ignored `scale/`), CSV files, `.dt-report-kit.json` and `.gitignore` | | |

You're done when step 7 prints `build OK`, step 8 prints `golden format (...): OK` and `reports/index.html` opens offline.

---

## B. Existing repo with Markdown docs

The existing `.md` files stay where they are. You point the kit at them; there's no need to move content into `reports/`.

> **Agent:** *"Adopt the DT report kit golden format for the docs in `<folder>` (ADOPTING.md path B). Keep the Markdown where it is."*

1. **Choose the docs root.** Use the folder that already holds the docs, or its parent. Example: the docs live in
   `docs/architecture/*.md`, so the root is `docs/architecture`.
2. **Commit or stash your current work.** That way the adoption shows up as one clean diff.
3. **Scaffold:** `python $KIT init docs/architecture --name "<Project>" --author "<You>"`.
   The kit files go into `docs/architecture/scripts/` and `docs/architecture/reports/assets/`, and the configs into `reports/`.
   Existing `.md` / `.csv` files are never touched, and existing `reports/*.yaml` files are kept.
4. **Point the build at your files** in `reports/publish.yaml`:
   - `reports.globs`: Markdown that has (or will get) front matter, e.g. `["*.md", "views/*.md"]`. Exclude `README.md` etc.
   - `documents`: Markdown **without** front matter. Title and subtitle come from here, so the files need no edits.
   - `kickers`: the small label above each title (`{match: "views/*", kicker: "Architecture view"}`).
   - `plain_language.exempt`: indexes and generated pages that need no "In plain terms" box.
5. **Add front matter** to each report (`title`, `subtitle`, `date`, `author`, `classification`), or list the file under `documents`.
6. **Convert embedded diagrams** to ```` ```mermaid ```` fences. Architecture pictures drawn in Visio/draw.io with Azure icons
   become `%% style: azure` flowcharts with `azure:<icon>` nodes and `az-vnet` / `az-subnet` groups; zone or tier pictures become
   `%% style: dt-colour` with `dt-*` classes; process flows stay plain ([cheat sheet](examples/reports/diagram-styles.md),
   [icon catalogue](skills/dt-report-kit/references/azure-icons.md)). Keep photos and screenshots as normal Markdown images,
   with paths relative to the `.md`. If people still need to retouch a diagram by hand, set `mermaid: { visio: true }` and hand
   them the generated `.vsdx` instead of keeping a parallel Visio source.
   Remove raw HTML and inline styles. The template supplies the look.
7. **Write the plain-language entries** in `reports/plain-language.yaml`, one per report, keyed by file name without `.md`.
8. **Build:** `.\scripts\build-docs.ps1` / `bash scripts/build-docs.sh`. The checks list exactly what's missing: plain-language
   entries, portal links, stale triplets and secrets. Fix the problems and rebuild until you get `build OK`.
9. **Wire the portal** (`reports/portal.yaml`). Every built report needs a `cards` item (`report: <name>`) or a `links` item.
   The build fails on unlinked reports.
10. **Retire the old pipeline.** Delete the old HTML/Word generators, CSS and hand-made `.html`/`.docx` copies, along with their CI jobs.
    Don't keep two looks side by side.
11. **Verify, wire up the agent and commit:** `python $KIT verify docs/architecture`, then paste the agents snippet and commit (see A.9–A.11).

---

## C. Existing repo with an older or hand-copied kit

> **Agent:** *"Upgrade the DT report kit in `<docs root>` to the golden format (ADOPTING.md path C)."*

1. **See what's outdated:** `python $KIT verify <root>`. It lists `missing` and `differs` files and checks the version stamp.
2. **Preview:** `python $KIT upgrade <root> --dry-run`.
3. **Upgrade:** `python $KIT upgrade <root>`. This refreshes only kit-owned files: `scripts/` (kit scripts only, so your own
   scripts are left alone) and `<assets_dir>/` CSS, template, Word reference, brand, `mermaid-config.json`, `mermaid-styles.json`
   `diagram-icons/azure.json` and `walkthrough.js`. YAML, CSV and Markdown are never changed. It also writes the `.dt-report-kit.json` stamp.
   New optional keys appear only in the kit's config template — add what you want to your `publish.yaml` by hand
   (`mermaid.style`, `mermaid.curve`, `mermaid.visio`, `mermaid.walkthrough`, `mermaid.icon_packs`; see [configuration.md](skills/dt-report-kit/references/configuration.md)).
4. **Local edits to kit files are overwritten.** If `verify` showed a kit file as `differs` because you customised it, move
   that customisation to where it belongs:
   - names, logos and footers go in `publish.yaml → project`;
   - status labels go in `portal.yaml → status`;
   - a genuine design change goes upstream, as a PR to this repo (see [§F](#f-changing-the-golden-format)).
5. **Refresh the vendored assets and rebuild:** `python scripts/fetch_scale.py`, then build-docs. Every triplet is regenerated
   in the current look; every diagram is re-rendered once (the theme stamp changed) and looks the same as before — the new
   presets, classes, icons and curves are opt-in per fence. If a diagram uses `azure:` icons the build needs mermaid-cli ≥ 11.10.
6. **Check** that `python $KIT verify <root>` prints OK, then commit the kit files (including `reports/assets/diagram-icons/` and
   `mermaid-styles.json`), the regenerated `.html`/`.docx` files, `reports/assets/mermaid-out/` and the stamp together.

**Coming from 1.2 to 1.3:** nothing to migrate. Existing fences render byte-identically. To start using the new look, add
`%% style: azure` (or `dt-colour`) as the first line of a fence, swap boxes for `name@{ icon: "azure:<icon>", label: "…", pos: "b", h: 56 }`,
and colour groups with `class vnet az-vnet`. The agents snippet in your `AGENTS.md` should be refreshed from
[agents-snippet.md](skills/dt-report-kit/references/agents-snippet.md) so the agent knows the vocabulary.

---

## D. Several doc sets in one repo

Each doc set gets its own docs root, for example `docs/architecture` and `docs/training/observability`. Run path A or B once per
root. Each root builds on its own with its own portal, and all of them share the same golden look. Upgrade and verify each root:

```powershell
foreach ($r in 'docs/architecture', 'docs/training/observability') { python $KIT upgrade $r; python $KIT verify $r }
```

---

## E. CI gate (optional, recommended)

Inside a project, `scripts/dtkit.py verify` checks the kit files against the committed stamp. Combine it with the
build's own checks:

```yaml
# .github/workflows/docs.yml
on: [pull_request]
jobs:
  docs:
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: . } }        # set to your docs root
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install pyyaml
      - run: python scripts/dtkit.py verify .          # golden format intact
      - run: python scripts/publish.py --check         # triplets fresh, plain-language complete, portal links resolve
```

`publish.py --check` needs neither pandoc nor mermaid-cli. It only compares what's committed.

---

## F. Changing the golden format

The look changes here, in this repo, and nowhere else:

1. Edit tokens in `scale-report.css` / `portal.css`, the template, `mermaid-config.json`, the diagram presets and named
   classes in `mermaid-styles.json`, or a script under `skills/dt-report-kit/assets/`.
   Word look: edit `tools/build_reference_docx.py` and run `python tools/build_reference_docx.py --scale <vendored scale dir>`
   (never edit `dt-reference.docx` by hand).
   Azure icons: replace `tools/icon-src/azure/` with the newer Learn download and run `python tools/build_icon_pack.py`
   (regenerates `diagram-icons/azure.json` and `references/azure-icons.md`; never edit either by hand).
2. `python skills/dt-report-kit/assets/scripts/dtkit.py manifest` refreshes `assets/kit-manifest.json`.
3. Build the fixture and record the new look:
   `pwsh tests/smoke-test.ps1 -Keep; cd tests/.out/pwsh; python ../../golden.py --update`.
4. Bump `version` in `plugin.json` — **every** change to a kit-owned file, even a one-line script fix, gets a new version
   (patch level is fine). Projects pin the kit by version *and* file hashes, so two different builds under the same number
   leave `verify` reporting "stamped 1.3.0 like the kit, yet N files differ". CI refuses a kit-owned change without a bump.
   Also update the pinned version in `references/chat-sandbox.md` (download snippet and project instructions); after the
   merge CI tags `v<version>`, which is what chat projects download. Regenerate the manifest. Then rebuild the sample gallery: `dtkit.py upgrade examples`,
   build, and run `python examples/make-screenshots.py` ([examples/README.md](examples/README.md)). Open a PR. CI fails if
   the manifest, `tests/golden/` or `examples/` is stale.
5. Do not re-run `install.ps1` / `install.sh` into your agent folders while a version is in progress — or expect projects
   that upgrade in the meantime to pick up a pre-release copy (they will show `differs` until upgraded again).
6. After the merge, projects pick up the change with path C.

---

## Checklist

- [ ] `python $KIT verify <root>` prints `golden format (...): OK`
- [ ] The build prints `build OK`
- [ ] Every `.md` has an `.html` and a `.docx` next to it; the portal opens offline with the TeleNeoWeb font, magenta T and favicon
- [ ] Each report shows the app bar, kicker/title/chips, the "In plain terms" box, the body and the dark footer
- [ ] Each `.docx` has the T-logo header, magenta kicker, chips, "In plain terms" box, badge colours and the dark footer
- [ ] Any single `.html`/`.docx` copied to another folder looks identical (standalone)
- [ ] Diagrams are Mermaid fences only; Azure pictures use `%% style: azure` with `azure:<icon>` nodes; no `style`/`classDef`/raw colours in the `.md`
- [ ] `.dt-report-kit.json`, `.gitignore` entries and the agents snippet are committed
- [ ] No old generator, CSS or hand-made HTML/Word copies are left
