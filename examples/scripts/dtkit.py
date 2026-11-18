#!/usr/bin/env python3
"""Adopt, upgrade and verify the dt-report-kit golden format in a project (stdlib only).

Run it from the installed skill (or a kit checkout) against a project's docs root — the folder that will hold
scripts/ and reports/ (the repo root, or a sub-folder such as docs/architecture):

  python <skill>/assets/scripts/dtkit.py init    [ROOT] [--name N] [--subtitle S] [--org O] [--author A] [--classification C]
  python <skill>/assets/scripts/dtkit.py upgrade [ROOT] [--dry-run]
  python <skill>/assets/scripts/dtkit.py verify  [ROOT]
  python <skill>/assets/scripts/dtkit.py manifest [--check]          (kit development: refresh assets/kit-manifest.json)

init     copies the kit-owned files (scripts/, <assets_dir>/ CSS, template, Word reference, brand), creates the three YAML
         configs only if missing, writes <ROOT>/.dt-report-kit.json and the .gitignore entries. Never touches .md/.csv.
upgrade  refreshes kit-owned files to this kit version (also for projects that copied the kit by hand); YAML, CSV and
         Markdown are never touched. Prints what changed.
verify   exit 1 if a kit-owned file is missing or differs from the golden format. Run from the skill it also reports
         whether the project is behind this kit; run as scripts/dtkit.py inside a project it checks against the stamp.
"""
import argparse, hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.dirname(HERE)
MANIFEST = os.path.join(ASSETS, "kit-manifest.json")          # present only in the skill, not in project copies
STAMP = ".dt-report-kit.json"
TEXT_EXT = {".py", ".ps1", ".sh", ".lua", ".css", ".html", ".md", ".svg", ".yaml", ".yml", ".json", ".txt"}
GITIGNORE_LINES = ["scale/"]                                  # relative to <assets_dir>; fetch_scale.py recreates it
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8", errors="replace")


def sha(path):
    data = open(path, "rb").read()
    if os.path.splitext(path)[1].lower() in TEXT_EXT: data = data.replace(b"\r\n", b"\n")   # EOL-agnostic
    return hashlib.sha256(data).hexdigest()


def kit_files():
    """(source path in the skill, project path relative to ROOT with {assets} placeholder) for every kit-owned file."""
    out = []
    for base, dest in (("scripts", "scripts"), ("report-assets", "{assets}")):
        src_root = os.path.join(ASSETS, base)
        for d, dirs, files in os.walk(src_root):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(files):
                if f.endswith(".pyc"): continue
                rel = os.path.relpath(os.path.join(d, f), src_root).replace("\\", "/")
                out.append((os.path.join(d, f), f"{dest}/{rel}"))
    return out


def kit_version():
    if os.path.exists(MANIFEST): return json.load(open(MANIFEST, encoding="utf-8")).get("version", "unknown")
    return "unknown"


def assets_dir(root):
    """<assets_dir> from the project's reports/publish.yaml (simple scan, no yaml dependency), default reports/assets."""
    p = os.path.join(root, "reports", "publish.yaml")
    if os.path.exists(p):
        m = re.search(r'^\s*assets_dir:\s*["\']?([^"\'#\n]+?)["\']?\s*(#.*)?$', open(p, encoding="utf-8").read(), re.M)
        if m: return m.group(1).strip().strip("/")
    return "reports/assets"


def resolve(rel, adir): return rel.replace("{assets}", adir)


def write_stamp(root, adir):
    files = {resolve(r, adir): sha(os.path.join(root, resolve(r, adir))) for _, r in kit_files()}
    stamp = {"kit": "dt-report-kit", "version": kit_version(), "assets_dir": adir, "files": files}
    with open(os.path.join(root, STAMP), "w", encoding="utf-8", newline="\n") as f: json.dump(stamp, f, indent=1, sort_keys=True); f.write("\n")


def ensure_gitignore(root, adir):
    p = os.path.join(root, ".gitignore")
    have = open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else []
    want = [f"/{adir}/{x}" for x in GITIGNORE_LINES] + ["__pycache__/"]
    add = [w for w in want if w not in have]
    if add:
        with open(p, "a", encoding="utf-8", newline="\n") as f:
            if have and have[-1].strip(): f.write("\n")
            f.write("# dt-report-kit: vendored design system, build-time only (python scripts/fetch_scale.py recreates it)\n")
            f.write("\n".join(add) + "\n")
    return add


def copy_kit(root, adir, dry=False):
    changed = []
    for src, rel in kit_files():
        dst = os.path.join(root, resolve(rel, adir))
        state = "new" if not os.path.exists(dst) else ("changed" if sha(dst) != sha(src) else None)
        if state:
            changed.append((state, resolve(rel, adir)))
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
                if dst.endswith(".sh"): os.chmod(dst, 0o755)
    return changed


def set_project(path, opts):
    text = open(path, encoding="utf-8").read()
    for key in ("name", "subtitle", "org", "author", "classification"):
        v = getattr(opts, key, None)
        if v: text = re.sub(rf'^(\s+{key}:\s*)"[^"]*"', lambda m: f'{m.group(1)}{json.dumps(v, ensure_ascii=False)}', text, count=1, flags=re.M)
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)


