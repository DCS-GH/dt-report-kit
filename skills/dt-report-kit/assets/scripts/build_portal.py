#!/usr/bin/env python3
"""Build the single-page portal (dt-report-kit) in the Telekom Scale look & feel from reports/portal.yaml.
Sections are declared in YAML (types: kpis, breakdown, cards, table, explorer, facts, timeline, list, links, html,
plain_language, glossary); every number is computed from the CSV `sources`. Run by publish.py; standalone:
  python3 scripts/build_portal.py
"""
import collections, datetime, json, os, re
import kitlib as K

K.chdir_root()
CFG = K.load_yaml("reports/publish.yaml")
PC = CFG.get("portal", {})
PT = K.load_yaml(PC.get("config", "reports/portal.yaml"))
PL = K.load_yaml(CFG.get("plain_language", {}).get("file", "reports/plain-language.yaml"), default={})
for k in ("results", "levels", "glossary", "areas", "entries"): PL[k] = PL.get(k) or {}
OUT = PC.get("output", "reports/index.html")
OUT_DIR = os.path.dirname(OUT)
ASSETS = CFG["reports"].get("assets_dir", "reports/assets")
CSS = K.read(os.path.join(ASSETS, "portal.css"))
TODAY = datetime.date.today().isoformat()
HERO = PT.get("hero", {})
STATUS = PT.get("status") or {}
ORDER = list(STATUS)
SECTIONS = [s for s in PT.get("sections", []) if "id" in s]
esc = K.esc


def assetpath(target):
    return os.path.relpath(target, OUT_DIR or ".").replace("\\", "/")


# ---- sources -----------------------------------------------------------------------------------------------------
SRC = {}
for name, s in (PT.get("sources") or {}).items():
    rows = K.load_csv(s["file"]) if os.path.exists(s["file"]) else []
    col, nr = s.get("status_col"), s.get("not_run", "NOT-RUN")
    if col:
        for r in rows: r[col] = (r.get(col) or nr).strip() or nr
    SRC[name] = {"rows": rows, "col": col, "not_run": nr}
PRIMARY = next(iter(SRC), None)


def counter(rows, col):
    return collections.Counter(r[col] for r in rows) if col else collections.Counter()


def evidenced(c, nr):
    return sum(c.values()) - c.get(nr, 0)


