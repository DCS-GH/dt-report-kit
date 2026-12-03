# Running the kit in a chat sandbox (ChatGPT / Claude projects)

Use this when the assistant runs code in a Linux sandbox with internet, in a chat project (no local install). The skill
comes from the public GitHub repo at a version tag, or from an uploaded ZIP as fallback; everything else is installed
from public sources:

| Tool | Needed for | Source |
|---|---|---|
| The skill itself | everything | `github.com/DCS-GH/dt-report-kit` tag `v<version>` (fallback: uploaded `dt-report-kit-*.zip`) |
| Python 3 + PyYAML | every build | usually preinstalled; else `pip install pyyaml` |
| Telekom Scale CSS + TeleNeoWeb fonts | the look of HTML and Word | `registry.npmjs.org`, via `scripts/fetch_scale.py` |
| pandoc ≥ 3 | `.html` and `.docx` | `github.com/jgm/pandoc/releases` |
| mermaid-cli + headless Chromium | drawing ```` ```mermaid ```` diagrams to SVG/PNG | npm `@mermaid-js/mermaid-cli` (Node from `nodejs.org` if missing) |

Chat sandboxes are wiped between sessions: repeat steps 1–5 each session. The project survives only as the ZIP the user
downloads and uploads again.

## 1. Get the skill and check the internet

**Who:** the assistant.

1. Download the skill at the version named in the project instructions (here `1.3.2`) into `kit/dt-report-kit/`:

```bash
python3 - <<'EOF'
import io, shutil, urllib.request, zipfile
v = "1.3.2"
url = f"https://github.com/DCS-GH/dt-report-kit/archive/refs/tags/v{v}.zip"
zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url, timeout=120).read())).extractall("kit-src")
shutil.rmtree("kit", ignore_errors=True)
shutil.copytree(f"kit-src/dt-report-kit-{v}/skills/dt-report-kit", "kit/dt-report-kit")
EOF
```

   If GitHub is blocked but the user uploaded `dt-report-kit-*.zip`, unzip that instead:
   `python3 -m zipfile -e dt-report-kit-*.zip kit/`.
2. Check the internet. Both must print `200`:

```bash
python3 -c "import urllib.request as u; print(u.urlopen('https://registry.npmjs.org/@telekom%2fscale-components', timeout=20).status)"
python3 -c "import urllib.request as u; print(u.urlopen('https://github.com/jgm/pandoc/releases', timeout=20).status)"
```

> If either fails, tell the user: the build cannot get its design files or pandoc in this sandbox. Stop.

## 2. Create or load the project

1. New project:

```bash
python3 kit/dt-report-kit/assets/scripts/dtkit.py init work --name "<Project>" --author "<Author>"
```

2. Existing project: unzip the user's upload into `work/`, then `python3 kit/dt-report-kit/assets/scripts/dtkit.py verify work`.
   If verify reports drift, run `upgrade` instead of editing kit files.

## 3. Fetch the design system

```bash
cd work && python3 scripts/fetch_scale.py && cd ..
```

## 4. Install pandoc (only if `pandoc --version` fails or is below 3)

```bash
python3 - <<'EOF'
import io, tarfile, urllib.request
v = "3.6.4"
url = f"https://github.com/jgm/pandoc/releases/download/{v}/pandoc-{v}-linux-amd64.tar.gz"
tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url, timeout=120).read())).extractall("tools")
EOF
export PATH="$PWD/tools/pandoc-3.6.4/bin:$PATH"
```

## 5. Install the diagram renderer (only if a fence is new or changed)

Diagrams already rendered under `reports/assets/mermaid-out/` need nothing. For new or changed fences:

1. Check Node: `node --version` must be 20 or newer. If it is missing or older, install it from nodejs.org:

```bash
python3 - <<'EOF'
import io, tarfile, urllib.request
url = "https://nodejs.org/dist/v22.11.0/node-v22.11.0-linux-x64.tar.xz"
tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url, timeout=300).read())).extractall("tools")
EOF
export PATH="$PWD/tools/node-v22.11.0-linux-x64/bin:$PATH"
```

2. Install mermaid-cli (it downloads its own headless Chromium): `npm i -g @mermaid-js/mermaid-cli`.
3. Install Chromium's system libraries, if `apt-get` is available:

```bash
apt-get update -qq && apt-get install -y -qq libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
  libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2 libx11-6 \
  libxcb1 libxext6 fonts-liberation
apt-get install -y -qq libasound2 || apt-get install -y -qq libasound2t64
```

4. Check nothing is missing; this must print nothing:
   `ldd $(find ~/.cache/puppeteer -name chrome-headless-shell -type f) | grep 'not found'`
5. The sandbox runs as root, so Chromium needs `--no-sandbox`: `export MMDC_NO_SANDBOX=1` (the build passes it on).
6. Test outside the build:

```bash
echo '{"args": ["--no-sandbox"]}' > pp.json
echo 'flowchart LR; A-->B' > t.mmd && mmdc -p pp.json -i t.mmd -o t.svg && echo OK
```

> If Node, npm or Chromium cannot be installed, say which fences are affected. Everything else still builds.
> Never replace a diagram with hand-written SVG or an image.

How to draw (presets, colour classes, Azure icons, edges) is in [writing-conventions.md §Diagram styles](writing-conventions.md).

## 6. Build and hand back

1. Write the Markdown and YAML as described in `SKILL.md` section B.
2. Build: `cd work && bash scripts/build-docs.sh`. Done only when it prints **build OK**.
3. Zip the project and offer it for download: `cd .. && python3 -m zipfile -c work.zip work/`.
4. List the `.md`, `.html` and `.docx` files that changed.

## Project instructions to paste (once, by the user)

```text
You publish documents with the dt-report-kit skill, version 1.3.2.
1. At the start of a task, if kit/dt-report-kit/ is missing, download
   https://github.com/DCS-GH/dt-report-kit/archive/refs/tags/v1.3.2.zip and copy its skills/dt-report-kit/
   folder to kit/dt-report-kit/ (if GitHub is blocked, unzip the uploaded dt-report-kit-*.zip instead).
   Read kit/dt-report-kit/SKILL.md and kit/dt-report-kit/references/chat-sandbox.md, and follow them.
2. Download only from github.com/DCS-GH/dt-report-kit, registry.npmjs.org (design files, mermaid-cli),
   github.com/jgm/pandoc, nodejs.org and the sandbox's package manager. Never upload project content anywhere.
3. Finish only when the build prints "build OK". Return the project folder as a ZIP for download and
   list the .md, .html and .docx files that changed.
```
