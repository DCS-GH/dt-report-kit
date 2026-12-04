---
title: "Plain-language guide — what this project tests and what it means"
subtitle: "Lorem Ipsum Programme — Sample output of every artefact type — the non-technical companion to the technical reports"
date: 2026-12-04
author: "Example Team"
classification: "Internal"
---

# Plain-language guide

Lorem ipsum dolor sit amet, consectetur adipiscing elit. This sample programme shows every artefact the kit produces; the text is placeholder, the look is the golden format.

## How to read a result

Each test carries a result and a confidence level. The level matters as much as the result: "entered in the portal" only means the screen accepted the input; "configuration confirmed" means the setting is really there; "proven" means we measured it doing the right thing. Only the last level counts as a working feature.

| Result | Meaning |
|---|---|
| **PASS** | Worked as a customer would expect, and we have the recording to prove it. |
| **PASS-WITH-LIMITATION** | Works, but with a caveat a customer must be told about. |
| **FAIL** | Did not work, reproducibly. Leads to a defect record for the provider. |
| **BLOCKED** | Could not be run yet — something outside our control is missing. |
| **NOT-RUN** | Planned but not executed yet. |
| **NOT-APPLICABLE** | Does not apply to this site or build. |
| **INCONCLUSIVE** | Ran, but the outcome cannot be interpreted with confidence. |
| **DEFECT-CANDIDATE** | Looks like a provider bug; the minimal reproducible case is still being isolated. |
| **RETEST** | Scheduled to run again, typically after a provider fix. |

| Confidence level | Meaning |
|---|---|
| **UI** | Entered in the portal — the screen accepted the input. Proves nothing yet. |
| **CFG** | Configuration confirmed — the system's own state shows the setting is really there. |
| **DP** | Proven — we exercised it and measured that it behaved as configured. |

## The 1 defect(s) we are reporting

### EX-001 — Lorem ipsum does not dolor

**Severity in plain terms:** Blocks the main use case

**What we did:** We sent one ipsum request and watched the result.

**What we found:** The dolor step never happened.

**Why it matters:** Customers would lose sit amet without noticing.

## What each area covers

### Lorem

**What:** Lorem — lorem ipsum dolor sit amet.

**Found:** Consectetur adipiscing elit.

**Why it matters:** Sed do eiusmod tempor incididunt.

### Ipsum

**What:** Ipsum — lorem ipsum dolor sit amet.

**Found:** Consectetur adipiscing elit.

**Why it matters:** Sed do eiusmod tempor incididunt.

### Dolor

**What:** Dolor — lorem ipsum dolor sit amet.

**Found:** Consectetur adipiscing elit.

**Why it matters:** Sed do eiusmod tempor incididunt.

### Sit

**What:** Sit — lorem ipsum dolor sit amet.

**Found:** Consectetur adipiscing elit.

**Why it matters:** Sed do eiusmod tempor incididunt.

### Amet

**What:** Amet — lorem ipsum dolor sit amet.

**Found:** Consectetur adipiscing elit.

**Why it matters:** Sed do eiusmod tempor incididunt.

## The reports, one by one

### Second look at Site A

**What we did:** We exercised four lorem features the way a customer would.

**What we found:** Three work, one does not dolor.

**Why it matters:** The broken one blocks the main ipsum use case.

Technical report: [sample-report.html](sample-report.html)

### How the lorem web service will be built in the cloud

**What we did:** We drew the target picture of the web service in Microsoft's cloud, with every part named.

**What we found:** Everything the service needs stays on private connections; only the front door is reachable from the internet.

**Why it matters:** The picture is the agreement between us and the provider about what gets built, so there are no surprises later.

Technical report: [azure-architecture.html](azure-architecture.html)

### What happens when someone opens a page

**What we did:** We followed one page request from the browser through every cloud service it touches and back.

**What we found:** Six hops, about a tenth of a second in total; the database step takes almost half of it.

**Why it matters:** Knowing where the time goes tells us which part to improve first if the service feels slow.

Technical report: [request-walkthrough.html](request-walkthrough.html)

## Smaller findings, one sentence each

| ID | In plain terms |
|---|---|
| `F-01` | One extra lorem menu is visible that the product sheet does not list. |
| `F-02` | Ipsum logs are kept for seven days instead of thirty. |

## Glossary

| Term | Meaning |
|---|---|
| **Positive control** | A test we expect to succeed, run next to a test we expect to fail — so a failure cannot be blamed on a broken test setup. |
| **Evidence run** | The folder with every command, its exact time, output and result for one phase. Nothing in it is edited afterwards. |
| **Lorem ipsum** | Placeholder text used in this sample; replace with your own content. |

---

*Maintained in `reports/plain-language.yaml`; rendered by `scripts/plain_language.py`. The build fails if a report is added without its entry.*
