#!/usr/bin/env python3
"""Golden look check: the built smoke fixture (cwd) must match the reference look recorded in tests/golden/.

  python tests/golden.py            compare (exit 1 on drift)
  python tests/golden.py --update   record the current output as the new golden format (intentional design change only)

Recorded per artefact:
  report/portal HTML  ordered skeleton of tag.class landmarks (text, data and pandoc code-highlighting stripped)
  Word (.docx)        fonts, sizes, colours and weights of the pandoc styles that carry the look
Kit-owned files (CSS, template, Word reference, scripts) are pinned separately by assets/kit-manifest.json (dtkit.py verify).
"""
import json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

GOLDEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "golden")
HTML = {"report-skeleton.json": "reports/site-a-p0-discovery-report.html",
        "defect-skeleton.json": "reports/defects/EX-001-mgmt-port-exposed.html",
        "document-skeleton.json": "docs/SCOPE.html",
        "portal-skeleton.json": "reports/index.html"}
DOCX = {"docx-styles.json": "reports/site-a-p0-discovery-report.docx"}
STYLES = ["Normal", "Title", "Subtitle", "Author", "Date", "Heading1", "Heading2", "Heading3", "Heading4", "BodyText",
          "FirstParagraph", "Compact", "BlockText", "SourceCode", "VerbatimChar", "Hyperlink", "TOCHeading", "Table", "Caption",
          "Kicker", "DocMeta", "PlainLanguage", "PlainLanguageTitle", "PlainLanguageNote", "Chip", "ChipPrimary",
          "BadgePass", "BadgePartial", "BadgeFail", "BadgeBlocked", "BadgeInconclusive", "BadgeNs", "BadgeNotrun"]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def skeleton(path):
    t = open(path, encoding="utf-8").read()
    t = re.sub(r'<div class="sourceCode".*?</pre>\s*</div>', "", t, flags=re.S)      # pandoc highlighting varies by version
    # inlined diagrams vary by mermaid version (and icon nodes nest <svg>), so reduce each figure to its landmarks
    # (a walkthrough figure keeps its panel landmarks: the step list and controls are part of the look)
    t = re.sub(r'(<figure class="mermaid-figure[^"]*"[^>]*>)(?:<div class="wt-stage">)?.*?(?:</div>(<div class="wt-panel">.*?</div></div>))?(<a class="mermaid-visio"[^>]*>.*?</a>)?\s*</figure>',
               lambda m: m.group(1) + '<svg class="mermaid-inline"></svg>' + (m.group(2) or "") + (m.group(3) or "") + "</figure>", t, flags=re.S)
    t = re.sub(r'<script>\s*/\* dt-report-kit walkthrough player.*?</script>', '', t, flags=re.S)   # walkthrough.js is pinned by the kit manifest
    t = re.sub(r'<style>.*?</style>', '', t, flags=re.S)                         # inlined CSS is pinned by the kit manifest
    out = []
    for m in re.finditer(r'<([a-z0-9]+)\b[^>]*?\sclass=["\']([^"\']*)["\']', t):
        for c in m.group(2).split():
            k = f"{m.group(1)}.{c}"
            if k not in out: out.append(k)
    return out


def docx_styles(path):
    with zipfile.ZipFile(path) as z: root = ET.fromstring(z.read("word/styles.xml"))
    def rpr(el):
        r = el.find(f"{W}rPr") if el is not None else None
        if r is None: return {}
        d = {}
        f = r.find(f"{W}rFonts"); s = r.find(f"{W}sz"); c = r.find(f"{W}color")
        if f is not None and f.get(f"{W}ascii"): d["font"] = f.get(f"{W}ascii")
        if s is not None: d["size_pt"] = int(s.get(f"{W}val")) / 2
        if c is not None: d["color"] = c.get(f"{W}val").upper()
        sh = r.find(f"{W}shd")
        if sh is not None: d["fill"] = sh.get(f"{W}fill").upper()
        if r.find(f"{W}b") is not None: d["bold"] = r.find(f"{W}b").get(f"{W}val", "1") not in ("0", "false")
        return d
    out = {"_defaults": rpr(root.find(f"{W}docDefaults/{W}rPrDefault"))}
    for st in root.findall(f"{W}style"):
        sid = st.get(f"{W}styleId")
        if sid in STYLES:
            based = st.find(f"{W}basedOn")
            ppr = st.find(f"{W}pPr"); psh = ppr.find(f"{W}shd") if ppr is not None else None
            bdr = ppr.find(f"{W}pBdr") if ppr is not None else None
            extra = {"pFill": psh.get(f"{W}fill").upper()} if psh is not None else {}
            if bdr is not None: extra["borders"] = sorted(f"{c.tag.split('}')[1]}:{c.get(f'{W}color')}" for c in bdr)
            out[sid] = {**rpr(st), **extra, **({"basedOn": based.get(f"{W}val")} if based is not None else {})}
    with zipfile.ZipFile(path) as z:
        out["_parts"] = sorted(n for n in z.namelist() if re.match(r"word/(header|footer)\d+\.xml$", n))
    return out


def current():
    got = {name: skeleton(p) for name, p in HTML.items()}
    got.update({name: docx_styles(p) for name, p in DOCX.items()})
    return got


def main():
    got = current()
    if "--update" in sys.argv:
        os.makedirs(GOLDEN, exist_ok=True)
        for name, data in got.items():
            with open(os.path.join(GOLDEN, name), "w", encoding="utf-8", newline="\n") as f: json.dump(data, f, indent=1); f.write("\n")
        print(f"golden format recorded in {GOLDEN} ({len(got)} files)"); return 0
    bad = []
    for name, data in got.items():
        p = os.path.join(GOLDEN, name)
        if not os.path.exists(p): bad.append(f"{name}: no golden file (run tests/golden.py --update)"); continue
        want = json.load(open(p, encoding="utf-8"))
        if want == data: continue
        if isinstance(want, list):
            miss = [x for x in want if x not in data]; extra = [x for x in data if x not in want]
            bad.append(f"{name}: missing {miss or '-'}; unexpected {extra or '-'}" if miss or extra else f"{name}: landmark order changed")
        else:
            diff = {k: (want.get(k), data.get(k)) for k in set(want) | set(data) if want.get(k) != data.get(k)}
            bad.append(f"{name}: style drift {diff}")
    for b in bad: print(f"GOLDEN FAIL  {b}")
    if bad:
        print("If the design change is intentional: python tests/golden.py --update (in the fixture) and commit tests/golden/.")
        return 1
    print(f"golden look OK ({len(got)} artefacts)"); return 0


if __name__ == "__main__":
    sys.exit(main())
