#!/usr/bin/env python3
"""Assert the key markup of a built smoke fixture (cwd = fixture root). Exit 1 with the first failing assertion."""
import os, sys

checks = [
    ("reports/site-a-p0-discovery-report.html", 'class="plain-language"', "callout not injected"),
    ("reports/site-a-p0-discovery-report.html", 'rel="icon" href="data:image/x-icon;base64,', "favicon inlined in report"),
    ("reports/site-a-p0-discovery-report.html", 'class="scl-cobrand" src="data:image/png;base64,', "co-brand logo inlined in report footer"),
    ("reports/site-a-p0-discovery-report.html", "src:url(data:font/woff2;base64,", "TeleNeo font inlined"),
    ("reports/site-a-p0-discovery-report.html", "--telekom-color-primary-standard", "Scale tokens inlined"),
    ("reports/defects/EX-001-mgmt-port-exposed.html", 'scl-kicker">Defect record', "defect kicker"),
    ("reports/defects/EX-001-mgmt-port-exposed.html", "src:url(data:font/woff2;base64,", "fonts inlined from defects/"),
    ("docs/SCOPE.html", ".scl-doc-header", "report CSS inlined from docs/"),
    ("docs/SCOPE.html", 'scl-kicker">Project document', "doc kicker"),
    ("reports/index.html", 'class="kpi fail"', "KPI tiles"),
    ("reports/index.html", "details class='plain'", "plain panel on card"),
    ("reports/index.html", "EX-001-mgmt-port-exposed.docx", "Word link on defect card"),
    ("reports/index.html", 'id="mx0"', "explorer"),
    ("reports/index.html", "3<span> / 4</span>", "computed evidenced/total"),
    ("reports/index.html", "pl-inline'>The product shows one more menu", "finding one-liner"),
    ("reports/index.html", 'rel="icon" href="data:image/x-icon;base64,', "favicon inlined in portal"),
    ("reports/index.html", "src:url(data:font/woff2;base64,", "fonts inlined in portal"),
    ("reports/index.html", 'class="scl-cobrand"', "co-brand logo in portal footer"),
    ("reports/index.html", "Phase 0 executed at Site A", "timeline item"),
    ("reports/site-a-p0-discovery-report.html", '<figure class="mermaid-figure" data-mermaid=', "mermaid figure"),
    ("reports/site-a-p0-discovery-report.html", '<svg id="mmd-', "mermaid SVG inlined with a unique id"),
]
import glob, re, zipfile
sys.path.insert(0, "scripts"); import kitlib as K
if not glob.glob("reports/assets/mermaid-out/*.png"): sys.exit("SMOKE FAIL: no PNG rendered by render_mermaid.py")
with zipfile.ZipFile("reports/site-a-p0-discovery-report.docx") as z:
    if not any(n.startswith("word/media/") and n.endswith(".png") for n in z.namelist()): sys.exit("SMOKE FAIL: mermaid PNG not embedded in docx")
for f in ("reports/site-a-p0-discovery-report.docx", "reports/defects/EX-001-mgmt-port-exposed.docx", "reports/plain-language-guide.html", "docs/SCOPE.docx", "reports/index.html"):
    if not (os.path.exists(f) and os.path.getsize(f) > 0): sys.exit(f"SMOKE FAIL: {f} missing")
for f in glob.glob("reports/**/*.html", recursive=True) + glob.glob("docs/*.html"):
    if "/assets/" in f.replace("\\", "/"): continue
    refs = K.local_refs(open(f, encoding="utf-8").read())
    if refs: sys.exit(f"SMOKE FAIL: {f} is not standalone: {refs[:3]}")
    if "mermaid.min.js" in open(f, encoding="utf-8").read(): sys.exit(f"SMOKE FAIL: {f} still loads mermaid.js")
with zipfile.ZipFile("reports/site-a-p0-discovery-report.docx") as z:
    doc = z.read("word/document.xml").decode("utf-8"); names = z.namelist()
    hdr = z.read("word/header1.xml").decode("utf-8") if "word/header1.xml" in names else ""
    ftr = z.read("word/footer1.xml").decode("utf-8") if "word/footer1.xml" in names else ""
for needle, msg in (("w:val=\"Kicker\"", "docx kicker"), ("w:val=\"ChipPrimary\"", "docx classification chip"),
                    ("PlainLanguageTitle", "docx plain-language box"), ("w:val=\"BadgePass\"", "docx PASS badge")):
    if needle not in doc: sys.exit(f"SMOKE FAIL: {msg} missing in docx")
if "Example Project" not in hdr or "{{" in hdr + ftr or "PAGE" not in ftr: sys.exit("SMOKE FAIL: docx header/footer not filled")
for f, needle, msg in checks:
    with open(f, encoding="utf-8") as fh: text = fh.read()
    if needle not in text: sys.exit(f"SMOKE FAIL: {msg} ({f!r} lacks {needle!r})")
print("markup assertions OK")