def src_stats(name):
    s = SRC[name]; c = counter(s["rows"], s["col"]); n = len(s["rows"]); e = evidenced(c, s["not_run"])
    return {"rows": s["rows"], "counter": c, "total": n, "evidenced": e, "pct": (100 * e // n) if n else 0, "not_run": s["not_run"], "col": s["col"]}


def section_by(sid=None, stype=None):
    for s in SECTIONS:
        if (sid and s["id"] == sid) or (stype and s["type"] == stype): return s
    return {}


def fill(text):
    """Placeholders: {total} {evidenced} {pct} {today} {n:<source>} {sections:<type>} {items:<section-id>}."""
    if not text: return ""
    st = src_stats(PRIMARY) if PRIMARY else {"total": 0, "evidenced": 0, "pct": 0}
    def rep(m):
        k = m.group(1)
        if k in ("total", "evidenced", "pct"): return str(st[k])
        if k == "today": return TODAY
        if k.startswith("n:"): return str(len(SRC.get(k[2:], {}).get("rows", [])))
        if k.startswith("sections:"): return str(len(section_by(stype=k[9:]).get("items") or []))
        if k.startswith("items:"): return str(len(section_by(sid=k[6:]).get("items") or []))
        return m.group(0)
    return re.sub(r"\{([a-z_:\-0-9]+)\}", rep, text)


# ---- atoms -------------------------------------------------------------------------------------------------------
def cls(v): return K.status_class(STATUS, v)
def badge(v, c=None): return f'<span class="badge {c or cls(v)}">{esc(v)}</span>'
def exists_rel(base_ext): return os.path.exists(os.path.join(OUT_DIR, base_ext))


def links(base):
    return " ".join(f'<a class="lnk" href="{esc(base)}.{ext}">{label}</a>' for ext, label in (("html", "HTML"), ("docx", "Word"), ("md", "Markdown")) if exists_rel(f"{base}.{ext}"))


def bar(c, n):
    if not n: return '<div class="bar"></div>'
    keys = ORDER + [k for k in c if k not in ORDER]
    return '<div class="bar">' + "".join(f'<span class="seg {cls(k)}" style="width:{100*c.get(k,0)/n:.2f}%" title="{esc(k)}: {c.get(k,0)}"></span>' for k in keys if c.get(k)) + "</div>"


def plain_panel(key):
    e = PL["entries"].get(key) if key else None
    if not e: return ""
    t = f"<div class='pl-title'>{esc(e.get('title'))}</div>" if e.get("title") else ""
    sev = f"<div class='pl-sev'>{esc(e['severity_plain'])}</div>" if e.get("severity_plain") else ""
    return f"<details class='plain'><summary>In plain terms</summary>{t}{sev}<p><b>What we did:</b> {esc(e['what'])}</p><p><b>What we found:</b> {esc(e['found'])}</p><p><b>Why it matters:</b> {esc(e['why'])}</p></details>"


def plain_inline(key):
    e = PL["entries"].get(key)
    return f"<div class='pl-inline'>{esc(e)}</div>" if isinstance(e, str) else ""


def area_inline(value):
    e = PL["areas"].get(value)
    return f"<div class='pl-inline'>{esc(e['what'])} <i>{esc(e.get('found',''))}</i></div>" if e else ""


def note(s): return f'<p class="note">{fill(s)}</p>' if s else ""
def empty(s): return f'<p class="note">{esc(s)}</p>' if s else ""


# ---- section renderers ---------------------------------------------------------------------------------------------
def r_kpis(s):
    st = src_stats(s.get("source", PRIMARY)); figs = []
    for f in s.get("figures") or []:
        m = f.get("measure", "total")
        if m == "evidenced_of_total": num = f'{st["evidenced"]}<span> / {st["total"]}</span>'
        elif m == "items": num = str(len(section_by(sid=f.get("section")).get("items") or []))
        elif m == "total": num = str(src_stats(f["source"])["total"] if f.get("source") else st["total"])
        elif m == "evidenced": num = str(src_stats(f["source"])["evidenced"] if f.get("source") else st["evidenced"])
        elif m.startswith("count:"):  # count:<source>:<col>:<prefix1|prefix2>
            _, sname, col, pref = m.split(":", 3); num = str(sum(1 for r in src_stats(sname)["rows"] if (r.get(col) or "").startswith(tuple(pref.split("|")))))
        else: num = "?"
        figs.append(f'<div><div class="big">{num}</div><div class="note">{fill(f.get("label",""))}</div></div>')
    kp = "".join(f'<div class="kpi {cls(k)}"><div class="n">{st["counter"].get(k,0)}</div><div class="l">{esc(k)}</div></div>' for k in ORDER if st["counter"].get(k))
    return f'<div style="display:flex;gap:2.5rem;flex-wrap:wrap;align-items:flex-end">{"".join(figs)}</div><div class="kpis">{kp}</div>{bar(st["counter"], st["total"])}{note(s.get("note"))}'


def r_breakdown(s):
    st = src_stats(s.get("source", PRIMARY)); by = s["by"]; labels = s.get("labels") or {}
    groups = collections.OrderedDict()
    for r in st["rows"]: groups.setdefault(r.get(by, ""), []).append(r)
    if s.get("render", "table") == "cards":
        cards = "".join(f'''<div class="card"><div class="card-head"><span class="tag">{esc(g)}</span><span class="date">{esc(labels.get(g,""))}</span></div>
  <h3>{evidenced(counter(rs, st["col"]), st["not_run"])} of {len(rs)} evidenced</h3>{bar(counter(rs, st["col"]), len(rs))}
  <p>{" · ".join(f"{k} {counter(rs, st['col']).get(k,0)}" for k in ORDER[:4] + [st["not_run"]] if k in STATUS)}</p></div>''' for g, rs in groups.items())
        return f'<div class="cards">{cards}</div>'
    show = [k for k in ORDER if any(counter(rs, st["col"]).get(k) for rs in groups.values()) and k != st["not_run"]][:4]
    head = f'<th>{esc(by)}</th><th>Rows</th><th>Evidenced</th>' + "".join(f"<th>{esc(k)}</th>" for k in show) + "<th>Distribution</th>"
    body = ""
    for g, rs in groups.items():
        c = counter(rs, st["col"]); pl = area_inline(g) if s.get("plain_areas") else ""
        body += f'<tr><td><b>{esc(g)}</b>{pl}</td><td class="num">{len(rs)}</td><td class="num">{evidenced(c, st["not_run"])}</td>' + "".join(f'<td class="num">{c.get(k,0)}</td>' for k in show) + f'<td>{bar(c, len(rs))}</td></tr>'
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>{note(s.get("note"))}'


def r_cards(s):
    items = s.get("items") or []
    if not items: out = empty(s.get("empty"))
    else:
        defect = s.get("defect")
        out = '<div class="cards">' + "".join(f'''<div class="card{" defect" if defect else ""}"><div class="card-head"><span class="tag{" fail" if defect else ""}">{esc(i.get("id") or i.get("tag",""))}</span><span class="{"sev" if defect else "date"}">{esc(i.get("severity") or i.get("date",""))}</span></div>
  <h3>{esc(i["title"])}</h3><div class="stat">{esc(i.get("area") or i.get("stat",""))}</div><p>{esc(i.get("summary",""))}</p>{plain_panel(i.get("plain") or i.get("id") or i.get("report"))}<div class="links">{links(i["report"]) if i.get("report") else ""}</div></div>''' for i in items) + "</div>"
    for grp in s.get("after") or []:
        lis = "".join(f'<li><b>{g["title"]}</b> — {links(g["report"]) if g.get("report") else esc(g.get("text",""))}</li>' for g in grp.get("items") or [])
        out += f'<h3 style="margin-top:26px">{grp["title"]}</h3><ul>{lis}</ul>'
    return note(s.get("note")) + out


def r_table(s):
    cols = s["columns"]; keys = list(cols) if isinstance(cols, dict) else cols
    heads = [cols[k] for k in keys] if isinstance(cols, dict) else keys
    rows = src_stats(s["source"])["rows"] if s.get("source") else (s.get("items") or [])
    if not rows: return f'<table><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody><tr><td colspan="{len(keys)}" class="note">{esc(s.get("empty","—"))}</td></tr></tbody></table>'
    bcols = s.get("badge") or {}; code = set(s.get("code") or []); cnt = s.get("count_sep") or {}; plc = s.get("plain_col"); idc = keys[0]
    def cell(r, k):
        v = r.get(k, "")
        if k in cnt: return f'<td class="num">{len([x for x in str(v).split(cnt[k]) if x])}</td>'
        if k in bcols: return f'<td>{badge(v, K.finding_class(v) if bcols[k] == "finding" else None)}</td>'
        if k in code: return f"<td><code>{esc(v)}</code></td>"
        extra = plain_inline(str(r.get(idc, ""))) if k == plc else ""
        return f"<td>{esc(v)}{extra}</td>"
    body = "".join("<tr>" + "".join(cell(r, k) for k in keys) + "</tr>" for r in rows)
    return f'{note(s.get("note"))}<table><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody>{body}</tbody></table>'


def r_facts(s):
    return '<div class="facts">' + "".join(f"<div class='fact'><h4>{esc(i['title'])}</h4><p>{i['body']}</p></div>" for i in s.get("items") or []) + "</div>"


def r_timeline(s):
    return '<ul class="timeline">' + "".join(f"<li><span class='tdate'>{esc(i['date'])}</span><span>{esc(i['text'])}</span></li>" for i in s.get("items") or []) + "</ul>"


def r_list(s):
    items = s.get("items") or []
    return "<ul>" + ("".join(f"<li>{esc(i)}</li>" for i in items) if items else f"<li class='note'>{esc(s.get('empty',''))}</li>") + "</ul>"


def r_links(s):
    return note(s.get("note")) + "<ul>" + "".join(f'<li><b>{i["title"]}</b> — {links(i["report"]) if i.get("report") else esc(i.get("text",""))}</li>' for i in s.get("items") or []) + "</ul>"


def r_html(s): return fill(s.get("body", ""))


def r_plain_language(s):
    lv = "".join(f"<tr><td><b>{esc(k)}</b></td><td>{esc(v)}</td></tr>" for k, v in PL["levels"].items())
    rs = "".join(f"<tr><td>{badge(k)}</td><td>{esc(v)}</td></tr>" for k, v in PL["results"].items())
    guide = CFG.get("plain_language", {}).get("guide"); g = ""
    if guide:
        gb = assetpath(guide[:-3]); g = f'<p class="note">Every card has an expandable <b>“In plain terms”</b> panel; every technical report opens with the same box. Complete companion: <a href="{gb}.html">Plain-language guide</a>' + (f' (<a href="{gb}.docx">Word</a>)' if exists_rel(gb + ".docx") else "") + ".</p>"
    return (f'<p class="lead">{esc((PL.get("intro") or "").strip())}</p><p>{esc((PL.get("how_to_read") or "").strip())}</p>'
            + (f'<table><thead><tr><th>Confidence level</th><th>What it means</th></tr></thead><tbody>{lv}</tbody></table>' if lv else "")
            + (f'<table><thead><tr><th>Result label</th><th>What it means</th></tr></thead><tbody>{rs}</tbody></table>' if rs else "") + g)


def r_glossary(s):
    return '<table><thead><tr><th>Term</th><th>Meaning</th></tr></thead><tbody>' + "".join(f"<tr><td><b>{esc(k)}</b></td><td>{esc(v)}</td></tr>" for k, v in PL["glossary"].items()) + "</tbody></table>"


EXPLORERS = []
def r_explorer(s):
    st = src_stats(s["source"]); cols = s["columns"]; keys = list(cols); idc = s.get("id_col", keys[0]); sc = s.get("status_col", st["col"])
    data = [{k: r.get(k, "") for k in set(keys) | set(s.get("filters") or []) | set(s.get("search") or []) | set(s.get("detail") or {}) | ({s["flag"]["col"]} if s.get("flag") else set())} for r in st["rows"]]
    n = len(EXPLORERS); EXPLORERS.append({"id": s["id"], "n": n, "keys": keys, "heads": [cols[k] for k in keys], "idc": idc, "sc": sc, "search": s.get("search") or keys,
                                          "detail": s.get("detail") or {}, "flag": s.get("flag"), "data": data, "filters": s.get("filters") or []})
    sel = ""
    for f in s.get("filters") or []:
        vals = sorted({r.get(f, "") for r in st["rows"] if r.get(f)}, key=lambda v: (ORDER.index(v) if v in ORDER else 99, v))
        sel += f'<select data-f="{esc(f)}"><option value="">All {esc(cols.get(f, f))}</option>{"".join(f"<option>{esc(v)}</option>" for v in vals)}</select>'
    return (f'{note(s.get("note"))}<div class="toolbar" id="tb{n}"><input data-q placeholder="Search…">{sel}<span class="cnt" id="cnt{n}"></span></div>'
            f'<table class="mx" id="mx{n}"><thead><tr>{"".join(f"<th>{esc(h)}</th>" for h in [cols[k] for k in keys])}</tr></thead><tbody></tbody></table>')


RENDER = {"kpis": r_kpis, "breakdown": r_breakdown, "cards": r_cards, "table": r_table, "explorer": r_explorer, "facts": r_facts,
          "timeline": r_timeline, "list": r_list, "links": r_links, "html": r_html, "plain_language": r_plain_language, "glossary": r_glossary}

# ---- page ---------------------------------------------------------------------------------------------------------
nav, body = ['<a href="#overview" class="active">Overview</a>'], []
for s in PT.get("sections", []):
    if "group" in s and "id" not in s: nav.append(f'<div class="grp">{s["group"]}</div>'); continue
    nav.append(f'<a href="#{s["id"]}">{s.get("nav") or s["title"]}</a>')
    extra = " starthere" if s["type"] == "plain_language" else ""
    body.append(f'<section id="{s["id"]}" class="sec-{s["type"]}{extra}"><h2>{s["title"]}</h2>{RENDER[s["type"]](s)}</section>')

verdict = f'<div class="verdict {esc(HERO.get("verdict_class","notrun"))}">{esc(fill(HERO.get("verdict","")))}</div>' if HERO.get("verdict") else ""
scale_css = assetpath(os.path.join(ASSETS, "scale/dist/scale-components.css")); report_css = assetpath(os.path.join(ASSETS, "scale-report.css"))
org = HERO.get("org") or CFG["project"].get("org", ""); classification = HERO.get("classification") or CFG["project"].get("classification", "")
favicons = K.favicon_links(assetpath(ASSETS)); cobrand = K.cobrand_img(CFG["project"], OUT)

js_explorers = json.dumps([{k: v for k, v in e.items()} for e in EXPLORERS], ensure_ascii=False)
PAGE = f"""<!DOCTYPE html>
<html lang="en" data-mode="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(HERO.get("title",""))} — Portal</title>
{favicons}
<link rel="stylesheet" href="{scale_css}">
<link rel="stylesheet" href="{report_css}">
<style>
{CSS}
.hero .verdict.notrun {{ background:var(--telekom-color-ui-faint); color:var(--telekom-color-text-and-icon-additional); }}
.hero .verdict.pass {{ background:var(--telekom-color-functional-success-subtle); color:var(--telekom-color-text-and-icon-on-subtle-success); }}
.hero .verdict.partial {{ background:var(--telekom-color-functional-warning-subtle); color:var(--telekom-color-text-and-icon-on-subtle-warning); }}
.hero .verdict.blocked {{ background:var(--telekom-color-functional-informational-subtle); color:var(--telekom-color-text-and-icon-on-subtle-informational); }}
.mx td {{ font-size:var(--telekom-typography-font-size-small); }} .mx td.wrap {{ max-width:32rem; white-space:pre-wrap; }}
.mx tr.detail td {{ background:var(--telekom-color-background-surface-subtle); border-left:var(--telekom-line-weight-bold) solid var(--telekom-color-primary-standard); }}
.mx tr.row {{ cursor:pointer; }}
</style></head>
<body><div class="layout">
<nav class="side">
  <div class="brand">{K.T_LOGO}<div class="s"><b>{esc(HERO.get("short",""))}</b>{esc(fill(HERO.get("status_line","")))}<br>{esc(classification)} · status {TODAY}</div></div>
  {chr(10).join(nav)}
</nav>
<div class="content">
<div class="hero" id="overview">
  <div class="kicker">{esc(HERO.get("kicker",""))}</div>
  <h1>{esc(HERO.get("title",""))}</h1>
  <div class="sub">{esc(fill(HERO.get("subtitle","")))}</div>
  {verdict}
</div>
{chr(10).join(body)}
<footer class="scl-footer"><div class="inner"><span class="scl-logo">{K.T_LOGO}</span><span>{esc(org)} — {esc(HERO.get("title",""))} · {esc(classification)} · generated {TODAY}</span>{cobrand}<span class="muted">Design: Telekom Scale · TeleNeoWeb</span></div></footer>
</div></div>
<script>
const EXPLORERS = {js_explorers};
const CLS = {json.dumps(STATUS)};
function cls(v) {{ if (CLS[v]) return CLS[v]; for (const k in CLS) if (String(v||'').startsWith(k)) return CLS[k]; return 'inconclusive'; }}
function esc(s) {{ return String(s ?? '').replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]); }}
EXPLORERS.forEach(E => {{
  const tb = document.querySelector('#mx' + E.n + ' tbody'), bar = document.getElementById('tb' + E.n), cnt = document.getElementById('cnt' + E.n);
  const q = bar.querySelector('[data-q]'), sels = [...bar.querySelectorAll('select')];
  function render() {{
    const s = q.value.trim().toLowerCase();
    const rows = E.data.filter(x => sels.every(sel => !sel.value || String(x[sel.dataset.f]||'').includes(sel.value)) && (!s || E.search.map(k => x[k]).join(' ').toLowerCase().includes(s)));
    cnt.textContent = rows.length + ' of ' + E.data.length;
    tb.innerHTML = rows.map((x, i) => '<tr class="row" data-i="' + i + '">' + E.keys.map(k => {{
      let v = esc(x[k]);
      if (k === E.idc) v = '<code>' + v + '</code>';
      if (k === E.sc) v = '<span class="badge ' + cls(x[k]) + '">' + v + '</span>';
      if (E.flag && k === E.flag.on && x[E.flag.col] === E.flag.value) v += ' <span class="badge blocked">' + esc(E.flag.label) + '</span>';
      return '<td>' + v + '</td>'; }}).join('') + '</tr>').join('');
    tb.querySelectorAll('tr.row').forEach(tr => tr.addEventListener('click', () => {{
      const next = tr.nextElementSibling;
      if (next && next.classList.contains('detail')) {{ next.remove(); return; }}
      const x = rows[+tr.dataset.i], det = document.createElement('tr'); det.className = 'detail';
      det.innerHTML = '<td colspan="' + E.keys.length + '" class="wrap">' + Object.entries(E.detail).map(([k, l]) => '<b>' + esc(l) + ':</b> ' + (esc(x[k]) || '—')).join('\\n') + '</td>';
      tr.after(det);
    }}));
  }}
  [q, ...sels].forEach(el => el.addEventListener('input', render)); render();
}});
const links = [...document.querySelectorAll('nav.side a')];
const secs = links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
window.addEventListener('scroll', () => {{
  let cur = secs[0]; secs.forEach(s => {{ if (s.getBoundingClientRect().top < 120) cur = s; }});
  links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + cur.id));
}});
</script>
</body></html>
"""
K.write(OUT, PAGE)
K.make_standalone(OUT)   # CSS, TeleNeo fonts, favicons, co-brand logo inlined: the portal opens anywhere on its own
print(f"built {OUT}  ({os.path.getsize(OUT)//1024} KB standalone; {len(SECTIONS)} sections; " + ", ".join(f"{n} {src_stats(n)['total']} rows" for n in SRC) + ")")
