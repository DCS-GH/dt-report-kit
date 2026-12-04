#!/usr/bin/env python3
"""Pre-render every ```mermaid fence in the configured reports/documents to SVG + PNG with mermaid-cli (mmdc).
Output: <assets_dir>/mermaid-out/<sha1-of-source>.svg|.png — content-addressed, so unchanged diagrams are never
re-rendered and stale files can be pruned. The pandoc filter (scripts/filters/mermaid.lua) looks images up by the
same hash: HTML gets the SVG inlined (no JavaScript), DOCX gets the PNG.

Look of a diagram (all kit-owned, see references/design-system.md "Diagram palette"):
  preset   `%% style: dt | dt-colour | azure` on the first fence line, else publish.yaml → mermaid.style, else `dt`.
           <assets_dir>/mermaid-styles.json holds the presets (theme variables + CSS merged over mermaid-config.json).
  classes  `class x az-vnet` / `x:::fail` — the named classDefs from mermaid-styles.json are injected when a fence uses them;
           edges too: `A e1@--> B` + `class e1 link-blue` colours line, arrowhead and label.
  curve    `%% curve: basis | monotoneX | natural | step | linear | …` (flowchart line shape), else publish.yaml → mermaid.curve,
           else Mermaid's default rounded orthogonal lines.
  icons    `azure:<name>` (flowchart icon nodes, architecture-beta services) from <assets_dir>/diagram-icons/*.json,
           passed to mmdc as local Iconify packs (--iconPacksNamesAndUrls, mermaid-cli ≥ 11.10) only when referenced.
When any of these files (or publish.yaml → mermaid.css) changes, every diagram is re-rendered (mermaid-out/.theme).
Visio: with publish.yaml → mermaid.visio: true every diagram also gets <hash>.vsdx (scripts/svg2vsdx.py, from the SVG,
no extra tool); the HTML figure carries it as an "Open in Visio" download for manual touch-ups. mermaid-out/.visio records
the converter version so a converter upgrade regenerates the .vsdx files without re-running mmdc.
Walkthrough: a ```walkthrough fence directly after a flowchart fence (YAML list of steps: edge/edges, node/nodes, title, text,
figure) turns the HTML figure into a step player (filters/mermaid.lua + walkthrough.js). Checked here: it follows a flowchart,
the YAML is a list of maps, every step has a title, every edge id is declared in the diagram (`A e1@--> B`) and every node id
exists. Nothing is rendered for it — the diagram hash stays the hash of the mermaid fence alone.
Usage:
  python3 scripts/render_mermaid.py            render missing images (+ .vsdx), prune orphans
  python3 scripts/render_mermaid.py --check    exit 1 if any fence lacks a rendered image (or .vsdx when enabled), names an
                                               unknown preset or an unknown icon or a broken walkthrough (no mmdc needed)
Env: MMDC (command, default "mmdc"; e.g. "npx -y @mermaid-js/mermaid-cli"), PUPPETEER_CACHE_DIR passthrough,
     MMDC_NO_SANDBOX=1 (launch headless Chromium with --no-sandbox; CI runners only).
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile
import kitlib as K

K.chdir_root()
CFG = K.load_yaml("reports/publish.yaml")
MCFG = CFG.get("mermaid") or {}
ASSETS = CFG["reports"].get("assets_dir", "reports/assets")
OUT = os.path.join(ASSETS, "mermaid-out")
FENCE = re.compile(r"^```\s*mermaid[^\n]*\n(.*?)^```\s*$", re.M | re.S)
WALK_FENCE = re.compile(r"^```\s*walkthrough\b([^\n]*)\n(.*?)^```\s*$", re.M | re.S)
WALK_AFTER = re.compile(r"^```\s*mermaid[^\n]*\n(.*?)^```[ \t]*\n\s*^```\s*walkthrough\b[^\n]*\n(.*?)^```\s*$", re.M | re.S)
FLOWCHART = re.compile(r"^\s*(flowchart|graph)\b", re.M)
WALK_MODES = ("manual", "autoplay")
STYLE_LINE = re.compile(r"^\s*%%\s*style\s*:\s*([A-Za-z0-9_-]+)\s*$", re.M)
CURVE_LINE = re.compile(r"^\s*%%\s*curve\s*:\s*([A-Za-z]+)\s*$", re.M)
CURVES = ("basis", "bumpX", "bumpY", "cardinal", "catmullRom", "linear", "monotoneX", "monotoneY", "natural", "step", "stepAfter", "stepBefore")
MMDC = os.environ.get("MMDC", "mmdc").split()
PNG_SCALE = str(MCFG.get("png_scale", 2))
THEME_CSS = MCFG.get("css")                                   # optional project CSS appended to the preset CSS
THEME_CFG = os.path.join(ASSETS, "mermaid-config.json")
STYLES = os.path.join(ASSETS, "mermaid-styles.json")
ICON_DIR = os.path.join(ASSETS, "diagram-icons")
DEFAULT_STYLE = str(MCFG.get("style", "dt"))
DEFAULT_CURVE = MCFG.get("curve")                             # None = Mermaid's default (rounded orthogonal lines)
CLASS_DIAGRAMS = re.compile(r"^\s*(flowchart|graph|stateDiagram(?:-v2)?)\b", re.M)
STAMP = os.path.join(OUT, ".theme")
VISIO = bool(MCFG.get("visio", False))
VISIO_STAMP = os.path.join(OUT, ".visio")


def load_json(p): return json.loads(K.read(p)) if os.path.exists(p) else {}


STYLE_DEF = load_json(STYLES)
PRESETS = STYLE_DEF.get("presets") or {"dt": {}}
CLASSES = STYLE_DEF.get("classes") or {}


def icon_packs():
    """{prefix: (path, {icon names + aliases})} from <assets_dir>/diagram-icons/*.json and publish.yaml → mermaid.icon_packs."""
    paths = sorted(os.path.join(ICON_DIR, f) for f in os.listdir(ICON_DIR)) if os.path.isdir(ICON_DIR) else []
    paths += [p for p in (MCFG.get("icon_packs") or []) if os.path.exists(p)]
    packs = {}
    for p in paths:
        if not p.endswith(".json"): continue
        d = load_json(p)
        if isinstance(d, dict) and d.get("prefix"):
            packs[d["prefix"]] = (p, set(d.get("icons") or {}) | set(d.get("aliases") or {}))
    return packs


PACKS = icon_packs()
ICON_REF = re.compile(r"\b(" + "|".join(re.escape(p) for p in PACKS) + r"):([A-Za-z0-9_-]+)") if PACKS else None


def theme_id():
    h = hashlib.sha1()
    for f in [THEME_CFG, STYLES, THEME_CSS] + [p for p, _ in PACKS.values()]:
        if f and os.path.exists(f): h.update(K.read(f).replace("\r\n", "\n").encode("utf-8"))
    return h.hexdigest()[:16]


def sources():
    files = [b + ".md" for b in K.report_bases(CFG)] + [d["path"] for d in CFG.get("documents") or []]
    for f in files:
        if os.path.exists(f):
            for m in FENCE.finditer(K.read(f).replace("\r\n", "\n")):
                yield f, m.group(1).strip() + "\n"


def digest(src):
    return hashlib.sha1(src.encode("utf-8")).hexdigest()[:16]


def style_of(src):
    m = STYLE_LINE.search("\n".join(src.split("\n")[:3]))      # first lines only, so a comment further down is just a comment
    return m.group(1) if m else DEFAULT_STYLE


def curve_of(src):
    m = CURVE_LINE.search("\n".join(src.split("\n")[:3]))
    return m.group(1) if m else DEFAULT_CURVE


def icons_in(src):
    return {f"{m.group(1)}:{m.group(2)}" for m in ICON_REF.finditer(src)} if ICON_REF else set()


def problems(src):
    """Human-readable issues that make this fence unrenderable (checked without mmdc)."""
    out = []
    st = style_of(src)
    if st not in PRESETS: out.append(f"unknown diagram style '{st}' — use one of: {', '.join(PRESETS)}")
    cv = curve_of(src)
    if cv and cv not in CURVES: out.append(f"unknown curve '{cv}' — use one of: {', '.join(CURVES)}")
    for ref in sorted(icons_in(src)):
        prefix, name = ref.split(":", 1)
        if name not in PACKS[prefix][1]: out.append(f"unknown icon '{ref}' — see references/azure-icons.md in the dt-report-kit skill")
    return out


def walkthrough_problems():
    """Issues in ```walkthrough fences (step player): orphan fence, bad YAML, unknown edge/node ids, non-flowchart diagram."""
    out = []
    files = [b + ".md" for b in K.report_bases(CFG)] + [d["path"] for d in CFG.get("documents") or []]
    for f in files:
        if not os.path.exists(f): continue
        text = K.read(f).replace("\r\n", "\n")
        paired = {m.start(2) for m in WALK_AFTER.finditer(text)}
        for m in WALK_FENCE.finditer(text):
            if m.start(2) not in paired:
                out.append(f"{f}: ```walkthrough fence must directly follow a ```mermaid fence"); continue
            for c in re.findall(r"\.([\w-]+)", m.group(1)):
                if c not in ("walkthrough",) + WALK_MODES: out.append(f"{f}: unknown walkthrough option '.{c}' — use .autoplay or .manual")
        for m in WALK_AFTER.finditer(text):
            diagram, steps_src = m.group(1), m.group(2)
            code = "\n".join(l for l in diagram.split("\n") if not l.strip().startswith("%%"))
            if not FLOWCHART.search(code):
                out.append(f"{f}: walkthrough needs a flowchart/graph diagram (edge ids like `A e1@--> B`)"); continue
            try: steps = K.yaml.safe_load(steps_src)
            except Exception as e: out.append(f"{f}: walkthrough YAML does not parse ({str(e).splitlines()[0]})"); continue
            if isinstance(steps, dict):
                mode = steps.get("mode")
                if mode is not None and str(mode) not in WALK_MODES: out.append(f"{f}: unknown walkthrough mode '{mode}' — use autoplay or manual")
                steps = steps.get("steps")
            if not isinstance(steps, list) or not steps or not all(isinstance(s, dict) for s in steps):
                out.append(f"{f}: walkthrough must be a YAML list of steps (- edge: e1 / title: … / text: …), or mode: + steps:"); continue
            edge_ids = set(re.findall(r"(?:^|\s)([A-Za-z_][\w-]*)@(?=\s*[-=.<ox])", code))
            for n, s in enumerate(steps, 1):
                if not s.get("title"): out.append(f"{f}: walkthrough step {n} has no title")
                for key, ids in (("edge", s.get("edge")), ("edges", s.get("edges"))):
                    for e in ([ids] if isinstance(ids, str) else ids or []):
                        for e1 in str(e).replace(",", " ").split():
                            if e1 not in edge_ids: out.append(f"{f}: walkthrough step {n} — edge '{e1}' is not declared in the diagram (write `A {e1}@--> B`)")
                for key, ids in (("node", s.get("node")), ("nodes", s.get("nodes"))):
                    for nd in ([ids] if isinstance(ids, str) else ids or []):
                        for n1 in str(nd).replace(",", " ").split():
                            if not re.search(rf"(?<![\w-]){re.escape(n1)}(?![\w-])", code): out.append(f"{f}: walkthrough step {n} — node '{n1}' is not in the diagram")
                if not (s.get("edge") or s.get("edges") or s.get("node") or s.get("nodes")):
                    out.append(f"{f}: walkthrough step {n} highlights nothing — give it an edge or a node")
    return out


def used_classes(src):
    if not CLASS_DIAGRAMS.search(src): return []
    return [c for c in CLASSES if re.search(rf"(:::|\bclass\b[^\n]*[\s,]){re.escape(c)}(?=$|[\s,;])", src, re.M)]


def prepare(src):
    """Source as given to mmdc: the fence plus the kit classDefs it uses (comments and hashes stay source-based)."""
    cls = used_classes(src)
    return src + "".join(f"classDef {c} {CLASSES[c]}\n" for c in cls)


def merged_config(style, tmp, curve=None):
    base = load_json(THEME_CFG); preset = PRESETS.get(style) or {}
    cfg = dict(base); cfg["themeVariables"] = {**(base.get("themeVariables") or {}), **(preset.get("themeVariables") or {})}
    if curve: cfg["flowchart"] = {**(cfg.get("flowchart") or {}), "curve": curve}
    css = list(preset.get("css") or [])
    if THEME_CSS and os.path.exists(THEME_CSS): css.append(K.read(THEME_CSS))
    if css: cfg["themeCSS"] = "\n".join(css)
    p = os.path.join(tmp, "config.json"); K.write(p, json.dumps(cfg)); return p


def render(src, h):
    tmp = tempfile.mkdtemp(prefix="dtkit-mmd-")
    try:
        inp = os.path.join(tmp, "d.mmd"); K.write(inp, prepare(src))
        extra = ["-c", merged_config(style_of(src), tmp, curve_of(src))]
        prefixes = {ref.split(":", 1)[0] for ref in icons_in(src)}
        for prefix in sorted(prefixes):
            extra += ["--iconPacksNamesAndUrls", f"{prefix}#{pathlib.Path(PACKS[prefix][0]).resolve().as_uri()}"]
        if os.environ.get("MMDC_NO_SANDBOX"):  # CI containers / Ubuntu 23.10+ runners without unprivileged user namespaces
            pcfg = os.path.join(tmp, "puppeteer.json"); K.write(pcfg, '{"args": ["--no-sandbox", "--disable-setuid-sandbox"]}')
            extra += ["-p", pcfg]
        for ext, args in ((".svg", []), (".png", ["-s", PNG_SCALE])):
            out = os.path.join(OUT, h + ext)
            r = subprocess.run([*MMDC, "-q", "-b", "transparent", "-I", f"mmd-{h}", "-i", inp, "-o", out, *args, *extra],
                               shell=(os.name == "nt"), capture_output=True, text=True)
            if r.returncode or not os.path.exists(out):
                err = "\n".join(l for l in (r.stderr or r.stdout).splitlines() if not l.strip().startswith("at "))[:800]
                hint = ("\nicon packs need mermaid-cli >= 11.10 (npm i -g @mermaid-js/mermaid-cli@latest)" if prefixes and "iconPacksNamesAndUrls" in err else "")
                raise SystemExit(f"mmdc failed for diagram {h}{ext}:\n{err}{hint}\n--- source ---\n{src}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def visio_version():
    import svg2vsdx
    return svg2vsdx.VERSION


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    wanted, bad = {}, []
    for f, src in sources():
        wanted.setdefault(digest(src), (f, src))
        bad += [f"{f}: {p}" for p in problems(src)]
    bad += walkthrough_problems()
    stale_theme = bool(wanted) and (K.read(STAMP).strip() if os.path.exists(STAMP) else "") != theme_id()
    missing = [h for h in wanted if stale_theme or not (os.path.exists(os.path.join(OUT, h + ".svg")) and os.path.exists(os.path.join(OUT, h + ".png")))]
    stale_visio = VISIO and bool(wanted) and (K.read(VISIO_STAMP).strip() if os.path.exists(VISIO_STAMP) else "") != visio_version()
    need_vsdx = [h for h in wanted if VISIO and (stale_visio or h in missing or not os.path.exists(os.path.join(OUT, h + ".vsdx")))]
    if argv[:1] == ["--check"]:
        for b in bad: print(f"  !! {b}")
        if stale_theme: print("  !! mermaid theme changed since the diagrams were rendered — run the build")
        else:
            for h in missing: print(f"  !! mermaid diagram not rendered: {wanted[h][0]} ({h}) — run scripts/render_mermaid.py")
        if stale_visio: print("  !! Visio converter changed since the .vsdx files were written — run the build")
        else:
            for h in need_vsdx:
                if h not in missing: print(f"  !! Visio drawing missing: {wanted[h][0]} ({h}.vsdx) — run scripts/render_mermaid.py")
        print(f"mermaid: {len(wanted)} diagram(s), {len(missing)} missing, {len(need_vsdx)} .vsdx missing, {len(bad)} problem(s)")
        sys.exit(1 if missing or need_vsdx or bad else 0)
    if bad: raise SystemExit("\n".join(bad))
    if missing and not shutil.which(MMDC[0]):
        raise SystemExit(f"{MMDC[0]} not found — install @mermaid-js/mermaid-cli (npm i -g) or set MMDC")
    for h in missing:
        render(wanted[h][1], h); print(f"rendered mermaid {h} ({wanted[h][0]}, style {style_of(wanted[h][1])})")
    if wanted: K.write(STAMP, theme_id() + "\n")
    if need_vsdx:
        import svg2vsdx
        for h in need_vsdx:
            n, c = svg2vsdx.convert(os.path.join(OUT, h + ".svg"), os.path.join(OUT, h + ".vsdx"), title=f"{wanted[h][0]} — diagram {h}")
            print(f"visio {h}.vsdx ({n} shapes, {c} glue points)")
    if VISIO and wanted: K.write(VISIO_STAMP, visio_version() + "\n")
    for fn in os.listdir(OUT):
        if (fn.rsplit(".", 1)[0] not in wanted and fn.endswith((".svg", ".png", ".vsdx"))) or (fn.endswith(".vsdx") and not VISIO) or (fn == ".visio" and not VISIO):
            os.remove(os.path.join(OUT, fn)); print(f"pruned {fn}")
    print(f"mermaid: {len(wanted)} diagram(s), {len(missing)} rendered" + (f", {len(need_vsdx)} Visio drawing(s) written" if VISIO else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
