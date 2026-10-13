#!/usr/bin/env python3
"""Assert the key markup of a built smoke fixture (cwd = fixture root). Exit 1 with the first failing assertion."""
import os, sys

checks = [
    ("reports/site-a-p0-discovery-report.html", 'class="plain-language"', "callout not injected"),
    ("reports/site-a-p0-discovery-report.html", 'rel="icon" href="assets/brand/favicon/T_favicon.ico"', "favicon link in report"),
    ("reports/site-a-p0-discovery-report.html", 'class="scl-cobrand" src="assets/brand/dcs/DCS-logo-horizontal-RGB-invert.png"', "co-brand logo in report footer"),
    ("reports/defects/EX-001-mgmt-port-exposed.html", 'scl-kicker">Defect record', "defect kicker"),
    ("reports/defects/EX-001-mgmt-port-exposed.html", 'href="../assets/scale/dist/scale-components.css"', "asset path from defects/"),
    ("reports/defects/EX-001-mgmt-port-exposed.html", 'src="../assets/brand/dcs/', "co-brand path from defects/"),
    ("docs/SCOPE.html", 'href="../reports/assets/scale-report.css"', "asset path from docs/"),
    ("docs/SCOPE.html", 'scl-kicker">Project document', "doc kicker"),
    ("reports/index.html", 'class="kpi fail"', "KPI tiles"),
    ("reports/index.html", "details class='plain'", "plain panel on card"),
    ("reports/index.html", "EX-001-mgmt-port-exposed.docx", "Word link on defect card"),
    ("reports/index.html", 'id="mx0"', "explorer"),
    ("reports/index.html", "3<span> / 4</span>", "computed evidenced/total"),
    ("reports/index.html", "pl-inline'>The product shows one more menu", "finding one-liner"),
    ("reports/index.html", 'rel="icon" href="assets/brand/favicon/T_favicon.ico"', "favicon link in portal"),
    ("reports/index.html", 'class="scl-cobrand"', "co-brand logo in portal footer"),
    ("reports/index.html", "Phase 0 executed at Site A", "timeline item"),
    ("reports/site-a-p0-discovery-report.html", '<pre class="mermaid">flowchart LR', "mermaid fence → live pre.mermaid"),
    ("reports/site-a-p0-discovery-report.html", '<noscript><img class="mermaid-static" src="assets/mermaid-out/', "mermaid noscript SVG fallback"),
    ("reports/site-a-p0-discovery-report.html", 'src="assets/mermaid/mermaid.min.js"', "vendored mermaid.js"),
]
import glob, zipfile
if not glob.glob("reports/assets/mermaid-out/*.png"): sys.exit("SMOKE FAIL: no PNG rendered by render_mermaid.py")
with zipfile.ZipFile("reports/site-a-p0-discovery-report.docx") as z:
    if not any(n.startswith("word/media/") and n.endswith(".png") for n in z.namelist()): sys.exit("SMOKE FAIL: mermaid PNG not embedded in docx")
for f in ("reports/site-a-p0-discovery-report.docx", "reports/defects/EX-001-mgmt-port-exposed.docx", "reports/plain-language-guide.html", "docs/SCOPE.docx", "reports/index.html"):
    if not (os.path.exists(f) and os.path.getsize(f) > 0): sys.exit(f"SMOKE FAIL: {f} missing")
for f, needle, msg in checks:
    with open(f, encoding="utf-8") as fh: text = fh.read()
    if needle not in text: sys.exit(f"SMOKE FAIL: {msg} ({f!r} lacks {needle!r})")
print("markup assertions OK")
