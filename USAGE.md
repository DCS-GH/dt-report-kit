# Using the dt-report-kit skill

A **skill** is a folder with a `SKILL.md` that an AI coding agent reads when your request matches its description. This repo
ships one skill, `skills/dt-report-kit/`, plus the files it needs. You install it once per machine (or per repo), then ask your
agent in plain words — it follows the skill.

## 1. Where the skill has to live

| Tool | Folder (user scope — works in every project) | Folder (repo scope — committed with one project) |
|---|---|---|
| VS Code + GitHub Copilot (Chat / agent mode) | `~/.agents/skills/dt-report-kit/` | `<repo>/.github/skills/dt-report-kit/` |
| GitHub Copilot CLI | `~/.agents/skills/dt-report-kit/` or `copilot plugin install` (see below) | `<repo>/.github/skills/dt-report-kit/` |
| Claude Code | `~/.claude/skills/dt-report-kit/` | `<repo>/.claude/skills/dt-report-kit/` |
| OpenAI Codex CLI | `~/.codex/skills/dt-report-kit/` | — |
| Cursor, Windsurf, Cline, other | Any folder — then point the agent at `SKILL.md` ("follow the skill in `<path>/SKILL.md`") or add the path to the tool's rules/skills setting. | same |

`~` = your home folder (`C:\Users\<you>` on Windows, `/home/<you>` on Linux, `/Users/<you>` on macOS).
The folder name **must** be `dt-report-kit` and `SKILL.md` must sit directly inside it.

## 2. Getting the skill there — pick one

**A. Install script (recommended)**

```powershell
# Windows PowerShell
git clone https://github.com/DCS-GH/dt-report-kit.git
cd dt-report-kit
.\install.ps1                  # VS Code / Copilot  (~/.agents/skills)
.\install.ps1 -Target all      # + Claude Code + Codex
.\install.ps1 -Target repo -Path C:\src\my-project     # repo-scoped into my-project/.github/skills
```
```bash
# bash / WSL / macOS / Linux
git clone https://github.com/DCS-GH/dt-report-kit.git && cd dt-report-kit
bash install.sh                # VS Code / Copilot
bash install.sh all            # + Claude Code + Codex
bash install.sh repo --path ~/src/my-project
```
Add `-Link` / `--link` to junction/symlink instead of copying when you are developing the kit itself.
Add `-Uninstall` / `--uninstall` to remove.

**B. Copilot CLI plugin**

`plugin.json` is included for plugin packaging. Plugin installation requires the repo to be registered in a Copilot CLI
marketplace; that registration is separate from installing the skill folders described above. Until the DCS-GH marketplace
is configured, use `install.ps1` / `install.sh` or copy the skill folder directly.

**C. Copy by hand / ZIP**

GitHub → *Code* → *Download ZIP* → extract → copy the folder `skills/dt-report-kit` to one of the locations in section 1.
No install step: the skill folder holds every script, template, logo and icon. The build still needs the tools in
section 3, including internet once for the Telekom Scale CSS and fonts. A chat project without repo access: see E.

**D. Git submodule (repo scope, stays updatable)**

```bash
git submodule add https://github.com/DCS-GH/dt-report-kit.git .github/skills/_dt-report-kit-src
ln -s _dt-report-kit-src/skills/dt-report-kit .github/skills/dt-report-kit     # or copy on Windows
```

**E. Chat assistants without repo access (ChatGPT / Claude projects with internet)**

The repo is public, so nothing has to be uploaded.

1. In the chat tool, create a project (**ChatGPT → Projects → New project**).
2. Paste the instructions block from the end of
   [chat-sandbox.md](skills/dt-report-kit/references/chat-sandbox.md) into the project's **Instructions**.
   It pins a kit version (`v<version>` tag); change the tag there to move the project to a newer kit.

The assistant downloads the skill from `https://github.com/DCS-GH/dt-report-kit/archive/refs/tags/v<version>.zip`, then
installs the Telekom Scale files, pandoc and the diagram renderer (mermaid-cli) in its sandbox, as that file describes.

