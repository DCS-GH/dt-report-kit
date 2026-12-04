---
title: "Lorem web workload — how a request travels"
subtitle: "Step-by-step walkthrough of the Azure request path, revision 2026-01-18"
date: 2026-01-18
author: "Example Team"
classification: "Internal"
---

# Lorem web workload — how a request travels

**One page request · six hops · ~95 ms end to end.** Lorem ipsum dolor sit amet, consectetur adipiscing elit. This sample
shows the **walkthrough** option: the same Azure diagram as in the architecture document, with a step player beside it.
Press **Next** to follow one request from the browser to the database and back; **Replay** runs the current hop again;
**Play all** runs the whole path. The numbers are placeholder figures for the sample, not measurements.

## Request path, step by step

```mermaid
%% style: azure
%% curve: monotoneX
flowchart LR
  subgraph internet["Internet"]
    user([Users])
  end
  subgraph azure["Azure — West Europe"]
    fd@{ icon: "azure:front-door", label: "Front Door + WAF", pos: "b", h: 56 }
    subgraph vnet["vnet-lorem"]
      web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }
    end
    sql@{ icon: "azure:sql-database", label: "SQL Database", pos: "b", h: 56 }
    kv@{ icon: "azure:key-vaults", label: "Key Vault", pos: "b", h: 56 }
    mon@{ icon: "azure:monitor", label: "Azure Monitor", pos: "b", h: 48 }
  end
  user e1@-- "1" --> fd
  fd e2@-- "2" --> web
  web e3@-- "3" --> kv
  web e4@-- "4" --> sql
  web e5@-. "5" .-> mon
  class internet az-external
  class azure az-cloud
  class vnet az-vnet
  class e1,e2,e3,e4 link-azure
  class e5 link-grey
```

```walkthrough
- edge: e1
  title: The browser resolves the name and reaches **Front Door**
  text: DNS answers with the anycast address of the nearest Front Door edge. TLS terminates there; the WAF policy inspects
    the request before anything reaches Azure proper.
  figure: "~20 ms"
- edge: e2
  title: Front Door forwards to **App Service** over Private Link
  text: Only Front Door can reach the app; it has no public endpoint. The request carries the original client address in
    `X-Forwarded-For`.
  figure: "~8 ms"
- edge: e3
  title: The app fetches its secrets from **Key Vault**
  text: Connection strings and certificates are read once per instance and cached in memory, so this hop is skipped on a
    warm instance.
  figure: "cold start only"
- edge: e4
  title: One round trip to **SQL Database**
  text: The query runs over the private endpoint in `snet-private-endpoints`. Lorem ipsum dolor sit amet — a single
    indexed read for this page.
  figure: "p95 45 ms"
- edges: [e2, e1]
  title: The response travels back the same way
  text: App Service answers Front Door, Front Door answers the browser. Static assets come from the Front Door cache on
    later requests.
  figure: "~15 ms"
- edge: e5
  nodes: [mon]
  title: Telemetry leaves asynchronously
  text: Request and dependency traces go to Azure Monitor after the response is sent — off the critical path.
  figure: "0 ms user-visible"
```

## Reading the walkthrough

| Element | Meaning |
|---|---|
| Magenta arrow with a travelling dot | the hop described in the active step |
| Faded arrows | hops not involved in this step; earlier hops stay slightly marked |
| Lit node | the service receiving the request in this step |
| Pill under the step text | the figure for that hop — latency, count or condition |

In Word and in print the player is replaced by the static diagram followed by the numbered steps, so the document reads
the same without a browser.

## Where the time goes

| Hop | Figure | Share |
|---|---|---|
| Browser → Front Door | ~20 ms | 21 % |
| Front Door → App Service | ~8 ms | 8 % |
| App Service → Key Vault | cold start only | — |
| App Service → SQL Database | p95 45 ms | 47 % |
| Response path | ~15 ms | 16 % |
| Telemetry | 0 ms user-visible | — |

Result for the sample: [PASS]{.badge .pass} — the end-to-end budget of 120 ms holds; the database hop is the one to watch.
