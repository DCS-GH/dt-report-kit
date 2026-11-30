# dt-report-kit {{KIT_VERSION}} — online bundle

For chat assistants that have no access to the GitHub repo but whose sandbox **can reach the internet** (ChatGPT project
with code execution, Claude project, a VM). The skill is in this ZIP; the build tools come from public sources at build
time. Offline-only sandbox? Use the offline bundle instead.

| Included in the ZIP | Downloaded by the assistant when missing |
|---|---|
| The skill (rules, references, scripts, CSS, HTML template, Word reference, logos, favicons, Azure icons) in `dt-report-kit/` | Telekom Scale CSS + TeleNeoWeb fonts from `registry.npmjs.org` (`fetch_scale.py`) |
| | pandoc 3 from `github.com/jgm/pandoc/releases` (public) |
| | mermaid-cli from npm, only for reports with ```` ```mermaid ```` diagrams |

Built {{BUILT}} from DCS-GH/dt-report-kit.

## 1. Set up the chat project (once)

**Who:** you, in the chat tool.

1. Create a project, e.g. **ChatGPT → Projects → New project**.
2. Upload this ZIP as a **project file**. Do not unpack it: one ZIP keeps every image and font.
3. Paste the block below into the project's **Instructions**.

```text
You publish documents with the dt-report-kit skill.
1. At the start of a task, unzip the uploaded dt-report-kit-*-online.zip into your working folder
   (if not already unzipped) and read dt-report-kit/SKILL.md and dt-report-kit/START-HERE.md. Follow them.
2. Run the internet check in START-HERE.md section 2 first. If it fails, say so: this project then needs
   the offline bundle.
3. Download only from registry.npmjs.org, github.com/jgm/pandoc and the npm package
   @mermaid-js/mermaid-cli. Never upload project content anywhere.
4. Finish only when the build prints "build OK". Return the project folder as a ZIP for download,
   and list the .md, .html and .docx files that changed.
```

## 2. Build a project (the assistant does this)

**Who:** the assistant, in its sandbox (Linux, Python 3 with PyYAML).

1. Unzip: `python3 -m zipfile -e dt-report-kit-*-online.zip kit/` (skill now in `kit/dt-report-kit/`).
2. Check the internet. Both must print `200`:

```bash
python3 -c "import urllib.request as u; print(u.urlopen('https://registry.npmjs.org/@telekom%2fscale-components', timeout=20).status)"
python3 -c "import urllib.request as u; print(u.urlopen('https://github.com/jgm/pandoc/releases', timeout=20).status)"
```

3. Create the project, or unzip the one the user uploaded, then fetch the design system:

```bash
python3 kit/dt-report-kit/assets/scripts/dtkit.py init work --name "<Project>" --author "<Author>"
cd work && python3 scripts/fetch_scale.py && cd ..
```

4. Install pandoc if `pandoc --version` fails or is below 3:

```bash
python3 - <<'EOF'
import io, tarfile, urllib.request
url = "https://github.com/jgm/pandoc/releases/download/{{PANDOC_VERSION}}/pandoc-{{PANDOC_VERSION}}-linux-amd64.tar.gz"
tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url, timeout=120).read())).extractall("tools")
EOF
export PATH="$PWD/tools/pandoc-{{PANDOC_VERSION}}/bin:$PATH"
```

5. Only if a report has a ```` ```mermaid ```` fence that is not rendered yet: `npm i -g @mermaid-js/mermaid-cli`
   (Node 20+), and `export MMDC_NO_SANDBOX=1` when Chromium refuses to start as root.
6. Write the Markdown and the YAML as described in `SKILL.md` (section B) and `references/writing-conventions.md`.
7. Build: `cd work && bash scripts/build-docs.sh`. Done when it prints **build OK**.
8. Zip the project and offer it for download: `cd .. && python3 -m zipfile -c work.zip work/`.

> If `npm` or Chromium is not available, diagrams cannot be rendered in this sandbox. Everything else still builds.
> Say which fences are affected.

## 3. Limits

- **Kit updates:** the repo is private, so the assistant cannot check for a newer kit. The bundle is a snapshot of kit
  {{KIT_VERSION}}. Get a newer ZIP from the kit maintainer; `dtkit.py upgrade` from it refreshes an existing project.
- **Sandbox resets:** chat sandboxes are wiped between sessions. Steps 1–5 run again each session; the project survives
  only as the ZIP you download and upload again.