Fallback when the sandbox cannot reach GitHub: `python tools/build_bundle.py` → `dist/dt-report-kit-<ver>.zip` (≈ 1 MB);
upload it as a **project file** (don't unpack it) and re-upload after each kit release. `dist/` is git-ignored.

Check it is picked up: in VS Code Copilot Chat type `/` or ask "which skills do you have?" — `dt-report-kit` should be listed.
Restart the IDE after installing if it is not.

## 3. Prerequisites for the build (per machine)

| Need | Windows | Linux / WSL / macOS |
|---|---|---|
| pandoc ≥ 3 | `winget install JohnMacFarlane.Pandoc` | `apt install pandoc` / `brew install pandoc` (or a release binary in `~/bin`) |
| Python 3.9+ with PyYAML | `winget install Python.Python.3.12` then `pip install pyyaml` | `pip3 install pyyaml` |
| Internet once | `fetch_scale.py` downloads the Telekom Scale CSS + TeleNeoWeb fonts (~2 MB) into the project (build-time only; outputs embed what they need) | same |
| mermaid-cli (only if reports contain ```` ```mermaid ```` fences; ≥ 11.10 for `azure:` icons) | `npm i -g @mermaid-js/mermaid-cli` (Node 20+; `build-docs.ps1` falls back to `npx` automatically) | same, plus headless-Chromium libs: `apt install libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libasound2` |

## 4. Set up a project

**Full step-by-step for every case (new repo, existing Markdown docs, older kit copy, several doc sets, CI gate):
[ADOPTING.md](ADOPTING.md).** The short version for a new repo:

Either **ask the agent**: *"Adopt the DT report kit golden format in this repo for project `<name>`, author `<you>`"*, or:

```powershell
# PowerShell, inside your project repo
$KIT = "$HOME\.agents\skills\dt-report-kit\assets\scripts\dtkit.py"
python $KIT init . --name "<Project>" --author "<You>" --org "<Org>"
python scripts\fetch_scale.py
.\scripts\build-docs.ps1
python $KIT verify .
```
```bash
# bash / WSL
KIT=~/.agents/skills/dt-report-kit/assets/scripts/dtkit.py
python3 "$KIT" init . --name "<Project>" --author "<You>" --org "<Org>"
python3 scripts/fetch_scale.py && bash scripts/build-docs.sh && python3 "$KIT" verify .
```

`init` copies the kit files, creates the three YAML configs (only if missing), writes the `.dt-report-kit.json` stamp and
the `.gitignore` entries. Then:
1. Edit `reports/publish.yaml`: subtitle, classification, the report globs, project documents, optional `cobrand_logo`.
2. Edit `reports/portal.yaml`: hero text, CSV sources, sections (delete the ones you don't need).
3. Edit `reports/plain-language.yaml`: intro, result meanings, and one `entries:` block per report.
4. Paste the block from `skills/dt-report-kit/references/agents-snippet.md` into your `AGENTS.md` / `copilot-instructions.md` so the agent follows the close-out chain.

Open `reports/index.html` — that is the portal. Every `.md` now has an `.html` and `.docx` next to it.

## 5. Daily use

Ask the agent, for example:

- *"Add a phase report for SITE-A discovery with a plain-language entry and a portal card."*
- *"Create defect record EX-003: blocked traffic still passes."*
- *"Rebuild the docs."* / *"Why does the build fail?"*
- *"Add a timeline section to the portal."*
- *"Add a sequence diagram of the login flow to the architecture report."* — the agent writes a ```` ```mermaid ```` fence; the build
  renders it as inline SVG in the HTML and as a PNG in Word.
- *"Draw the Azure target architecture with the official icons."* — the agent starts the fence with `%% style: azure`, uses
  `name@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }` nodes and `class vnet az-vnet` groups.
  *"Colour the zones"* on a non-Azure picture → `%% style: dt-colour` with `dt-blue`, `dt-teal`, … and `pass`/`fail` classes.
  No style line = the magenta default. The cheat sheet is [examples/reports/diagram-styles.md](examples/reports/diagram-styles.md).
- *"Make the request path blue and the audit arrow red, with smooth lines."* — edges get an id and a kit class
  (`web e1@-- "1" --> api`, `class e1 link-azure`, `class e4 link-fail`), `%% curve: basis` as the second fence line.
- *"I need to tweak this diagram by hand for a slide."* — set `mermaid: { visio: true }` in `reports/publish.yaml` once; every
  diagram then has an editable `.vsdx` in `reports/assets/mermaid-out/` and an "Open in Visio" link under the figure in the
  HTML. Edit a copy — the file is regenerated whenever the fence changes.
- *"Walk the reader through the request path step by step."* — the agent gives the arrows ids (`user e1@-- "1" --> fd`) and
  adds a ```` ```walkthrough ```` fence right after the diagram: one YAML item per hop (`edge: e1`, `title`, `text`,
  `figure: "~20 ms"`). The HTML figure becomes a player (Next / Replay / Play all, the active hop in magenta with a moving
  packet); Word shows the diagram and the numbered steps. Sample: [examples/reports/request-walkthrough.md](examples/reports/request-walkthrough.md).

Diagram vocabulary in one line: **preset** (`%% style: dt | dt-colour | azure`) · **classes** (`dt-*`, `pass/fail/…`, `az-*`,
`link-*`) · **icons** (`azure:<name>`, [catalogue](skills/dt-report-kit/references/azure-icons.md)) · **curve** (`%% curve: …`) ·
**Visio** (`mermaid.visio`) · **walkthrough** (```` ```walkthrough ```` fence). Nothing written = today's magenta diagram.

Or build directly:

| Action | PowerShell | bash |
|---|---|---|
| Full build + checks | `.\scripts\build-docs.ps1` | `bash scripts/build-docs.sh` |
| One file only | `.\scripts\build-docs.ps1 reports\x.md` | `bash scripts/build-docs.sh reports/x.md` |
| Checks only | `.\scripts\build-docs.ps1 -Check` | `bash scripts/build-docs.sh --check` |
| Refresh design system | `python scripts\fetch_scale.py` | `python3 scripts/fetch_scale.py` |
| Re-render diagrams only | `python scripts\render_mermaid.py` | `python3 scripts/render_mermaid.py` |

The work is done when the build prints **`build OK`**. Commit `.md`, `.html`, `.docx`, YAML and CSV together.

## 6. Update / uninstall

- Update: `git pull` in the kit checkout, then re-run `install.ps1` / `install.sh`. Projects keep their own copy of the scripts
  (by design). Bring a project to the new version with `python <skill>/assets/scripts/dtkit.py upgrade <root>` and rebuild
  ([ADOPTING.md path C](ADOPTING.md#c-existing-repo-with-an-older-or-hand-copied-kit)). `verify` tells a project it is behind
  (`project stamped 1.2.0, kit is 1.3.0 — run upgrade`). Version history: [README §Changelog](README.md#changelog).
- Uninstall: `.\install.ps1 -Uninstall -Target all` or `bash install.sh --uninstall all`, or delete the folder.

## 7. Troubleshooting

| Message | Cause → fix |
|---|---|
| `pandoc not on PATH` | Install pandoc (see §3) or set `PANDOC_DIR` to its folder. |
| `Scale assets missing — run fetch_scale.py` | Run `python scripts/fetch_scale.py` (needs internet once). |
| `… is not standalone (external assets: …)` | An `.html` still points to a file next to it; rebuild (`build-docs`) so the build inlines it. |
| `mmdc not found` / `mermaid diagram not rendered` | Install mermaid-cli (§3) or set `MMDC="npx -y @mermaid-js/mermaid-cli"`; then run the full build. |
| `mmdc failed … No usable sandbox` (Linux CI / containers) | Set `MMDC_NO_SANDBOX=1` for the build. |
| `golden format (...): N problem(s)` | A kit file was edited or is outdated. Run `dtkit.py upgrade <root>` from the skill and rebuild; move any customisation to the YAML (ADOPTING.md §C). |
| `Could not find chrome-headless-shell` / `libnspr4.so: cannot open` | Puppeteer's browser is missing or Linux libs are absent: `npx @puppeteer/browsers install chrome-headless-shell@stable` (run from a temp dir; move the result to `~/.cache/puppeteer` or set `PUPPETEER_CACHE_DIR`) and install the libs listed in §3. |
| `mmdc failed for diagram <hash>` | Mermaid syntax error — the message prints the source; fix the fence (test in VS Code Markdown preview). |
| `unknown diagram style 'x'` | The `%% style:` line names something other than `dt`, `dt-colour`, `azure`. |
| `unknown curve 'x'` | The `%% curve:` line must name a Mermaid curve: `basis`, `monotoneX`, `natural`, `step`, `linear`, … |
| `unknown icon 'azure:x'` | Not in the icon catalogue — pick a name or alias from the skill's `references/azure-icons.md`. |
| `mmdc failed … unknown option '--iconPacksNamesAndUrls'` | Azure icons need mermaid-cli ≥ 11.10: `npm i -g @mermaid-js/mermaid-cli@latest`. |
| `Visio drawing missing` / `Visio converter changed` | `mermaid.visio` is on and a `.vsdx` is absent or outdated — run the full build (no Visio needed, the SVG is converted by `scripts/svg2vsdx.py`). |
| `walkthrough step N — edge 'e9' is not declared` / `node 'x' is not in the diagram` / `must directly follow a ```mermaid fence` | The ```` ```walkthrough ```` steps name an id the flowchart does not have (edges need `A e1@--> B`), or the fence is not right after its diagram. |
| `… .html older than … .md` / `missing` | Stale triplet — run the full build; never hand-edit `.html`/`.docx`. |
| `no plain-language entry for <report>` | Add `entries.<key>` with `what/found/why` in `plain-language.yaml` (key shown in the message). |
| `report not linked from portal` | Add a `cards` item with `report:` or a `links` item in `portal.yaml`. |
| `portal link target missing` | A `report:`/href in `portal.yaml` points to a file that does not exist. |
| `possible secret in <file>` | Remove the PSK/password/key/bearer token from the report or evidence. |
| `ModuleNotFoundError: yaml` | `pip install pyyaml` for the interpreter the build uses (`PYTHON` env var selects it). |
| Fonts look like Arial in the browser | The HTML was built without `reports/assets/scale/` — run `fetch_scale.py`, then rebuild. |
| Word shows Arial instead of TeleNeo | The PC has no **TeleNeo Office** font installed (standard on DT/DCS PCs); layout and colours are unchanged. |
| `syntax error` from bash on Windows checkouts | CRLF line endings — `build-docs.sh` fixes `scripts/*` itself; for other files run `sed -i 's/\r$//' <file>`. |
| Word TOC is empty | Word needs *Update field* (F9) on first open — expected. |
| Skill not listed in the agent | Folder name must be `dt-report-kit` with `SKILL.md` inside; restart the IDE; for VS Code check `chat.useAgentSkills` / skills locations setting. |
