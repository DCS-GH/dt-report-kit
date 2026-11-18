---
title: "Diagram styles — dt, dt-colour, azure"
subtitle: "The same picture three ways, and what can be combined"
date: 2026-01-17
author: "Example Team"
classification: "Internal"
---

# Diagram styles

Every diagram is a ```` ```mermaid ```` fence. Three independent layers decide how it looks; the author picks each one
inside the fence, so one report may mix plain, coloured and Azure diagrams.

| Layer | What it controls | How to choose it |
|---|---|---|
| Preset | the defaults for every node, group, line and label | first fence line `%% style: dt`, `%% style: dt-colour` or `%% style: azure` (none = project default, normally `dt`) |
| Named classes | the colour of one node or group you point at | `class vnet az-vnet` · `sql:::fail` · `tier:::dt-blue` — names are fixed by the kit, never raw colours |
| Icons | the picture inside a node | `web@{ icon: "azure:app-services", label: "App Service" }` or `service web(azure:app-services)[App Service]` |
| Lines | shape and colour of the arrows | `%% curve: basis` (smooth) · `A e1@--> B` + `class e1 link-blue` |

## The same diagram in the three presets

Preset `dt` — nothing added, today's magenta:

```mermaid
flowchart LR
  user([Users]) --> lb[Load balancer]
  subgraph dc["Data centre"]
    lb --> app[App tier] --> db[(Database)]
  end
  app -. logs .-> mon[Monitoring]
```

Preset `dt-colour` — white nodes, tinted groups, magenta step labels:

```mermaid
%% style: dt-colour
flowchart LR
  user([Users]) -- "1" --> lb[Load balancer]
  subgraph dc["Data centre"]
    lb -- "2" --> app[App tier] -- "3" --> db[(Database)]
  end
  app -. logs .-> mon[Monitoring]
```

Preset `azure` — white canvas, Azure-blue group and box borders, dark-grey lines, blue numbered steps:

```mermaid
%% style: azure
flowchart LR
  user([Users]) -- "1" --> lb[Load balancer]
  subgraph dc["Data centre"]
    lb -- "2" --> app[App tier] -- "3" --> db[(Database)]
  end
  app -. logs .-> mon[Monitoring]
```

## Adding colour with named classes

`dt` plus one shaded group and one red node — "simple magenta with some shading":

```mermaid
flowchart LR
  A[Request] --> B[Validate] --> C[(Store)]
  subgraph dmz["DMZ"]
    B
  end
  class dmz dt-blue
  C:::fail
```

`dt-colour` plus zone colours and status — the preset exists for this:

```mermaid
%% style: dt-colour
flowchart TB
  subgraph onprem["On-premises"]
    fw[Firewall] --> core[Core switch]
  end
  subgraph dc["Telekom DC"]
    lb[Load balancer] --> app[App tier] --> db[(DB tier)]
  end
  core -- "VPN" --> lb
  class onprem dt-neutral
  class dc dt-teal
  app:::pass
  db:::partial
```

Telekom classes: `dt-group` (magenta tint) · `dt-neutral` (grey, dashed) · `dt-emphasis` (solid magenta) · `dt-blue` ·
`dt-teal` · `dt-green` · `dt-olive` · `dt-yellow` · `dt-orange` · `dt-red` · `dt-violet` · `dt-cyan` · `dt-brown`.
Status classes (same vocabulary as the portal badges): `pass` · `partial` · `fail` · `blocked` · `inconclusive` · `ns` · `notrun`.

```mermaid
%% style: dt-colour
flowchart LR
  a[dt-blue]:::dt-blue --- b[dt-teal]:::dt-teal --- c[dt-green]:::dt-green --- d[dt-olive]:::dt-olive --- e[dt-yellow]:::dt-yellow
  f[dt-orange]:::dt-orange --- g[dt-red]:::dt-red --- h[dt-violet]:::dt-violet --- i[dt-cyan]:::dt-cyan --- j[dt-brown]:::dt-brown
  k[pass]:::pass --- l[partial]:::partial --- m[fail]:::fail --- n[blocked]:::blocked --- o[inconclusive]:::inconclusive
  p[ns]:::ns --- q[notrun]:::notrun --- r[dt-group]:::dt-group --- s[dt-neutral]:::dt-neutral --- t[dt-emphasis]:::dt-emphasis
```

## Curved lines and coloured arrows

Lines are rounded-orthogonal by default. `%% curve: basis` (second line of the fence) makes them smooth curves — other
shapes: `monotoneX`, `natural`, `cardinal`, `step`, `linear`. Give an edge an id (`A e1@--> B`) and a `link-*` class to
colour line, arrowhead and label together: `link-magenta` `link-grey` `link-blue` `link-teal` `link-green` `link-orange`
`link-red` `link-violet`, status `link-pass` `link-partial` `link-fail` `link-blocked`, `link-azure`, `link-azure-security`,
and `link-bold` for a heavier line.

```mermaid
%% style: dt-colour
%% curve: basis
flowchart LR
  user([Users]) e1@-- "1" --> web[Web tier]
  web e2@-- "2" --> api[API tier]
  api e3@-- "3" --> db[(Database)]
  api e4@-. "audit" .-> log[(Audit log)]
  web e5@-- "cache miss" --> cache[(Cache)]
  class e1,e2,e3 link-magenta
  class e4 link-fail
  class e5 link-grey
