#!/usr/bin/env python3
"""Zip the skill for chat assistants without repo access (ChatGPT / Claude projects with internet).

  python tools/build_bundle.py [--out dist]      ->  <out>/dt-report-kit-<ver>.zip

The ZIP is the skill folder as is (scripts, templates, logos, icons, references), text files with LF endings for
Linux sandboxes. The sandbox setup (Scale, pandoc, mermaid-cli) is in references/chat-sandbox.md inside the skill.
"""
import argparse, json, os, sys, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "skills", "dt-report-kit")
TEXT_EXT = {".py", ".ps1", ".sh", ".lua", ".css", ".html", ".md", ".svg", ".yaml", ".yml", ".json", ".txt"}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default=os.path.join(REPO, "dist"))
args = ap.parse_args()

ver = json.load(open(os.path.join(REPO, "plugin.json"), encoding="utf-8"))["version"]
os.makedirs(args.out, exist_ok=True)
target = os.path.join(args.out, f"dt-report-kit-{ver}.zip")
with zipfile.ZipFile(target, "w") as zf:
    for d, dirs, files in os.walk(SKILL):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc"): continue
            p = os.path.join(d, f)
            rel = os.path.relpath(p, SKILL).replace("\\", "/")
            data = open(p, "rb").read()
            if os.path.splitext(f)[1].lower() in TEXT_EXT: data = data.replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(f"dt-report-kit/{rel}", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = ((0o755 if f.endswith(".sh") else 0o644) | 0o100000) << 16
            zf.writestr(info, data)
with zipfile.ZipFile(target) as zf:
    names = zf.namelist()
    if zf.testzip(): sys.exit(f"corrupt {target}")
for need in ("SKILL.md", "references/chat-sandbox.md", "assets/kit-manifest.json"):
    if f"dt-report-kit/{need}" not in names: sys.exit(f"{target}: {need} missing")
print(f"{target}: {len(names)} files, {os.path.getsize(target) / 1e6:.1f} MB")
