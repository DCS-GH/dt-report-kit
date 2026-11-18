#!/usr/bin/env python3
"""Build the Azure Iconify icon pack and its catalogue from the official SVGs in tools/icon-src/azure/ (stdlib only).

  python tools/build_icon_pack.py            write azure.json + references/azure-icons.md
  python tools/build_icon_pack.py --check    exit 1 if either output is stale

Output
  skills/dt-report-kit/assets/report-assets/diagram-icons/azure.json   Iconify JSON (prefix "azure"), kit-owned, copied
                                                                         into every project; mermaid-cli loads it with
                                                                         --iconPacksNamesAndUrls azure#file:///...
  skills/dt-report-kit/references/azure-icons.md                        catalogue: every icon name + aliases per category

Naming: `10021-icon-service-Virtual-Machine.svg` -> `virtual-machine` (lower-case, `(`/`)` dropped, `+` -> `plus`).
Identical SVG content shipped under several names/categories is one icon; the other names become aliases. Different
icons that share a slug keep the first (lowest Microsoft number) as the short name, the rest get `<slug>-<number>`.
Curated short aliases (`vm`, `aks`, `sql`, `keyvault`, ...) are added when their target exists.
"""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "icon-src", "azure")
PACK = os.path.join(ROOT, "skills", "dt-report-kit", "assets", "report-assets", "diagram-icons", "azure.json")
CATALOGUE = os.path.join(ROOT, "skills", "dt-report-kit", "references", "azure-icons.md")
FILE_RE = re.compile(r"^(\d+)\s*-icon-service-(.+)\.svg$")

# alias -> candidate targets (first existing wins); keep this list short and obvious
ALIASES = {
    "vm": ["virtual-machine"], "vmss": ["vm-scale-sets"], "aks": ["kubernetes-services"], "aci": ["container-instances"],
    "acr": ["container-registries"], "aca": ["container-apps-environments"], "app-service": ["app-services"],
    "webapp": ["app-services"], "functions": ["function-apps"], "function-app": ["function-apps"],
    "sql": ["sql-database"], "sql-db": ["sql-database"], "sql-mi": ["sql-managed-instance"], "cosmos": ["azure-cosmos-db"],
    "cosmos-db": ["azure-cosmos-db"], "postgres": ["azure-database-postgresql-server"], "mysql": ["azure-database-mysql-server"],
    "redis": ["cache-redis", "azure-managed-redis"], "storage": ["storage-accounts"], "storage-account": ["storage-accounts"],
    "blob": ["blob-block"], "files": ["azure-fileshares"], "keyvault": ["key-vaults"], "key-vault": ["key-vaults"],
    "vnet": ["virtual-networks"], "subnet": ["subnet"], "nsg": ["network-security-groups"], "appgw": ["application-gateways"],
    "app-gateway": ["application-gateways"], "waf": ["web-application-firewall-policies-waf"], "firewall": ["firewalls"],
    "azure-firewall": ["firewalls"], "front-door": ["front-door-and-cdn-profiles"], "frontdoor": ["front-door-and-cdn-profiles"],
    "cdn": ["cdn-profiles"], "lb": ["load-balancers"], "load-balancer": ["load-balancers"], "traffic-manager": ["traffic-manager-profiles"],
    "dns": ["dns-zones"], "private-dns": ["dns-private-resolver"], "private-endpoint": ["private-endpoints"], "pe": ["private-endpoints"],
    "private-link": ["private-link"], "vpn-gateway": ["virtual-network-gateways"], "vnet-gateway": ["virtual-network-gateways"],
    "expressroute": ["expressroute-circuits"], "er": ["expressroute-circuits"], "bastion": ["bastions"], "nat-gateway": ["nat"],
    "public-ip": ["public-ip-addresses"], "pip": ["public-ip-addresses"], "route-table": ["route-tables"], "udr": ["route-tables"],
    "vwan": ["virtual-wans"], "ddos": ["ddos-protection-plans"], "nic": ["network-interfaces"],
    "monitor": ["monitor"], "azure-monitor": ["monitor"], "log-analytics": ["log-analytics-workspaces"], "law": ["log-analytics-workspaces"],
    "app-insights": ["application-insights"], "appinsights": ["application-insights"], "alerts": ["alerts"], "workbooks": ["azure-workbooks", "workbooks"],
    "managed-identity": ["managed-identities", "entra-managed-identities"], "mi": ["managed-identities", "entra-managed-identities"],
    "service-bus": ["azure-service-bus"], "servicebus": ["azure-service-bus"], "event-hub": ["event-hubs"], "eventhub": ["event-hubs"],
    "event-grid": ["event-grid-topics"], "eventgrid": ["event-grid-topics"], "logic-app": ["logic-apps"], "apim": ["api-management-services"],
    "api-management": ["api-management-services"], "devops": ["azure-devops"], "azure-devops": ["azure-devops"],
    "defender": ["microsoft-defender-for-cloud"], "defender-for-cloud": ["microsoft-defender-for-cloud"], "sentinel": ["azure-sentinel"],
    "policy": ["policy"], "azure-policy": ["policy"], "rg": ["resource-groups"], "resource-group": ["resource-groups"],
    "subscription": ["subscriptions"], "management-group": ["management-groups"], "mg": ["management-groups"],
    "region": ["region-management"], "landing-zone": ["landing-zone"], "arc": ["azure-arc"], "azure-arc": ["azure-arc"],
    "backup": ["azure-backup-center", "backup-vault"], "recovery-vault": ["recovery-services-vaults"], "rsv": ["recovery-services-vaults"],
    "automation": ["automation-accounts"], "advisor": ["advisor"], "cost": ["cost-management-and-billing"], "cost-management": ["cost-management-and-billing"],
    "openai": ["azure-openai"], "azure-openai": ["azure-openai"], "foundry": ["ai-foundry"], "ai-foundry": ["ai-foundry"],
    "ml": ["azure-machine-learning", "machine-learning"], "machine-learning": ["azure-machine-learning", "machine-learning"],
    "ai-search": ["cognitive-search"], "search": ["cognitive-search"], "databricks": ["azure-databricks"], "synapse": ["azure-synapse-analytics"],
    "data-factory": ["data-factories"], "adf": ["data-factories"], "avd": ["azure-virtual-desktop"], "virtual-desktop": ["azure-virtual-desktop"],
    "static-web-app": ["static-apps"], "swa": ["static-apps"], "signalr": ["signalr"], "iot-hub": ["iot-hub"], "grafana": ["azure-managed-grafana"],
    "user": ["users"], "users": ["users"], "disk": ["disks"], "managed-disk": ["disks"], "availability-set": ["availability-sets"],
    "container-apps": ["container-apps-environments"], "spring-apps": ["azure-spring-apps"], "batch": ["batch-accounts"],
    "service-fabric": ["service-fabric-clusters"], "netapp": ["azure-netapp-files"], "data-lake": ["data-lake-storage-gen1"],
}


