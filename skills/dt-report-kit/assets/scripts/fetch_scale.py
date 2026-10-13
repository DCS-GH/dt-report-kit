#!/usr/bin/env python3
"""Vendor the Telekom Scale design system (CSS with TeleNeoWeb @font-face, fonts, design tokens) into <assets_dir>/scale/
and mermaid.min.js into <assets_dir>/mermaid/ so every report HTML renders offline.
Sources: npm @telekom/scale-components (MPL-2.0), @telekom/design-tokens, mermaid (MIT).
Cross-platform (stdlib only). Usage:
  python scripts/fetch_scale.py [dist-tag]   default tag: next (3.x beta — the version the kit CSS was written against)
  python scripts/fetch_scale.py --mermaid-only   refresh only <assets_dir>/mermaid/
"""
import io, json, os, shutil, sys, tarfile, tempfile, urllib.request
import kitlib as K

K.chdir_root()
CFG = K.load_yaml("reports/publish.yaml", default={})
ASSETS = (CFG.get("reports") or {}).get("assets_dir", "reports/assets")
DEST = os.path.join(ASSETS, "scale")
MERMAID_DEST = os.path.join(ASSETS, "mermaid")
MERMAID_TAG = (CFG.get("mermaid") or {}).get("version", "latest")
MERMAID_ONLY = "--mermaid-only" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
TAG = ARGS[0] if ARGS else "next"
REGISTRY = "https://registry.npmjs.org/"


def npm_tarball(pkg, tag):
    with urllib.request.urlopen(REGISTRY + pkg, timeout=60) as r: meta = json.load(r)
    ver = meta["dist-tags"][tag]
    return ver, meta["versions"][ver]["dist"]["tarball"]


def extract(url, tmp):
    with urllib.request.urlopen(url, timeout=120) as r: data = r.read()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        members = [m for m in tf.getmembers() if m.name.startswith("package/") and ".." not in m.name]
        tf.extractall(tmp, members=members)
    return os.path.join(tmp, "package")


def fetch_mermaid(tmp):
    mver, murl = npm_tarball("mermaid", MERMAID_TAG)
    print(f"mermaid {mver}")
    mpkg = extract(murl, os.path.join(tmp, "m"))
    if os.path.isdir(MERMAID_DEST): shutil.rmtree(MERMAID_DEST)
    os.makedirs(MERMAID_DEST)
    shutil.copy(os.path.join(mpkg, "dist", "mermaid.min.js"), os.path.join(MERMAID_DEST, "mermaid.min.js"))
    mlic = os.path.join(mpkg, "LICENSE")
    if os.path.exists(mlic): shutil.copy(mlic, os.path.join(MERMAID_DEST, "LICENSE"))
    K.write(os.path.join(MERMAID_DEST, "VERSION"), mver + "\n")
    print(f"vendored into {MERMAID_DEST}: mermaid.min.js {mver}")


def main():
    tmp = tempfile.mkdtemp(prefix="dtkit-scale-")
    try:
        if MERMAID_ONLY: fetch_mermaid(tmp); return
        ver, url = npm_tarball("@telekom/scale-components", TAG)
        print(f"@telekom/scale-components {ver}")
        pkg = extract(url, os.path.join(tmp, "c"))
        if os.path.isdir(DEST): shutil.rmtree(DEST)
        os.makedirs(DEST)
        shutil.copytree(os.path.join(pkg, "dist", "scale-components"), os.path.join(DEST, "dist"))
        lic = os.path.join(pkg, "LICENSE")
        if os.path.exists(lic): shutil.copy(lic, os.path.join(DEST, "LICENSE"))
        # package.json deliberately not vendored: its devDependencies trigger Dependabot alerts for code never installed
        K.write(os.path.join(DEST, "VERSION"), ver + "\n")

        tver, turl = npm_tarball("@telekom/design-tokens", "latest")
        print(f"@telekom/design-tokens {tver}")
        tpkg = extract(turl, os.path.join(tmp, "t"))
        tok = os.path.join(DEST, "tokens"); os.makedirs(tok)
        css = os.path.join(tpkg, "dist", "css")
        if os.path.isdir(css): shutil.copytree(css, os.path.join(tok, "css"))
        tlic = os.path.join(tpkg, "LICENSE")
        if os.path.exists(tlic): shutil.copy(tlic, os.path.join(tok, "LICENSE"))
        K.write(os.path.join(tok, "VERSION"), tver + "\n")

        fonts = os.path.join(DEST, "dist", "fonts", "TeleNeoWeb")
        n = len(os.listdir(fonts)) if os.path.isdir(fonts) else 0
        print(f"vendored into {DEST}: scale-components.css, {n} TeleNeoWeb font files, tokens {tver}")
        if not os.path.exists(os.path.join(DEST, "dist", "scale-components.css")): raise SystemExit("scale-components.css missing after extract")
        fetch_mermaid(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
