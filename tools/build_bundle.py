#!/usr/bin/env python3
"""Build self-contained skill ZIPs for chat assistants without repo access (ChatGPT / Claude projects, air-gapped VMs).

  python tools/build_bundle.py [--variant online|offline|both] [--out dist] [--scale DIR]
                               [--pandoc-version 3.6.4] [--no-pandoc]

online   the skill folder + START-HERE.md; the assistant fetches Scale, pandoc and mermaid-cli at build time.
offline  the same + Telekom Scale CSS/fonts (offline/scale), pandoc for Linux x86-64 (offline/bin) and
         offline/setup_offline.py, so a sandbox without internet can build. Diagrams need pre-rendered SVG/PNG.

--scale DIR uses an already vendored <assets_dir>/scale (e.g. examples/reports/assets/scale) instead of npm.
Needs internet on this machine only for what is not given locally. Output: <out>/dt-report-kit-<ver>-<variant>.zip
"""
import argparse, datetime, io, json, os, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "skills", "dt-report-kit")
BUNDLE_SRC = os.path.join(REPO, "tools", "bundle")
EXEC_EXT = (".sh",)
TEXT_EXT = {".py", ".ps1", ".sh", ".lua", ".css", ".html", ".md", ".svg", ".yaml", ".yml", ".json", ".txt"}


def skill_files():
    for d, dirs, files in os.walk(SKILL):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if not f.endswith(".pyc"): yield os.path.join(d, f)


def fetch_scale(tmp):
    """Run the kit's own fetch_scale.py in a throw-away project so the bundle carries exactly what projects get."""
    proj = os.path.join(tmp, "scale-proj")
    os.makedirs(os.path.join(proj, "scripts"))
    for f in ("fetch_scale.py", "kitlib.py"):
        shutil.copy(os.path.join(SKILL, "assets", "scripts", f), os.path.join(proj, "scripts", f))
    if subprocess.run([sys.executable, os.path.join(proj, "scripts", "fetch_scale.py")]).returncode:
        sys.exit("fetch_scale.py failed (internet needed, or pass --scale DIR)")
    return os.path.join(proj, "reports", "assets", "scale")


def fetch_pandoc(version):
    url = f"https://github.com/jgm/pandoc/releases/download/{version}/pandoc-{version}-linux-amd64.tar.gz"
    print(f"downloading {url}")
    with urllib.request.urlopen(url, timeout=300) as r: data = r.read()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        member = next(m for m in tf.getmembers() if m.name.endswith("/bin/pandoc"))
        return tf.extractfile(member).read(), url


def add(zf, arc, data=None, path=None, executable=False):
    info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = ((0o755 if executable else 0o644) | 0o100000) << 16
    if path is not None:
        with open(path, "rb") as f: data = f.read()
    zf.writestr(info, data)


