# dt-report-kit {{KIT_VERSION}} — offline bundle

For chat assistants that cannot reach GitHub or the internet (ChatGPT project, Claude project, air-gapped machine).
Everything the build needs ships in this ZIP, except Python and, if not bundled, pandoc.

| Included | Where |
|---|---|
| The skill (rules, references, scripts, CSS, HTML template, Word reference, logos, favicons, Azure icons) | `dt-report-kit/` |
| Telekom Scale CSS + TeleNeoWeb fonts {{SCALE_VERSION}} | `dt-report-kit/offline/scale/` |
| pandoc for Linux x86-64 | {{PANDOC}} |
| Setup helper (replaces `fetch_scale.py`) | `dt-report-kit/offline/setup_offline.py` |

Built {{BUILT}} from DCS-GH/dt-report-kit.

## 1. Set up the chat project (once)

**Who:** you, in the chat tool.

1. Create a project, e.g. **ChatGPT → Projects → New project**.
2. Upload this ZIP as a **project file**. Do not unpack it: one ZIP keeps every image and font.
3. Paste the block below into the project's **Instructions**.

```text
You publish documents with the dt-report-kit skill, offline.
1. At the start of a task, unzip the uploaded dt-report-kit-*-offline.zip into your working folder
   (if not already unzipped) and read dt-report-kit/SKILL.md and dt-report-kit/START-HERE.md. Follow them.
2. Never use the internet: never run fetch_scale.py, pip, npm or curl. Use
   python dt-report-kit/offline/setup_offline.py <project> after dtkit.py init.
3. Put the bundled pandoc on PATH as setup_offline.py prints. If pandoc cannot run, say so and stop.
4. New or changed ```mermaid diagrams cannot be rendered offline (no mermaid-cli). Ask before adding one.
5. Finish only when the build prints "build OK". Return the project folder as a ZIP for download,
   and list the .md, .html and .docx files that changed.
```

## 2. Build a project (the assistant does this)

**Who:** the assistant, in its sandbox (Linux, Python 3 with PyYAML).

1. Unzip: `python3 -m zipfile -e dt-report-kit-*-offline.zip kit/` (skill now in `kit/dt-report-kit/`).
2. Create the project, or unzip the one the user uploaded:

```bash
python3 kit/dt-report-kit/assets/scripts/dtkit.py init work --name "<Project>" --author "<Author>"
python3 kit/dt-report-kit/offline/setup_offline.py work
export PATH="$PWD/kit/dt-report-kit/offline/bin:$PATH"
```

3. Write the Markdown and the YAML as described in `SKILL.md` (section B) and `references/writing-conventions.md`.
4. Build: `cd work && bash scripts/build-docs.sh`. Done when it prints **build OK**.
5. Zip the project and offer it for download: `cd .. && python3 -m zipfile -c work.zip work/`.

> If `python3 -c "import yaml"` fails, PyYAML is missing and cannot be installed offline. Use the online bundle or
> another sandbox.

## 3. Limits of offline mode

- **Diagrams:** rendering ```` ```mermaid ```` fences needs mermaid-cli and headless Chromium, too large to bundle.
  Fences that were already rendered (their SVG/PNG are in `reports/assets/mermaid-out/`) still build. A new or changed fence
  stops the build with `mmdc not found`. Render it on a machine with mermaid-cli (or use the online bundle), then upload
  the project again.
- **pandoc:** the bundled binary runs on Linux x86-64 only. Elsewhere, install pandoc 3 locally.
- **Updates:** the bundle is a snapshot of kit {{KIT_VERSION}}. Get a newer ZIP from the kit maintainer.
  `dtkit.py upgrade` from a newer bundle refreshes an existing project.