def slug(name):
    s = name.lower().replace("+", " plus ").replace("(", " ").replace(")", " ")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def read_icon(path):
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"<\?xml[^>]*>|<!--.*?-->|<title>.*?</title>", "", text, flags=re.S)
    m = re.search(r"<svg\b([^>]*)>(.*)</svg>", text, re.S)
    if not m: raise SystemExit(f"not an svg: {path}")
    attrs, body = m.group(1), m.group(2)
    vb = re.search(r'viewBox="([^"]+)"', attrs)
    if vb:
        _, _, w, h = [float(x) for x in vb.group(1).split()]
    else:
        w = float(re.search(r'width="([\d.]+)', attrs).group(1)); h = float(re.search(r'height="([\d.]+)', attrs).group(1))
    body = re.sub(r">\s+<", "><", body.strip())
    body = re.sub(r"\s+", " ", body)
    return body, (int(w) if w.is_integer() else w), (int(h) if h.is_integer() else h)


def collect():
    """[(number, slug, category, display name, path)] sorted by Microsoft number, then category."""
    items = []
    for cat in sorted(os.listdir(SRC)):
        d = os.path.join(SRC, cat)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            m = FILE_RE.match(f)
            if not m: continue
            items.append((m.group(1), slug(m.group(2)), cat, m.group(2).strip().replace("-", " "), os.path.join(d, f)))
    items.sort(key=lambda t: (int(t[0]), t[2], t[1]))
    return items


