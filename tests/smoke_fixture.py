#!/usr/bin/env python3
"""Scaffold a throw-away project with `dtkit.py init` (ADOPTING.md path A) into <out-dir>, plus generic
fixture data (CSV, docs, one report, one defect). Used by smoke-test.sh / smoke-test.ps1.
  python tests/smoke_fixture.py <out-dir> [--scale <existing reports/assets/scale>]
"""
import os, shutil, stat, subprocess, sys, time
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(os.path.dirname(HERE), "skills", "dt-report-kit", "assets")
out = os.path.abspath(sys.argv[1])
scale = os.path.abspath(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else None


def _unlock(fn, path, _exc):
    os.chmod(path, stat.S_IWRITE)   # synced folders can flag directories read-only
    fn(path)


def rmtree(path):
    for attempt in range(5):
        try: shutil.rmtree(path, onexc=_unlock) if sys.version_info >= (3, 12) else shutil.rmtree(path, onerror=lambda f, p, e: _unlock(f, p, e)); return
        except PermissionError:
            if attempt == 4: raise
            time.sleep(1)


if os.path.isdir(out): rmtree(out)
os.makedirs(out)
if subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "dtkit.py"), "init", out]).returncode: sys.exit("dtkit init failed")
os.chdir(out)
for d in ("reports/defects", "docs", "tests", "evidence/SITE-A/2026-01-15T07-00Z-p0"): os.makedirs(d, exist_ok=True)
if scale: shutil.copytree(scale, "reports/assets/scale")


def w(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)


w("tests/test-cases.csv", """ID,Site,Phase,Area,Title,RequirementID,Priority,Level,Result,PassCriteria,ActualResult,EvidenceRun,DefectID,Disruptive
T-P0-001,SITE-A,P0,Discovery,Inventory the delivered product,REQ-01,P0,UI,PASS,All bundle items visible,All visible,evidence/SITE-A/2026-01-15T07-00Z-p0,,no
T-P0-002,SITE-A,P0,Discovery,External exposure scan,REQ-02,P0,DP,FAIL,No unexpected open ports,Port 8443 open,evidence/SITE-A/2026-01-15T07-00Z-p0,EX-001,no
T-D-001,SITE-A,P3,Firewall,Block rule drops traffic,REQ-03,P0,DP,NOT-RUN,0 of 20 packets pass,,,,yes
T-D-001,SITE-B,P3,Firewall,Block rule drops traffic,REQ-03,P0,DP,BLOCKED,0 of 20 packets pass,No client node yet,,,yes
""")
w("docs/TRACEABILITY.csv", """RequirementID,Requirement,ProjectState,ApprovalState,Priority,TestCaseIDs,Result
REQ-01,Bundle contents visible,In,Unconfirmed,P0,T-P0-001,PASS
REQ-02,No unexpected exposure,In,Unconfirmed,P0,T-P0-002,FAIL
REQ-03,Firewall blocks as configured,In,Unconfirmed,P0,T-D-001,NOT-RUN
""")
w("docs/SCOPE.md", "# Scope Baseline\n\nRequirements table lives in TRACEABILITY.csv.\n\n| ID | State |\n|---|---|\n| REQ-01 | In |\n")
w("docs/ENVIRONMENT.md", "# Environment Register\n\nTwo sites.\n")
w("docs/TESTPLAN.md", "# Test Plan\n\nPhases 0 to 6.\n")
w("reports/site-a-p0-discovery-report.md", """---
title: "SITE-A — Phase 0 discovery report"
subtitle: "run 2026-01-15T07-00Z-p0"
date: 2026-01-15
author: "<Your Name>"
classification: "Internal — Example Org"
---

# SITE-A — Phase 0 discovery

**2 tests · 1 PASS · 1 FAIL.** One unexpected exposure found.

## Results

| ID | Test | Level | Result |
|---|---|---|---|
| T-P0-001 | Inventory | UI | [PASS]{.badge .pass} |
| T-P0-002 | Exposure scan | DP | FAIL |

> **Portal:** see `reports/index.html`.

```bash
nmap -Pn SITE-A-WAN-1
```

## Test flow

```mermaid
flowchart LR
  A[Scan WAN] --> B{Port open?}
  B -- yes --> C[Defect EX-001]
  B -- no --> D[PASS]
```

## Target picture

```mermaid
%% style: azure
flowchart LR
  subgraph vnet["vnet-site-a"]
    vm@{ icon: "azure:vm", label: "Jump host", pos: "b", h: 48 }
  end
  vm -- "1" --> kv@{ icon: "azure:key-vaults", label: "Key Vault", pos: "b", h: 48 }
  class vnet az-vnet
  kv:::fail
```

## Zones

```mermaid
%% style: dt-colour
%% curve: basis
flowchart LR
  subgraph dmz["DMZ"]
    fw[Firewall]
  end
  fw e1@-- "1" --> core[Core]
  class dmz dt-blue
  class e1 link-fail
  core:::pass
```

```walkthrough
- edge: e1
  title: Firewall forwards to the **core**
  text: The allow rule matches; the packet leaves the DMZ.
  figure: "1 hop"
- node: core
  title: Core switches answer
  text: Reply path is symmetric.
```
""")
w("reports/defects/EX-001-mgmt-port-exposed.md", """---
title: "EX-001 — Management port reachable from the internet"
subtitle: "Severity: High · Status: Open"
date: 2026-01-15
author: "<Your Name>"
classification: "Internal — Example Org"
---

# EX-001 — Management port reachable from the internet

## Reproducer

1. Scan the WAN address from outside.
""")

