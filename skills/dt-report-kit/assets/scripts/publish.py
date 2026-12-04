#!/usr/bin/env python3
"""dt-report-kit orchestrator. Reads reports/publish.yaml and:
  1. runs hooks.pre                               (e.g. regenerate an index .md from registers)
  2. writes the plain-language guide .md; pre-renders ```mermaid fences (render_mermaid.py → SVG/PNG)
  3. builds every report and document → .html (Telekom Scale template) + .docx (DT reference), callout injected;
     every .html is self-contained (CSS, TeleNeo fonts, images, diagrams inlined) and every .docx carries the Scale look
     (header/footer, kicker, chips, badges, plain-language box): each file can be sent on its own
  4. builds the portal (build_portal.py)
  5. checks: triplets fresh · plain-language coverage · every report linked from portal · portal hrefs resolve · secrets ·
     mermaid rendered (+ walkthrough steps valid) · every .html standalone (no external asset references); notes local
     images in .md sources
  6. runs hooks.post
Exit 1 on any check failure. Usage:
  python3 scripts/publish.py                 full build + checks
  python3 scripts/publish.py --only <md>...  rebuild given .md files only (no checks)
  python3 scripts/publish.py --check         checks only
"""
import datetime, glob, os, re, shutil, subprocess, sys, tempfile
import kitlib as K
import docxlib

K.chdir_root()
os.environ["PYTHONIOENCODING"] = "utf-8"   # child scripts print UTF-8 regardless of the Windows console code page
CFG = K.load_yaml("reports/publish.yaml")
P = CFG["project"]; RC = CFG["reports"]; ASSETS = RC.get("assets_dir", "reports/assets")
TPL = f"{ASSETS}/scale-template.html"; REF = f"{ASSETS}/dt-reference.docx"
MERMAID_OUT = f"{ASSETS}/mermaid-out"; MERMAID_FILTER = "scripts/filters/mermaid.lua"; DOCX_FILTER = "scripts/filters/docx-scale.lua"
TOC = str(CFG.get("checks", {}).get("pandoc_toc_depth", 2))
TODAY = datetime.date.today().isoformat()
PORTAL_OUT = CFG.get("portal", {}).get("output", "reports/index.html")
GUIDE = CFG.get("plain_language", {}).get("guide")
TMP = tempfile.mkdtemp(prefix="dtkit-")


def run(cmd, **kw):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), **kw)
    if r.returncode: raise SystemExit(f"command failed ({r.returncode}): {cmd}")
    return r


def relpath_from(html_out, target):
    return os.path.relpath(target, os.path.dirname(html_out) or ".").replace("\\", "/")


def common_vars(html_out):
    ap = relpath_from(html_out, ASSETS)
    v = {"assetpath": ap, "appname": P["name"], "appsubtitle": P.get("subtitle", ""), "org": P.get("org", ""),
         "kicker": K.kicker_for(CFG, html_out[:-5] + ".md"), "favicons": K.favicon_links(ap)}
    if P.get("portal"): v["portal"] = relpath_from(html_out, P["portal"])
    if P.get("cobrand_logo"): v["cobrand"] = K.cobrand_img(P, html_out)
    return [a for k, val in v.items() for a in ("--variable", f"{k}={val}")]


def front_matter(md):
    m = re.match(r"^---\n(.*?)\n---\n", K.read(md).replace("\r\n", "\n"), re.S)
    return (K.yaml.safe_load(m.group(1)) or {}) if m else {}


def pandoc_pair(src_md, base, meta=None):
    html_out, docx_out = base + ".html", base + ".docx"
    fm = {**front_matter(src_md), **(meta or {})}
    m = [a for k, val in (meta or {}).items() for a in ("-M", f"{k}={val}")]
    # HTML resolves image paths relative to the page; for DOCX pandoc must be told to look next to the .md as well.
    mcfg = CFG.get("mermaid") or {}
    f_html = ["--lua-filter", MERMAID_FILTER, "-M", f"mermaid-out={relpath_from(html_out, MERMAID_OUT)}",
              "-M", f"mermaid-visio={'true' if mcfg.get('visio') else 'false'}",
              "-M", f"mermaid-walkthrough={mcfg.get('walkthrough') or 'manual'}"]
    f_docx = ["--lua-filter", MERMAID_FILTER, "-M", f"mermaid-out={MERMAID_OUT}",
              "--lua-filter", DOCX_FILTER, "--resource-path", os.pathsep.join([os.path.dirname(base) or ".", "."])]
    run(["pandoc", src_md, "--template", TPL, "--standalone", "--toc", "--toc-depth", TOC, *common_vars(html_out), *m, *f_html, "-o", html_out])
    K.make_standalone(html_out)
    run(["pandoc", src_md, "--reference-doc", REF, "--toc", "--toc-depth", TOC, *m, *f_docx, "-o", docx_out])
    cls, date, author = (str(fm.get(k) or d) for k, d in (("classification", P.get("classification", "")), ("date", ""), ("author", P.get("author", ""))))
    docxlib.finish(docx_out, {"APPNAME": P["name"], "APPSUBTITLE": P.get("subtitle", ""), "AUTHOR": author, "CLASSIFICATION": cls,
                              "ORG": P.get("org", ""), "DATE": date or TODAY},
                   K.kicker_for(CFG, base + ".md"), [(cls, True), (date, False), (author, False)])
    print(f"built {html_out} + .docx")