def cmd_init(root, opts):
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)
    created = []
    for f in sorted(os.listdir(os.path.join(ASSETS, "config"))):
        dst = os.path.join(root, "reports", f)
        if not os.path.exists(dst):
            shutil.copyfile(os.path.join(ASSETS, "config", f), dst); created.append(f"reports/{f}")
    if "reports/publish.yaml" in created: set_project(os.path.join(root, "reports", "publish.yaml"), opts)
    adir = assets_dir(root)
    changed = copy_kit(root, adir)
    write_stamp(root, adir); ign = ensure_gitignore(root, adir)
    print(f"dt-report-kit {kit_version()} initialised in {root}")
    for c in created: print(f"  config  {c}  (edit it)")
    print(f"  kit     {len(changed)} file(s) copied into scripts/ and {adir}/")
    for i in ign: print(f"  ignore  {i}")
    print("next: python scripts/fetch_scale.py  ->  edit reports/*.yaml  ->  build-docs (see ADOPTING.md)")
    return 0


def cmd_upgrade(root, opts):
    if not os.path.exists(os.path.join(root, "reports", "publish.yaml")):
        print(f"{root}: no reports/publish.yaml — run init first"); return 1
    adir = assets_dir(root)
    old = json.load(open(os.path.join(root, STAMP), encoding="utf-8")).get("version") if os.path.exists(os.path.join(root, STAMP)) else "unstamped"
    changed = copy_kit(root, adir, dry=opts.dry_run)
    for state, rel in changed: print(f"  {state:8}{rel}")
    if opts.dry_run: print(f"dry run: {len(changed)} file(s) would change ({old} -> {kit_version()})"); return 0
    write_stamp(root, adir); ensure_gitignore(root, adir)
    print(f"upgraded {old} -> {kit_version()}: {len(changed)} file(s) changed. Rebuild with build-docs, then commit.")
    return 0


def cmd_verify(root, opts):
    adir = assets_dir(root); problems = []
    stamp_path = os.path.join(root, STAMP)
    stamp = json.load(open(stamp_path, encoding="utf-8")) if os.path.exists(stamp_path) else None
    if os.path.exists(MANIFEST):                                       # run from the skill: compare with this kit
        man = json.load(open(MANIFEST, encoding="utf-8"))
        expected = {resolve(r, adir): h for r, h in man["files"].items()}; ref = f"kit {man['version']}"
        if stamp is None: problems.append(f"{STAMP} missing — run init/upgrade")
        elif stamp.get("version") != man["version"]: problems.append(f"project stamped {stamp.get('version')}, kit is {man['version']} — run upgrade")
    elif stamp:                                                        # run inside a project: compare with the stamp
        expected = stamp["files"]; ref = f"stamp {stamp.get('version')}"
    else:
        print(f"{STAMP} missing and no kit manifest — run init/upgrade from the skill"); return 1
    drift = 0
    for rel, h in sorted(expected.items()):
        p = os.path.join(root, rel)
        if not os.path.exists(p): problems.append(f"missing  {rel}"); drift += 1
        elif sha(p) != h: problems.append(f"differs  {rel}"); drift += 1
    if os.path.exists(MANIFEST) and stamp and stamp.get("version") == man["version"] and drift:
        problems.append(f"stamped {man['version']} like the kit, yet {drift} kit file(s) differ — a pre-release copy of this version "
                        f"or a local edit; run upgrade (local customisations belong in publish.yaml / portal.yaml, see ADOPTING.md §C)")
    for p in problems: print(f"  {p}")
    print(f"golden format ({ref}): {'OK' if not problems else f'{len(problems)} problem(s)'}  [{root}]")
    if problems and os.path.exists(MANIFEST): print(f"fix: python {os.path.abspath(__file__)} upgrade {root}")
    return 1 if problems else 0


def cmd_manifest(opts):
    version = "unknown"
    pj = os.path.join(ASSETS, "..", "..", "..", "plugin.json")
    if os.path.exists(pj): version = json.load(open(pj, encoding="utf-8"))["version"]
    files = {rel: sha(src) for src, rel in kit_files() if os.path.basename(src) != "kit-manifest.json"}
    man = {"kit": "dt-report-kit", "version": version, "files": files}
    text = json.dumps(man, indent=1, sort_keys=True) + "\n"
    if opts.check:
        cur = open(MANIFEST, encoding="utf-8").read().replace("\r\n", "\n") if os.path.exists(MANIFEST) else ""
        if cur != text: print("assets/kit-manifest.json is stale — run: python skills/dt-report-kit/assets/scripts/dtkit.py manifest"); return 1
        print("kit manifest up to date"); return 0
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f: f.write(text)
    print(f"wrote {MANIFEST} ({len(files)} files, version {version})"); return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init"); i.add_argument("root", nargs="?", default=".")
    for k in ("name", "subtitle", "org", "author", "classification"): i.add_argument(f"--{k}")
    u = sub.add_parser("upgrade"); u.add_argument("root", nargs="?", default="."); u.add_argument("--dry-run", action="store_true")
    v = sub.add_parser("verify"); v.add_argument("root", nargs="?", default=".")
    m = sub.add_parser("manifest"); m.add_argument("--check", action="store_true")
    o = ap.parse_args()
    if o.cmd == "manifest": return cmd_manifest(o)
    root = os.path.abspath(o.root)
    if o.cmd in ("init", "upgrade") and not os.path.exists(MANIFEST):
        print("init/upgrade must run from the installed skill or a kit checkout: "
              "python <skill>/assets/scripts/dtkit.py " + o.cmd); return 2
    return {"init": cmd_init, "upgrade": cmd_upgrade, "verify": cmd_verify}[o.cmd](root, o)


if __name__ == "__main__":
    sys.exit(main())
