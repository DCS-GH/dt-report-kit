---
title: "Lorem web workload — Azure target architecture"
subtitle: "Baseline App Service landing, revision 2026-01-17"
date: 2026-01-17
author: "Example Team"
classification: "Internal"
---

# Lorem web workload — Azure target architecture

**One region · zone-redundant App Service · private endpoints only.** Lorem ipsum dolor sit amet, consectetur adipiscing
elit. This sample report shows the `azure` diagram style with the official Azure icons; the content is placeholder.

## Scope and conventions

Context → container → component: this page is the container view. Solid arrows are synchronous request paths, dotted
arrows are telemetry. Numbers on the arrows are the request steps described under the diagram. Icons are the official
Azure architecture icons; dashed blue boxes are virtual networks, solid blue boxes are subnets, grey dashed boxes are
outside Azure.

## Request path

```mermaid
%% style: azure
flowchart LR
  subgraph internet["Internet"]
    user([Users])
  end
  subgraph azure["Azure — West Europe"]
    fd@{ icon: "azure:front-door", label: "Front Door + WAF", pos: "b", h: 56 }
    subgraph vnet["vnet-lorem 10.10.0.0/16"]
      direction LR
      subgraph snapp["snet-app"]
        web@{ icon: "azure:app-services", label: "App Service (zone redundant)", pos: "b", h: 56 }
      end
      subgraph snpe["snet-private-endpoints"]
        pesql@{ icon: "azure:private-endpoint", label: "PE · SQL", pos: "b", h: 44 }
        pekv@{ icon: "azure:private-endpoint", label: "PE · Key Vault", pos: "b", h: 44 }
        pest@{ icon: "azure:private-endpoint", label: "PE · Storage", pos: "b", h: 44 }
      end
    end
    sql@{ icon: "azure:sql-database", label: "SQL Database", pos: "b", h: 56 }
    kv@{ icon: "azure:key-vaults", label: "Key Vault", pos: "b", h: 56 }
    st@{ icon: "azure:storage-accounts", label: "Storage account", pos: "b", h: 56 }
    mon@{ icon: "azure:monitor", label: "Azure Monitor", pos: "b", h: 48 }
  end
  user -- "1" --> fd -- "2" --> web
  web -- "3" --> pesql --> sql
  web -- "4" --> pekv --> kv
  web -- "5" --> pest --> st
  web -. "logs & metrics" .-> mon
  class internet az-external
  class azure az-cloud
  class vnet az-vnet
  class snapp,snpe az-subnet
```

1. Users reach the public endpoint on Front Door; the WAF policy filters the request.
2. Front Door forwards to App Service over Private Link; the app has no public endpoint.
3. The app reads and writes SQL Database through a private endpoint in `snet-private-endpoints`.
4. Secrets and certificates come from Key Vault, again over a private endpoint.
5. Static content and uploads live in the storage account, private endpoint only.

## Platform view (architecture diagram)

The same topology as a Mermaid `architecture-beta` diagram — groups carry an icon, and `align row` / `align column` pin
the services so every edge runs straight between the ports named in the source:

```mermaid
%% style: azure
architecture-beta
  group cloud(azure:region-management)[Azure West Europe]
  group vnet(azure:vnet)[vnet lorem] in cloud
  service fd(azure:front-door)[Front Door] in cloud
  service web(azure:app-services)[App Service] in vnet
  service pe(azure:private-endpoint)[Private endpoints] in vnet
  service sql(azure:sql-database)[SQL Database] in cloud
  service kv(azure:key-vaults)[Key Vault] in cloud
  service st(azure:storage-accounts)[Storage] in cloud
  service mon(azure:monitor)[Monitor] in cloud
  fd:R --> L:web
  web:R --> L:pe
  pe:R --> L:sql
  pe:B --> T:kv
  pe:T --> B:st
  web:B --> T:mon
  align row fd web pe sql
  align column st pe kv
  align column web mon
```

## Hybrid connectivity

Where the picture is mostly Telekom infrastructure with a few Azure services, the `dt-colour` preset with Azure icons
keeps the Telekom palette and still shows the official service icons:

```mermaid
%% style: dt-colour
%% curve: basis
flowchart LR
  subgraph dc["Telekom DC — Frankfurt"]
    fw[Firewall cluster] --> core[Core switches] --> er[ExpressRoute edge]
  end
  subgraph azure["Azure — West Europe"]
    ergw@{ icon: "azure:expressroute", label: "ExpressRoute circuit", pos: "b", h: 48 }
    gw@{ icon: "azure:vpn-gateway", label: "VNet gateway", pos: "b", h: 48 }
    hub@{ icon: "azure:vnet", label: "hub-vnet", pos: "b", h: 48 }
  end
  er e1@-- "private peering" --> ergw --> gw --> hub
  class dc dt-teal
  class azure dt-blue
  class e1 link-magenta
  fw:::pass
  er:::partial
```

## Status by component

| Component | Decision | Result |
|---|---|---|
| Front Door + WAF | Approved | [PASS]{.badge .pass} |
| App Service zone redundancy | Approved | [PASS]{.badge .pass} |
| Private endpoints for SQL, Key Vault, Storage | Approved | [PASS]{.badge .pass} |
| ExpressRoute private peering | Capacity to be confirmed | [PASS-WITH-LIMITATION]{.badge .partial} |

Legend: solid arrow = synchronous call · dotted arrow = telemetry · dashed blue = virtual network · solid blue = subnet ·
grey dashed = outside Azure.