def has_mermaid():
    files = [b + ".md" for b in K.report_bases(CFG)] + [d["path"] for d in all_documents()]
    return any(os.path.exists(f) and re.search(r"^```\s*mermaid", K.read(f), re.M) for f in files)


def mermaid_prepare(check_only=False):
    """Render fences to SVG/PNG with the Scale theme (or verify they are rendered)."""
    if not has_mermaid(): return 0
    args = [sys.executable, "scripts/render_mermaid.py"] + (["--check"] if check_only else [])
    return 1 if subprocess.run(args).returncode else 0


def with_callout(base):
    """Copy of the report with the plain-language callout inserted after the YAML front matter (CRLF stripped)."""
    src = base + ".md"; out = os.path.join(TMP, base.replace("/", "_") + ".md")
    text = K.read(src).replace("\r\n", "\n")
    co = subprocess.run([sys.executable, "scripts/plain_language.py", "callout", base], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    if co:
        m = re.match(r"^---\n.*?\n---\n", text, re.S)
        text = (m.group(0) + "\n" + co + "\n" + text[m.end():]) if m else (co + "\n\n" + text)
    K.write(out, text)
    return out


def build_report(base):
    pandoc_pair(with_callout(base), base)


def build_document(d):
    base = d["path"][:-3]; tmp = os.path.join(TMP, "doc_" + os.path.basename(base) + ".md")
    K.write(tmp, K.read(d["path"]).replace("\r\n", "\n"))
    pandoc_pair(tmp, base, {"title": d["title"], "subtitle": d.get("subtitle", ""), "author": P["author"], "date": TODAY, "classification": P["classification"]})


def all_documents():
    return CFG.get("documents") or []


def checks():
    p = 0
    bases = K.report_bases(CFG) + [d["path"][:-3] for d in all_documents()]
    for base in bases:
        md = base + ".md"
        for ext in (".html", ".docx"):
            if not os.path.exists(base + ext): p += 1; print(f"  !! {base}{ext} missing (run the build)")
            elif os.path.getmtime(base + ext) < os.path.getmtime(md) - 5: p += 1; print(f"  !! {base}{ext} older than {md}")
    if os.path.exists(PORTAL_OUT):
        portal = K.read(PORTAL_OUT); pdir = os.path.dirname(PORTAL_OUT)
        for h in sorted(set(re.findall(r'href="([^"#][^"]*)"', portal))):
            if not re.match(r"^[a-z]+:", h) and not os.path.exists(os.path.join(pdir, h)): p += 1; print(f"  !! portal link target missing: {h}")
        for base in K.report_bases(CFG):
            if base == (GUIDE[:-3] if GUIDE else None): continue
            if relpath_from(PORTAL_OUT, base + ".html") not in portal: p += 1; print(f"  !! report not linked from portal: {base}")
    else: p += 1; print(f"  !! {PORTAL_OUT} missing")
    r = subprocess.run([sys.executable, "scripts/plain_language.py", "audit"]); p += 1 if r.returncode else 0
    p += mermaid_prepare(check_only=True)
    for html_file in [b + ".html" for b in bases] + [PORTAL_OUT]:
        refs = K.local_refs(K.read(html_file)) if os.path.exists(html_file) else []
        if refs: p += 1; print(f"  !! {html_file} is not standalone (external assets: {', '.join(sorted(set(refs))[:3])}) — run the build")
    for base in bases:
        imgs = [i for i in re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)", K.read(base + ".md")) if not re.match(r"^(data:|[a-z]+://)", i)]
        if imgs: print(f"  .. note: {base}.md references local images ({', '.join(imgs[:3])}); the .html/.docx embed them, the .md alone does not")
    for pat in CFG.get("checks", {}).get("secrets") or []:
        for f in glob.glob(pat, recursive=True):
            if os.path.isfile(f) and not f.endswith((".png", ".jpg", ".docx", ".pcap", ".pcapng")) and K.SECRET_RE.search(K.read(f)):
                p += 1; print(f"  !! possible secret in {f}")
    print(f"kit checks: {p} problem(s)")
    return p


def main(argv):
    try:
        if argv[:1] == ["--check"]: sys.exit(1 if checks() else 0)
        if argv[:1] == ["--only"]:
            if mermaid_prepare(): sys.exit(1)
            for md in argv[1:]:
                base = K.rel(md)[:-3]
                doc = next((d for d in all_documents() if d["path"][:-3] == base), None)
                build_document(doc) if doc else build_report(base)
            return
        for h in CFG.get("hooks", {}).get("pre") or []: run(h)
        run([sys.executable, "scripts/plain_language.py", "guide"])
        if mermaid_prepare(): sys.exit(1)
        for base in K.report_bases(CFG): build_report(base)
        for d in all_documents(): build_document(d)
        run([sys.executable, "scripts/build_portal.py"])
        problems = checks()
        for h in CFG.get("hooks", {}).get("post") or []:
            if subprocess.run(h, shell=True).returncode: problems += 1
        if problems: sys.exit(1)
        print("build OK")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1:])
