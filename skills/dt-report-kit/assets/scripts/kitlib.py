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