def build(variant, out, scale_dir, pandoc, kit_ver):
    built = datetime.date.today().isoformat()
    scale_ver = pandoc_note = "-"
    if variant == "offline":
        vf = os.path.join(scale_dir, "VERSION")
        scale_ver = open(vf, encoding="utf-8").read().strip() if os.path.exists(vf) else "unknown"
    if pandoc: pandoc_note = f"`dt-report-kit/offline/bin/pandoc` ({pandoc[2]})"
    elif variant == "offline": pandoc_note = "not bundled: install pandoc 3 locally"
    readme = open(os.path.join(BUNDLE_SRC, f"START-HERE-{variant}.md"), encoding="utf-8").read().replace("\r\n", "\n")
    for k, v in {"KIT_VERSION": kit_ver, "SCALE_VERSION": scale_ver, "PANDOC": pandoc_note, "BUILT": built,
                 "PANDOC_VERSION": args.pandoc_version}.items():
        readme = readme.replace("{{" + k + "}}", v)

    target = os.path.join(out, f"dt-report-kit-{kit_ver}-{variant}.zip")
    with zipfile.ZipFile(target, "w") as zf:
        for p in skill_files():
            rel = os.path.relpath(p, SKILL).replace("\\", "/")
            data = open(p, "rb").read()
            if os.path.splitext(p)[1].lower() in TEXT_EXT: data = data.replace(b"\r\n", b"\n")   # Linux sandboxes
            add(zf, f"dt-report-kit/{rel}", data, executable=rel.endswith(EXEC_EXT))
        add(zf, "dt-report-kit/START-HERE.md", readme.encode("utf-8"))
        meta = {"kit_version": kit_ver, "variant": variant, "built": built}
        if variant == "offline":
            setup = open(os.path.join(BUNDLE_SRC, "setup_offline.py"), "rb").read().replace(b"\r\n", b"\n")
            add(zf, "dt-report-kit/offline/setup_offline.py", setup)
            for d, dirs, files in os.walk(scale_dir):
                dirs.sort()
                for f in sorted(files):
                    rel = os.path.relpath(os.path.join(d, f), scale_dir).replace("\\", "/")
                    add(zf, f"dt-report-kit/offline/scale/{rel}", path=os.path.join(d, f))
            meta["scale_version"] = scale_ver
            if pandoc:
                add(zf, "dt-report-kit/offline/bin/pandoc", pandoc[0], executable=True)
                add(zf, "dt-report-kit/offline/bin/PANDOC-SOURCE.txt",
                    f"pandoc {pandoc[2]} for Linux x86-64, unmodified upstream binary.\nDownloaded from: {pandoc[1]}\n"
                    f"License: GPL-2.0-or-later. Source: https://github.com/jgm/pandoc/tree/{pandoc[2]}\n".encode("utf-8"))
                meta["pandoc_version"] = pandoc[2]
        add(zf, "dt-report-kit/BUNDLE.json", (json.dumps(meta, indent=1) + "\n").encode("utf-8"))
    with zipfile.ZipFile(target) as zf:
        names = zf.namelist()
        bad = zf.testzip()
    if bad: sys.exit(f"corrupt entry {bad} in {target}")
    for need in ("dt-report-kit/SKILL.md", "dt-report-kit/START-HERE.md", "dt-report-kit/assets/kit-manifest.json"):
        if need not in names: sys.exit(f"{target}: {need} missing")
    if variant == "offline" and "dt-report-kit/offline/scale/dist/scale-components.css" not in names:
        sys.exit(f"{target}: Scale CSS missing")
    print(f"{target}: {len(names)} files, {os.path.getsize(target) / 1e6:.1f} MB")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--variant", choices=("online", "offline", "both"), default="both")
ap.add_argument("--out", default=os.path.join(REPO, "dist"))
ap.add_argument("--scale", help="existing vendored scale dir (skips npm)")
ap.add_argument("--pandoc-version", default="3.6.4")
ap.add_argument("--no-pandoc", action="store_true", help="offline bundle without the Linux pandoc binary")
args = ap.parse_args()

kit_ver = json.load(open(os.path.join(REPO, "plugin.json"), encoding="utf-8"))["version"]
os.makedirs(args.out, exist_ok=True)
variants = ("online", "offline") if args.variant == "both" else (args.variant,)
tmp = tempfile.mkdtemp(prefix="dtkit-bundle-")
try:
    scale_dir, pandoc = None, None
    if "offline" in variants:
        scale_dir = os.path.abspath(args.scale) if args.scale else fetch_scale(tmp)
        if not os.path.exists(os.path.join(scale_dir, "dist", "scale-components.css")):
            sys.exit(f"{scale_dir} is not a vendored scale dir (dist/scale-components.css missing)")
        if not args.no_pandoc:
            data, url = fetch_pandoc(args.pandoc_version)
            pandoc = (data, url, args.pandoc_version)
    for v in variants:
        build(v, args.out, scale_dir, pandoc if v == "offline" else None, kit_ver)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
