#!/usr/bin/env python3
"""Pre-render every ```mermaid fence in the configured reports/documents to SVG + PNG with mermaid-cli (mmdc).
Output: <assets_dir>/mermaid-out/<sha1-of-source>.svg|.png — content-addressed, so unchanged diagrams are never
re-rendered and stale files can be pruned. The pandoc filter (scripts/filters/mermaid.lua) looks images up by the
same hash: HTML gets live mermaid.js + <noscript> SVG fallback, DOCX gets the PNG.
Usage:
  python3 scripts/render_mermaid.py            render missing images, prune orphans
  python3 scripts/render_mermaid.py --check    exit 1 if any fence lacks a rendered image (no mmdc needed)
Env: MMDC (command, default "mmdc"; e.g. "npx -y @mermaid-js/mermaid-cli"), PUPPETEER_CACHE_DIR passthrough,
     MMDC_NO_SANDBOX=1 (launch headless Chromium with --no-sandbox; CI runners only).
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
import kitlib as K

K.chdir_root()
CFG = K.load_yaml("reports/publish.yaml")
ASSETS = CFG["reports"].get("assets_dir", "reports/assets")
OUT = os.path.join(ASSETS, "mermaid-out")
FENCE = re.compile(r"^```\s*mermaid[^\n]*\n(.*?)^```\s*$", re.M | re.S)
MMDC = os.environ.get("MMDC", "mmdc").split()
PNG_SCALE = str(CFG.get("mermaid", {}).get("png_scale", 2))
THEME_CSS = CFG.get("mermaid", {}).get("css")   # optional extra CSS file passed to mmdc --cssFile


def sources():
    files = [b + ".md" for b in K.report_bases(CFG)] + [d["path"] for d in CFG.get("documents") or []]
    for f in files:
        if os.path.exists(f):
            for m in FENCE.finditer(K.read(f).replace("\r\n", "\n")):
                yield f, m.group(1).strip() + "\n"


def digest(src):
    return hashlib.sha1(src.encode("utf-8")).hexdigest()[:16]


def render(src, h):
    tmp = tempfile.mkdtemp(prefix="dtkit-mmd-")
    try:
        inp = os.path.join(tmp, "d.mmd"); K.write(inp, src)
        extra = ["--cssFile", THEME_CSS] if THEME_CSS and os.path.exists(THEME_CSS) else []
        if os.environ.get("MMDC_NO_SANDBOX"):  # CI containers / Ubuntu 23.10+ runners without unprivileged user namespaces
            pcfg = os.path.join(tmp, "puppeteer.json"); K.write(pcfg, '{"args": ["--no-sandbox", "--disable-setuid-sandbox"]}')
            extra += ["-p", pcfg]
        for ext, args in ((".svg", []), (".png", ["-s", PNG_SCALE])):
            out = os.path.join(OUT, h + ext)
            r = subprocess.run([*MMDC, "-q", "-b", "transparent", "-i", inp, "-o", out, *args, *extra],
                               shell=(os.name == "nt"), capture_output=True, text=True)
            if r.returncode or not os.path.exists(out):
                err = "\n".join(l for l in (r.stderr or r.stdout).splitlines() if not l.strip().startswith("at "))[:800]
                raise SystemExit(f"mmdc failed for diagram {h}{ext}:\n{err}\n--- source ---\n{src}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    wanted = {}
    for f, src in sources():
        wanted.setdefault(digest(src), (f, src))
    missing = [h for h in wanted if not (os.path.exists(os.path.join(OUT, h + ".svg")) and os.path.exists(os.path.join(OUT, h + ".png")))]
    if argv[:1] == ["--check"]:
        for h in missing: print(f"  !! mermaid diagram not rendered: {wanted[h][0]} ({h}) — run scripts/render_mermaid.py")
        print(f"mermaid: {len(wanted)} diagram(s), {len(missing)} missing")
        sys.exit(1 if missing else 0)
    if missing and not shutil.which(MMDC[0]):
        raise SystemExit(f"{MMDC[0]} not found — install @mermaid-js/mermaid-cli (npm i -g) or set MMDC")
    for h in missing:
        render(wanted[h][1], h); print(f"rendered mermaid {h} ({wanted[h][0]})")
    for fn in os.listdir(OUT):
        if fn.rsplit(".", 1)[0] not in wanted and fn.endswith((".svg", ".png")):
            os.remove(os.path.join(OUT, fn)); print(f"pruned {fn}")
    print(f"mermaid: {len(wanted)} diagram(s), {len(missing)} rendered")


if __name__ == "__main__":
    main(sys.argv[1:])
