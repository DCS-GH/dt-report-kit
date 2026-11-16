#!/usr/bin/env python3
"""Plain-language layer (dt-report-kit): renders reports/plain-language.yaml and audits coverage.

  python3 scripts/plain_language.py audit               exit 1 if a report/defect/area lacks an entry (publish.py runs it)
  python3 scripts/plain_language.py callout <base>      Markdown callout for pandoc injection
  python3 scripts/plain_language.py guide               writes the guide .md configured in publish.yaml

The YAML is the single source of truth; nothing here invents text.
"""
import datetime, os, sys
import kitlib as K

K.chdir_root()
CFG = K.load_yaml("reports/publish.yaml")
PLC = CFG.get("plain_language", {})
PL = K.load_yaml(PLC.get("file", "reports/plain-language.yaml"))
for k in ("results", "levels", "glossary", "areas", "entries"): PL[k] = PL.get(k) or {}
GUIDE = PLC.get("guide")
GUIDE_BASE = GUIDE[:-3] if GUIDE else None


def entry_for(base):
    key = K.base_key(CFG, base)
    e = PL["entries"].get(key)
    if not isinstance(e, dict): e = None
    kind = "defect" if e and e.get("severity_plain") is not None else "report"
    return key, kind, e


def full_entries():
    return {k: e for k, e in PL["entries"].items() if isinstance(e, dict)}


def one_liners():
    return {k: e for k, e in PL["entries"].items() if isinstance(e, str)}


def audit():
    problems = 0
    bases = K.report_bases(CFG)
    for b in bases:
        if K.is_exempt(CFG, b) or b == GUIDE_BASE: continue
        key, _, e = entry_for(b)
        if not e: problems += 1; print(f"  !! no plain-language entry for {b} (key {key!r})")
        else:
            for k in ("what", "found", "why"):
                if not (e.get(k) or "").strip(): problems += 1; print(f"  !! {key}: empty '{k}'")
    keys = {K.base_key(CFG, b) for b in bases}
    for key, e in PL["entries"].items():
        if isinstance(e, dict) and key not in keys: problems += 1; print(f"  !! plain-language entry {key!r} has no report")
    ac = PLC.get("areas_col", "Area"); src = PLC.get("areas_source")
    if src and os.path.exists(src):
        rows = K.load_csv(src)
        if rows and ac in rows[0]:
            for a in sorted({r[ac] for r in rows if r.get(ac)}):
                if a not in PL["areas"]: problems += 1; print(f"  !! no plain-language area entry for {a!r}")
    print(f"plain-language audit: {problems} problem(s) · {len(full_entries())} entries, {len(one_liners())} one-liners, {len(PL['areas'])} areas, {len(PL['glossary'])} glossary terms")
    return problems


def callout(base):
    _, kind, e = entry_for(base)
    if not e or K.is_exempt(CFG, base) or base == GUIDE_BASE: return ""
    guide_link = ""
    if GUIDE_BASE:
        depth = base.count("/") - GUIDE_BASE.count("/")
        guide_link = "../" * max(depth, 0) + os.path.basename(GUIDE_BASE) + ".html"
    L = ["::: {.plain-language}", "**In plain terms**", ""]
    if e.get("title"):
        L.append(f"*{e['title']}*" + (f" — {e['severity_plain']}" if kind == "defect" and e.get("severity_plain") else ""))
    L += ["", f"**What we did:** {e['what']}", "", f"**What we found:** {e['found']}", "", f"**Why it matters:** {e['why']}", ""]
    tail = "*This box is the non-technical companion to the report below; the report is the evidence."
    if guide_link: tail += f" See the [plain-language guide]({guide_link}) for the glossary and all other summaries."
    L += [tail + "*", ":::", ""]
    return "\n".join(L)


def guide():
    if not GUIDE: return
    P = CFG["project"]; today = datetime.date.today().isoformat()
    L = ["---", 'title: "Plain-language guide — what this project tests and what it means"',
         f'subtitle: "{P["name"]} — {P.get("subtitle", "")} — the non-technical companion to the technical reports"',
         f"date: {today}", f'author: "{P["author"]}"', f'classification: "{P["classification"]}"', "---", "",
         "# Plain-language guide", "", (PL.get("intro") or "").strip(), ""]
    if PL.get("how_to_read"): L += ["## How to read a result", "", PL["how_to_read"].strip(), ""]
    if PL["results"]: L += ["| Result | Meaning |", "|---|---|"] + [f"| **{k}** | {v} |" for k, v in PL["results"].items()] + [""]
    if PL["levels"]: L += ["| Confidence level | Meaning |", "|---|---|"] + [f"| **{k}** | {v} |" for k, v in PL["levels"].items()] + [""]
    defects = {k: e for k, e in full_entries().items() if e.get("severity_plain") is not None}
    reports = {k: e for k, e in full_entries().items() if k not in defects}
    if defects:
        L += [f"## The {len(defects)} defect(s) we are reporting", ""]
        for k, e in defects.items():
            L += [f"### {k} — {e.get('title', '')}", "", f"**Severity in plain terms:** {e.get('severity_plain', '')}", "",
                  f"**What we did:** {e['what']}", "", f"**What we found:** {e['found']}", "", f"**Why it matters:** {e['why']}", ""]
    if PL["areas"]:
        L += ["## What each area covers", ""]
        for a, e in PL["areas"].items():
            L += [f"### {a}", "", f"**What:** {e['what']}", ""] + ([f"**Found:** {e['found']}", ""] if e.get("found") else []) + [f"**Why it matters:** {e['why']}", ""]
    if reports:
        L += ["## The reports, one by one", ""]
        for k, e in reports.items():
            L += [f"### {e.get('title') or k}", "", f"**What we did:** {e['what']}", "", f"**What we found:** {e['found']}", "", f"**Why it matters:** {e['why']}", "", f"Technical report: [{k}.html]({k}.html)", ""]
    if one_liners():
        L += ["## Smaller findings, one sentence each", "", "| ID | In plain terms |", "|---|---|"] + [f"| `{k}` | {v} |" for k, v in one_liners().items()] + [""]
    if PL["glossary"]: L += ["## Glossary", "", "| Term | Meaning |", "|---|---|"] + [f"| **{k}** | {v} |" for k, v in PL["glossary"].items()]
    L += ["", "---", "", f"*Maintained in `{PLC.get('file')}`; rendered by `scripts/plain_language.py`. The build fails if a report is added without its entry.*", ""]
    K.write(GUIDE, "\n".join(L))
    print(f"wrote {GUIDE}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "audit"
    if cmd == "audit": sys.exit(1 if audit() else 0)
    elif cmd == "callout": print(callout(sys.argv[2]))
    elif cmd == "guide": guide()
    else: sys.exit(f"unknown command {cmd}")
