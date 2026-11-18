#!/usr/bin/env python3
"""Shared helpers for the dt-report-kit scripts (publish.py, build_portal.py, plain_language.py)."""
import csv, fnmatch, glob, html, os, re, sys, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8", errors="replace")

T_LOGO = ('<svg viewBox="0 0 32 38" aria-hidden="true"><path d="M7.6 25.1H0v-7.6h7.6v7.6ZM0 0v12.9h2.3v-.4c0-6.1 3.4-9.9 '
          '9.9-9.9h.4V30c0 3.8-1.5 5.3-5.3 5.3H6.1V38h19.8v-2.7h-1.1c-3.8 0-5.3-1.5-5.3-5.3V2.7h.4c6.5 0 9.9 3.8 9.9 9.9v.4h2.3V0H0Zm24.3 '
          '25.1h7.6v-7.6h-7.6v7.6Z"/></svg>')

SECRET_RE = re.compile(r"(PSK\s*[:=]\s*\S+|BEGIN [A-Z ]*PRIVATE KEY|password\s*[:=]\s*\S+|Authorization: Bearer)", re.I)


def favicon_links(assetpath):
    """<link> tags for the T favicons shipped in <assets_dir>/brand/favicon/ (assetpath = relative path to assets_dir)."""
    b = f"{assetpath}/brand/favicon"
    return (f'<link rel="icon" href="{b}/T_favicon.ico" sizes="any">'
            f'<link rel="icon" type="image/png" sizes="192x192" href="{b}/T_favicon_192x192px.png">'
            f'<link rel="apple-touch-icon" sizes="180x180" href="{b}/T_favicon_180x180px.png">')


def cobrand_img(project, html_out):
    """Optional co-brand logo (publish.yaml → project.cobrand_logo, path relative to repo root) for footers."""
    logo = project.get("cobrand_logo")
    if not logo: return ""
    src = os.path.relpath(logo, os.path.dirname(html_out) or ".").replace("\\", "/")
    return f'<img class="scl-cobrand" src="{src}" alt="{esc(project.get("cobrand_alt", ""))}">'


# ---- standalone HTML: every asset inside the file, so a single .html can be mailed or copied anywhere ----
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
        ".svg": "image/svg+xml", ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff",
        ".vsdx": "application/vnd.ms-visio.drawing"}
FONT_FACES = {("400", "normal"), ("400", "italic"), ("500", "normal"), ("700", "normal"), ("800", "normal")}  # weights the CSS uses
LOCAL_REF_RE = re.compile(r'<(?:link|img|script|source|iframe|use|a\b[^>]*class="mermaid-visio")\b[^>]*?\s(?:src|href)="(?![a-z][a-z0-9+.-]*:|#)([^"]+)"', re.I)


def data_uri(path):
    import base64
    return f"data:{MIME.get(os.path.splitext(path)[1].lower(), 'application/octet-stream')};base64,{base64.b64encode(open(path, 'rb').read()).decode()}"


def _css_standalone(css, base_dir):
    def font_face(m):
        block = m.group(0)
        if "TeleNeo" not in block: return block
        w = re.search(r"font-weight:\s*(\d+)", block); st = re.search(r"font-style:\s*(\w+)", block)
        if (w.group(1) if w else "400", st.group(1) if st else "normal") not in FONT_FACES: return ""
        src = re.search(r"url\(['\"]?([^'\")]+\.woff2)['\"]?\)", block)
        if not src or not os.path.exists(os.path.join(base_dir, src.group(1))): return block
        return (f"@font-face{{font-family:'TeleNeoWeb';font-weight:{w.group(1) if w else '400'};font-style:{st.group(1) if st else 'normal'};"
                f"src:url({data_uri(os.path.join(base_dir, src.group(1)))}) format('woff2');font-display:swap}}")
    css = re.sub(r"@font-face\s*\{[^}]*\}", font_face, css)

    def url(m):
        ref = m.group(2)
        if re.match(r"^(data:|[a-z]+:|#)", ref): return m.group(0)
        p = os.path.join(base_dir, ref.split("?")[0].split("#")[0])
        return f"url({data_uri(p)})" if os.path.isfile(p) else m.group(0)
    return re.sub(r"url\((['\"]?)([^'\")]+)\1\)", url, css)