def build():
    icons, aliases, by_hash, used = {}, {}, {}, set()
    catalogue = {}        # category -> [(name, display, [aliases])]
    for number, s, cat, display, path in collect():
        body, w, h = read_icon(path)
        key = hashlib.sha1(body.encode("utf-8")).hexdigest()
        if key in by_hash:                                   # same picture under another name/category
            canon = by_hash[key]
            if s != canon and s not in icons and s not in aliases: aliases[s] = {"parent": canon}
            icons[canon]["_cats"].add(cat)
            continue
        name = s
        if name in icons or name in aliases: name = f"{s}-{number}"
        if name in icons: raise SystemExit(f"duplicate icon name {name}")
        by_hash[key] = name
        icons[name] = {"body": body, "_w": w, "_h": h, "_cats": {cat}, "_display": display, "_file": os.path.relpath(path, HERE).replace(os.sep, "/")}
    for alias, targets in sorted(ALIASES.items()):
        if alias in icons: continue
        target = next((t for t in targets if t in icons), None)
        if target is None:
            print(f"  alias {alias}: none of {targets} exists — skipped", file=sys.stderr); continue
        aliases[alias] = {"parent": target}
    pack = {"prefix": "azure", "info": {"name": "Azure architecture icons", "author": {"name": "Microsoft"}, "license": {"title": "Microsoft icon terms (see tools/icon-src/azure/README.md)"},
                                        "version": "V25", "samples": ["virtual-machine", "app-services", "sql-database"], "height": 18},
            "width": 18, "height": 18, "icons": {}, "aliases": dict(sorted(aliases.items()))}
    for name in sorted(icons):
        ic = {"body": icons[name]["body"]}
        if icons[name]["_w"] != 18: ic["width"] = icons[name]["_w"]
        if icons[name]["_h"] != 18: ic["height"] = icons[name]["_h"]
        pack["icons"][name] = ic
    back = {}
    for a, t in aliases.items(): back.setdefault(t["parent"], []).append(a)
    for name, ic in icons.items():
        for cat in ic["_cats"]:
            catalogue.setdefault(cat, []).append((name, ic["_display"], tuple(sorted(back.get(name, [])))))
    return pack, catalogue, len(icons), len(aliases)


def render_catalogue(catalogue, n_icons, n_aliases):
    out = ["# Azure icon catalogue (`azure:<name>`)", "",
           f"Generated by `tools/build_icon_pack.py` from the official Azure architecture icons (V25): {n_icons} icons, {n_aliases} aliases. ",
           "Use a name or alias in a Mermaid fence: flowchart `web@{ icon: \"azure:app-services\", label: \"App Service\", pos: \"b\", h: 56 }` or ",
           "`architecture-beta` `service web(azure:app-services)[App Service]`. Icons are embedded unchanged (Microsoft terms: no cropping, ",
           "recolouring or reuse for your own product); write the product name next to the icon. The build fails on unknown names.", "",
           "| Alias | Icon |", "|---|---|"]
    alias_rows = sorted((a, t["parent"]) for a, t in PACK_ALIASES.items() if a in ALIASES)
    out += [f"| `{a}` | `{t}` |" for a, t in alias_rows]
    out.append("")
    for cat in sorted(catalogue):
        rows = sorted(set(catalogue[cat]))
        out += [f"## {cat} ({len(rows)})", "", "| Name | Microsoft label | Other names |", "|---|---|---|"]
        out += [f"| `{n}` | {d} | {', '.join(f'`{a}`' for a in al) if al else ''} |" for n, d, al in rows]
        out.append("")
    return "\n".join(out)


PACK_ALIASES = {}


def main(argv):
    global PACK_ALIASES
    pack, catalogue, n_icons, n_aliases = build()
    PACK_ALIASES = pack["aliases"]
    pack_text = json.dumps(pack, separators=(",", ":"), ensure_ascii=False) + "\n"
    cat_text = render_catalogue(catalogue, n_icons, n_aliases)
    if argv[:1] == ["--check"]:
        stale = [p for p, t in ((PACK, pack_text), (CATALOGUE, cat_text))
                 if not os.path.exists(p) or open(p, encoding="utf-8").read().replace("\r\n", "\n") != t]
        if stale:
            for p in stale: print(f"stale: {os.path.relpath(p, ROOT)} — run python tools/build_icon_pack.py")
            return 1
        print(f"icon pack up to date ({n_icons} icons, {n_aliases} aliases)"); return 0
    os.makedirs(os.path.dirname(PACK), exist_ok=True)
    with open(PACK, "w", encoding="utf-8", newline="\n") as f: f.write(pack_text)
    with open(CATALOGUE, "w", encoding="utf-8", newline="\n") as f: f.write(cat_text)
    print(f"wrote {os.path.relpath(PACK, ROOT)} ({os.path.getsize(PACK) // 1024} KB, {n_icons} icons, {n_aliases} aliases) and {os.path.relpath(CATALOGUE, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