```

The same idea on an Azure picture — request path in Azure blue, security traffic in red, telemetry grey:

```mermaid
%% style: azure
%% curve: monotoneX
flowchart LR
  user([Users]) e1@-- "1" --> fd@{ icon: "azure:front-door", label: "Front Door", pos: "b", h: 56 }
  fd e2@-- "2" --> web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }
  web e3@-- "3" --> sql@{ icon: "azure:sql-database", label: "SQL Database", pos: "b", h: 56 }
  web e4@-- "secrets" --> kv@{ icon: "azure:key-vaults", label: "Key Vault", pos: "b", h: 56 }
  web e5@-. "telemetry" .-> mon@{ icon: "azure:monitor", label: "Azure Monitor", pos: "b", h: 48 }
  class e1,e2,e3 link-azure
  class e4 link-azure-security
  class e5 link-grey
```

## Adding Azure icons

`azure` plus icons, Azure containers and one status accent — the Microsoft Learn look:

```mermaid
%% style: azure
flowchart LR
  user([Users]) -- "1" --> fd@{ icon: "azure:front-door", label: "Front Door", pos: "b", h: 56 }
  subgraph vnet["Virtual network"]
    subgraph app["snet-app"]
      web@{ icon: "azure:app-services", label: "App Service", pos: "b", h: 56 }
    end
    subgraph pe["snet-private-endpoints"]
      pesql@{ icon: "azure:private-endpoint", label: "Private endpoint", pos: "b", h: 48 }
    end
  end
  fd -- "2" --> web -- "3" --> pesql -- "4" --> sql@{ icon: "azure:sql-database", label: "SQL Database", pos: "b", h: 56 }
  web -. "logs" .-> mon@{ icon: "azure:monitor", label: "Azure Monitor", pos: "b", h: 48 }
  class vnet az-vnet
  class app,pe az-subnet
  sql:::fail
```

Azure classes: `az-cloud` (Azure boundary) · `az-region` (dotted) · `az-rg` (resource group, grey dashed) · `az-vnet`
(blue dashed) · `az-subnet` (blue solid) · `az-zone` (availability zone, dotted) · `az-onprem` (grey dashed) ·
`az-external` (internet / third party) · `az-service` (neutral card) · `az-security` · `az-highlight`.

Icons work in every preset — `dt` boxes with an icon inside:

```mermaid
flowchart LR
  vm@{ icon: "azure:vm", form: "rounded", label: "Jump host", pos: "b", h: 48 } --> kv@{ icon: "azure:key-vault", form: "rounded", label: "Key Vault", pos: "b", h: 48 }
```

`architecture-beta` (Mermaid's cloud diagram type, beta): preset and icons apply, named classes do not exist there. Edges
are straight lines between the ports you name (`web:R --> L:sql` = out of the right side of `web` into the left side of
`sql`), so name the ports that match the intended layout and pin positions with `align row …` / `align column …` whenever
an arrow comes out diagonal.

```mermaid
%% style: azure
architecture-beta
  group vnet(azure:vnet)[Virtual network]
  service web(azure:app-services)[App Service] in vnet
  service kv(azure:key-vaults)[Key Vault]
  service sql(azure:sql-database)[SQL Database]
  web:R --> L:sql
  web:B --> T:kv
  align row web sql
  align column web kv
```

## What goes together

| Combination | Works | Result |
|---|---|---|
| `dt` + nothing | yes | today's magenta diagram (default) |
| `dt` + `dt-*` / status classes | yes | magenta with a few shaded groups or a red/green node |
| `dt` + `azure:` icons | yes | magenta boxes with an official icon inside |
| `dt-colour` + `dt-*` / status classes | yes — the intended pair | zoned, tiered or status pictures in Telekom colours |
| `dt-colour` + `azure:` icons | yes | Azure services in a Telekom-coloured landscape (hybrid) |
| `azure` + `az-*` + `azure:` icons | yes — the intended triple | the Microsoft Learn look |
| `azure` + status classes | yes | flag a failed component in an otherwise blue diagram |
| `az-*` in a `dt*` diagram, `dt-*` in an `azure` diagram | allowed, discouraged | two palettes in one picture; pick one palette per diagram |
| any preset + `%% curve:` + `link-*` classes | yes | line shape and arrow colours are independent of the preset |
| two `%% style:` lines in one fence | no | one preset per fence; a report may mix presets across fences |
| classes in `architecture-beta` | no (upstream) | preset + icons only |
| raw colours (`style x fill:#…`, own `classDef`) | no (design rule) | use the named classes |

Rule of thumb: not a topology → `dt`. Zones, tiers or status → `dt-colour`. Azure workload → `azure` with icons.
