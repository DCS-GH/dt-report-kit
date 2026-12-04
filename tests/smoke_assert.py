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
    ("reports/site-a-p0-discovery-report.html", "Gradient id=\"IconifyId", "Azure icon embedded in the azure-style diagram"),
    ("reports/site-a-p0-discovery-report.html", ".az-vnet&gt;*{fill:rgb(229, 241, 251)!important;stroke:rgb(0, 120, 212)!important", "az-vnet class injected (Azure palette)"),
    ("reports/site-a-p0-discovery-report.html", ".fail&gt;*{fill:rgb(250, 210, 207)!important;stroke:rgb(232, 32, 16)!important", "fail status class injected"),
    ("reports/site-a-p0-discovery-report.html", ".dt-blue&gt;*{fill:rgb(211, 215, 249)!important;stroke:rgb(19, 38, 207)!important", "dt-blue class injected (Telekom palette)"),
    ("reports/site-a-p0-discovery-report.html", ".link-fail&gt;*{stroke:rgb(232, 32, 16)!important", "link-fail edge class injected"),
    ("reports/site-a-p0-discovery-report.html", "border:1px solid rgb(0, 120, 212)", "azure preset CSS (numbered-step pills) embedded"),
    ("reports/site-a-p0-discovery-report.html", 'class="mermaid-visio" href="data:application/vnd.ms-visio.drawing;base64,', "Visio drawing inlined as a download"),
    ("reports/site-a-p0-discovery-report.html", '<figure class="mermaid-figure walkthrough" data-mermaid=', "walkthrough figure"),
    ("reports/site-a-p0-discovery-report.html", '<li class="wt-step" data-edges="e1" data-nodes=""><div class="wt-title">Firewall forwards to the <strong>core</strong></div>', "walkthrough step with inline markdown"),
    ("reports/site-a-p0-discovery-report.html", '<li class="wt-step" data-edges="" data-nodes="core">', "walkthrough node step"),
    ("reports/site-a-p0-discovery-report.html", '<div class="wt-figure">1 hop</div>', "walkthrough figure pill"),
    ("reports/site-a-p0-discovery-report.html", 'class="wt-btn primary wt-next"', "walkthrough controls"),
    ("reports/site-a-p0-discovery-report.html", "dt-report-kit walkthrough player", "walkthrough.js inlined"),
    ("reports/site-a-p0-discovery-report.html", ".wt-packet { fill: var(--telekom-color-primary-standard)", "walkthrough CSS inlined"),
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
# the plain `dt` fence must not pick up any preset CSS or class injection (default look unchanged)
svgs = {h: open(f"reports/assets/mermaid-out/{h}.svg", encoding="utf-8").read()
        for h in re.findall(r'data-mermaid="([0-9a-f]{16})"', open("reports/site-a-p0-discovery-report.html", encoding="utf-8").read())}
plain = [s for s in svgs.values() if "Scan WAN" in s]
if len(plain) != 1 or ".az-" in plain[0] or ".dt-" in plain[0] or "border-radius:999px" in plain[0] or "rgb(0, 120, 212)" in plain[0]:
    sys.exit("SMOKE FAIL: the plain dt diagram was changed by presets/classes")
# every diagram has a Visio twin: a valid OPC package whose page carries the node text, the Azure icon paths and glue
for h, svg in svgs.items():
    p = f"reports/assets/mermaid-out/{h}.vsdx"
    if not os.path.exists(p): sys.exit(f"SMOKE FAIL: {p} not written by render_mermaid.py")
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        for part in ("[Content_Types].xml", "visio/document.xml", "visio/windows.xml", "visio/pages/pages.xml", "visio/pages/page1.xml"):
            if part not in names: sys.exit(f"SMOKE FAIL: {p} lacks {part}")
        page = z.read("visio/pages/page1.xml").decode("utf-8")
    if "Scan WAN" in svg and ("<Text>Scan WAN</Text>" not in page or "<Connect " not in page or 'F="PAR(PNT(Sheet.' not in page or '<Section N="Connection">' not in page):
        sys.exit(f"SMOKE FAIL: {p} lacks the node text or glued connectors")
    if "Jump host" in svg and ('Type="Group"' not in page or "<Text>Jump host</Text>" not in page or 'FillForegndTrans' not in page and 'LineTo' not in page):
        sys.exit(f"SMOKE FAIL: {p} lacks the icon group")
    if "Firewall" in svg and ("<Connect " not in page or 'N="LineColor" V="#e82010"' not in page):
        sys.exit(f"SMOKE FAIL: {p} — user-id edge (e1@) not glued or not coloured")
# render_mermaid.py --check must reject an unknown preset and an unknown icon without needing mmdc
import subprocess
bad = "reports/bad-diagram.md"
with open(bad, "w", encoding="utf-8") as fh:
    fh.write('---\ntitle: "x"\ndate: 2026-01-15\nauthor: "a"\nclassification: "Internal"\n---\n\n# x\n\n```mermaid\n%% style: nope\n%% curve: wiggly\nflowchart LR\n  a@{ icon: "azure:does-not-exist", label: "x" } --> b\n```\n')
r = subprocess.run([sys.executable, "scripts/render_mermaid.py", "--check"], capture_output=True, text=True)
os.remove(bad)
if r.returncode == 0 or "unknown diagram style 'nope'" not in r.stdout or "unknown curve 'wiggly'" not in r.stdout or "unknown icon 'azure:does-not-exist'" not in r.stdout:
    sys.exit(f"SMOKE FAIL: render_mermaid.py --check did not flag unknown style/icon:\n{r.stdout}{r.stderr}")
# … and a walkthrough that names an unknown edge/node, lacks a title, or does not follow a mermaid fence
with open(bad, "w", encoding="utf-8") as fh:
    fh.write('---\ntitle: "x"\ndate: 2026-01-15\nauthor: "a"\nclassification: "Internal"\n---\n\n# x\n\n```mermaid\nflowchart LR\n  a e1@--> b\n```\n\n'
             '```walkthrough\n- edge: e9\n  title: t\n- node: zz\n  title: t\n- edge: e1\n```\n\ntext\n\n```walkthrough\n- edge: e1\n  title: orphan\n```\n')
r = subprocess.run([sys.executable, "scripts/render_mermaid.py", "--check"], capture_output=True, text=True)
os.remove(bad)
for needle in ("edge 'e9' is not declared", "node 'zz' is not in the diagram", "step 3 has no title", "must directly follow a ```mermaid fence"):
    if r.returncode == 0 or needle not in r.stdout: sys.exit(f"SMOKE FAIL: render_mermaid.py --check did not flag the broken walkthrough ({needle}):\n{r.stdout}{r.stderr}")
# Word: the walkthrough steps follow the PNG as a numbered list
if "Firewall forwards to the" not in doc or "Core switches answer" not in doc or "(1 hop)" not in doc: sys.exit("SMOKE FAIL: walkthrough steps missing in docx")
print("markup assertions OK")
