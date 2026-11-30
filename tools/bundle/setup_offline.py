#!/usr/bin/env python3
"""Offline bundle only: put the bundled design system (and pandoc, if bundled) in place for a project — no network.
Replaces `python scripts/fetch_scale.py` after `dtkit.py init`.
  python <skill>/offline/setup_offline.py [ROOT]       ROOT = the project's docs root (holds scripts/ and reports/), default .
Prints the PATH line to use when a bundled pandoc is installed.
"""
import os, re, shutil, stat, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")


def assets_dir():
    p = os.path.join(root, "reports", "publish.yaml")
    if os.path.exists(p):
        m = re.search(r'^\s*assets_dir:\s*["\']?([^"\'#\n]+?)["\']?\s*(#.*)?$', open(p, encoding="utf-8").read(), re.M)
        if m: return m.group(1).strip().strip("/")
    return "reports/assets"


if not os.path.isdir(os.path.join(root, "scripts")):
    sys.exit(f"{root} has no scripts/ — run `python <skill>/assets/scripts/dtkit.py init {root}` first")

src = os.path.join(HERE, "scale")
dest = os.path.join(root, assets_dir(), "scale")
if not os.path.exists(os.path.join(src, "dist", "scale-components.css")): sys.exit(f"bundled design system missing: {src}")
if os.path.isdir(dest): shutil.rmtree(dest)
shutil.copytree(src, dest)
vf = os.path.join(src, "VERSION")
ver = open(vf, encoding="utf-8").read().strip() if os.path.exists(vf) else "?"
print(f"design system {ver} -> {dest}")

pandoc = os.path.join(HERE, "bin", "pandoc")
if os.path.exists(pandoc):
    os.chmod(pandoc, os.stat(pandoc).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)   # ZIP extraction drops the bit
    try:
        out = subprocess.run([pandoc, "--version"], capture_output=True, text=True, timeout=30).stdout.splitlines()[:1]
        print(f"bundled {out[0] if out else 'pandoc'} (Linux x86-64): export PATH=\"{os.path.dirname(pandoc)}:$PATH\"")
    except OSError as e:
        print(f"bundled pandoc does not run on this machine ({e}); use a local pandoc >= 3")
print("next: edit reports/*.yaml, then bash scripts/build-docs.sh (never run fetch_scale.py offline)")