def make_standalone(html_path):
    """Inline stylesheets (fonts → data URIs, only the TeleNeo faces in use), images, favicons and scripts into the HTML;
    pre-rendered Mermaid SVGs become inline <svg> so they use the page's TeleNeo font. Hyperlinks (<a href>) stay links."""
    d = os.path.dirname(os.path.abspath(html_path)); text = read(html_path)
    local = lambda ref: os.path.join(d, ref.split("?")[0].split("#")[0])

    def stylesheet(m):
        p = local(m.group(1))
        return f"<style>\n{_css_standalone(read(p), os.path.dirname(p))}\n</style>" if os.path.isfile(p) else m.group(0)
    text = re.sub(r'<link\b[^>]*rel="stylesheet"[^>]*href="(?![a-z]+:)([^"]+)"[^>]*>', stylesheet, text)

    def mermaid(m):
        p = local(m.group(1))
        if not os.path.isfile(p): return m.group(0)
        return re.sub(r"^\s*<\?xml[^>]*>\s*", "", read(p))
    text = re.sub(r'<img\b[^>]*class="mermaid-static"[^>]*src="([^"]+\.svg)"[^>]*>', mermaid, text)

    def visio(m):                      # the editable Visio copy travels inside the page as a download link
        p = local(m.group(2))
        return f'{m.group(1)}href="{data_uri(p)}"' if os.path.isfile(p) else m.group(0)
    text = re.sub(r'(<a\b[^>]*class="mermaid-visio"[^>]*?\s)href="([^"]+\.vsdx)"', visio, text)

    def attr(m):
        p = local(m.group(3))
        return f'{m.group(1)}{m.group(2)}="{data_uri(p)}"' if os.path.isfile(p) else m.group(0)
    text = re.sub(r'(<(?:img|link)\b[^>]*?\s)(src|href)="(?![a-z][a-z0-9+.-]*:|#)([^"]+)"', attr, text)

    def script(m):
        p = local(m.group(1))
        return f"<script>\n{read(p)}\n</script>" if os.path.isfile(p) else m.group(0)
    text = re.sub(r'<script\b[^>]*src="(?![a-z]+:)([^"]+)"[^>]*>\s*</script>', script, text)
    write(html_path, text)


def local_refs(html_text):
    """Asset references (not hyperlinks) that still point outside the file — must be empty for a standalone HTML."""
    return LOCAL_REF_RE.findall(html_text)


def chdir_root():
    os.chdir(ROOT)


def load_yaml(path, default=None):
    if not os.path.exists(path):
        if default is not None: return default
        raise SystemExit(f"missing {path}")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def esc(s):
    return html.escape(str(s if s is not None else ""))


def rel(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def matches_any(path, patterns):
    p = rel(path)
    return any(fnmatch.fnmatch(p, pat) for pat in patterns or [])


def expand_globs(patterns, exclude=()):
    out = []
    for pat in patterns:
        out += [rel(p) for p in glob.glob(pat) if os.path.isfile(p)]
    return sorted(p for p in dict.fromkeys(out) if not matches_any(p, exclude))


def report_bases(cfg):
    """Report .md files (relative paths, without extension) governed by publish.yaml → reports."""
    rc = cfg["reports"]
    return [p[:-3] for p in expand_globs(rc["globs"], rc.get("exclude"))]


def base_key(cfg, base):
    """Key used in plain-language.yaml → entries: the defect ID if the path carries one, else the path under reports/."""
    pl = cfg.get("plain_language", {})
    if pl.get("defect_id"):
        m = re.search(pl["defect_id"], base)
        if m: return m.group(0)
    prefix = os.path.dirname(cfg["reports"]["globs"][0]).rstrip("/") + "/"
    return base[len(prefix):] if base.startswith(prefix) else base


def is_exempt(cfg, base):
    return matches_any(base + ".md", cfg.get("plain_language", {}).get("exempt"))


def kicker_for(cfg, path):
    for k in cfg.get("kickers") or []:
        if fnmatch.fnmatch(rel(path), k["match"]): return k["kicker"]
    return cfg.get("default_kicker", "Report")


def status_class(status_map, value):
    """Map a status word to a CSS class, tolerant of prefixes (e.g. 'Out-for-now (owner)')."""
    v = (value or "").strip()
    if v in status_map: return status_map[v]
    for k, c in status_map.items():
        if v.startswith(k): return c
    return "inconclusive"


def finding_class(value):
    c = (value or "").upper()
    if c.startswith("DEFECT"): return "fail"
    if "CANDIDATE" in c: return "partial"
    if "LESSON" in c: return "blocked"
    if "NOT-SUPPORTED" in c or "OUT" in c: return "ns"
    return "inconclusive"