pl = yaml.safe_load(open("reports/plain-language.yaml", encoding="utf-8"))
pl["areas"]["Firewall"] = {"what": "Allowed traffic passes, blocked traffic fails.", "found": "", "why": "Security and reachability."}
pl["entries"] = {
    "site-a-p0-discovery-report": {"title": "First look at the product at Site A", "what": "We opened the product as a new customer would.", "found": "One management port is reachable from the internet.", "why": "An unexpected open port is an exposure."},
    "EX-001": {"title": "A management door is open to the internet", "severity_plain": "Blocks the main use case", "what": "We scanned the public address from outside.", "found": "A management port answered.", "why": "Anyone on the internet can knock on it."},
    "F-01": "The product shows one more menu than the product sheet lists."}
yaml.safe_dump(pl, open("reports/plain-language.yaml", "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)

pt = yaml.safe_load(open("reports/portal.yaml", encoding="utf-8"))
for s in pt["sections"]:
    if s.get("id") == "phases": s["items"] = [{"tag": "Phase 0", "title": "Site A discovery", "date": "2026-01-15", "stat": "2 tests", "summary": "Inventory and exposure scan.", "report": "site-a-p0-discovery-report"}]
    if s.get("id") == "defects": s["items"] = [{"id": "EX-001", "title": "Management port reachable from the internet", "severity": "High", "area": "Exposure", "report": "defects/EX-001-mgmt-port-exposed", "summary": "Port 8443 answers from outside."}]
    if s.get("id") == "findings": s["items"] = [{"ID": "F-01", "Class": "OBSERVED", "Area": "UI", "Summary": "Extra menu present", "Source": "Phase 0"}]
    if s.get("id") == "timeline": s["items"] = [{"date": "2026-01-15", "text": "Phase 0 executed at Site A"}]
yaml.safe_dump(pt, open("reports/portal.yaml", "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)

c = yaml.safe_load(open("reports/publish.yaml", encoding="utf-8"))
c["project"]["cobrand_logo"] = "reports/assets/brand/dcs/DCS-logo-horizontal-RGB-invert.png"; c["project"]["cobrand_alt"] = "DCS"
c.setdefault("mermaid", {})["visio"] = True
yaml.safe_dump(c, open("reports/publish.yaml", "w", encoding="utf-8"), allow_unicode=True, sort_keys=False, width=200)
print(f"fixture ready in {os.getcwd()}")
