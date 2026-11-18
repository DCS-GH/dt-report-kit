#!/usr/bin/env python3
"""Convert a Mermaid SVG pre-rendered by render_mermaid.py into an editable Visio drawing (.vsdx). Stdlib only.

  python3 scripts/svg2vsdx.py <in.svg> <out.vsdx>

What becomes what (so the picture can be touched up by hand in Visio when the Markdown source is not enough):
  g.cluster (subgraph)   -> rectangle with the title at the top, same fill / border / dash as rendered
  g.node                 -> rectangle, rounded rectangle, ellipse or the exact polygon, with the label as shape text
  g.icon-shape           -> group: the icon's vector paths (gradients become their middle colour) + the label below
  edge paths             -> 1-D connectors with arrowheads and dash pattern, glued to connection points placed on the
                            source/target shape exactly where Mermaid drew the line ends, so the picture is unchanged and
                            a moved box keeps its lines; edge labels become small text boxes
  anything else          -> plain Visio geometry (rect/ellipse/polygon/path/text), so sequence, state and
                            architecture diagrams still open as editable shapes
Colours come from the SVG itself (inline styles + the embedded Mermaid stylesheet), units are CSS px -> inches (96 px/in),
Y axis is flipped (Visio measures from the bottom). Fonts: the diagram font stack's first family, size from the SVG.
"""
import math, re, sys, zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

VERSION = "4"                    # bump when the conversion changes: render_mermaid.py then regenerates every .vsdx
PX = 96.0                        # CSS px per inch
MARGIN = 0.3                     # page margin around the drawing, inches
SKIP = {"defs", "style", "marker", "title", "desc", "metadata", "clipPath", "mask", "script", "filter", "linearGradient", "radialGradient", "pattern", "symbol"}
INHERIT = ("fill", "stroke", "stroke-width", "stroke-dasharray", "color", "font-size", "font-weight", "font-family", "opacity", "text-anchor")
VNS = "http://schemas.microsoft.com/office/visio/2012/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def tag(el): return el.tag.rsplit("}", 1)[-1]
def classes(el): return (el.get("class") or "").split()
def num(s, default=0.0):
    try: return float(re.sub(r"[a-z%]+$", "", (s or "").strip()))
    except ValueError: return default


# ---- affine transforms (a, b, c, d, e, f): x' = a x + c y + e ; y' = b x + d y + f ------------------------------------
I6 = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
def mul(m, n): return (m[0]*n[0] + m[2]*n[1], m[1]*n[0] + m[3]*n[1], m[0]*n[2] + m[2]*n[3], m[1]*n[2] + m[3]*n[3],
                       m[0]*n[4] + m[2]*n[5] + m[4], m[1]*n[4] + m[3]*n[5] + m[5])
def apply(m, p): return (m[0]*p[0] + m[2]*p[1] + m[4], m[1]*p[0] + m[3]*p[1] + m[5])
def scale_of(m): return math.sqrt(abs(m[0]*m[3] - m[1]*m[2])) or 1.0


def parse_transform(s):
    m = I6
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "translate": t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale": t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "matrix" and len(v) == 6: t = tuple(v)
        elif name == "rotate":
            a = math.radians(v[0]); t = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(v) == 3: t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        else: continue
        m = mul(m, t)
    return m


def viewbox_matrix(el):
    """Nested <svg x y width height viewBox>: uniform scale, centred (preserveAspectRatio xMidYMid meet)."""
    vb = [float(x) for x in re.split(r"[\s,]+", (el.get("viewBox") or "").strip()) if x]
    x, y = num(el.get("x")), num(el.get("y"))
    if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0: return (1, 0, 0, 1, x, y)
    w, h = num(el.get("width"), vb[2]), num(el.get("height"), vb[3])
    s = min(w / vb[2], h / vb[3])
    return (s, 0, 0, s, x + (w - vb[2]*s) / 2 - vb[0]*s, y + (h - vb[3]*s) / 2 - vb[1]*s)


# ---- SVG paths -> flattened polylines ------------------------------------------------------------------------------
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _bezier(p0, p1, p2, p3, n=12):
    out = []
    for i in range(1, n + 1):
        t = i / n; u = 1 - t
        out.append((u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
                    u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]))
    return out


def _arc(p0, rx, ry, phi, large, sweep, p1):
    """SVG elliptical arc -> points (endpoint parameterisation, W3C F.6.5)."""
    if p0 == p1: return []
    if rx == 0 or ry == 0: return [p1]
    phi = math.radians(phi); cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = cp*dx + sp*dy, -sp*dx + cp*dy
    rx, ry = abs(rx), abs(ry)
    lam = x1*x1/(rx*rx) + y1*y1/(ry*ry)
    if lam > 1: rx *= math.sqrt(lam); ry *= math.sqrt(lam)
    sq = max(0.0, (rx*rx*ry*ry - rx*rx*y1*y1 - ry*ry*x1*x1) / (rx*rx*y1*y1 + ry*ry*x1*x1))
    coef = (1 if large != sweep else -1) * math.sqrt(sq)
    cx1, cy1 = coef * rx*y1/ry, coef * -ry*x1/rx
    cx, cy = cp*cx1 - sp*cy1 + (p0[0] + p1[0]) / 2, sp*cx1 + cp*cy1 + (p0[1] + p1[1]) / 2
    def ang(ux, uy, vx, vy):
        a = math.atan2(ux*vy - uy*vx, ux*vx + uy*vy); return a
    t1 = ang(1, 0, (x1 - cx1)/rx, (y1 - cy1)/ry)
    dt = ang((x1 - cx1)/rx, (y1 - cy1)/ry, (-x1 - cx1)/rx, (-y1 - cy1)/ry)
    if not sweep and dt > 0: dt -= 2*math.pi
    elif sweep and dt < 0: dt += 2*math.pi
    n = max(2, int(abs(dt) / (math.pi / 8)) + 1)
    out = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        out.append((cp*rx*math.cos(t) - sp*ry*math.sin(t) + cx, sp*rx*math.cos(t) + cp*ry*math.sin(t) + cy))
    out[-1] = p1
    return out


def path_polylines(d):
    """-> [(closed, [(x, y), ...]), ...] in the path's own coordinates."""
    toks = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|" + NUM, d or "")
    subs, cur, pos, start, cmd, i, prev_ctrl = [], [], (0.0, 0.0), (0.0, 0.0), None, 0, None
    def flush(closed):
        nonlocal cur
        if len(cur) > 1: subs.append((closed, cur))
        cur = []
    def nxt(k=1):
        nonlocal i
        v = [float(toks[i + j]) for j in range(k)]; i += k; return v
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]): cmd = toks[i]; i += 1
        if cmd in "Mm":
            x, y = nxt(2); pos = (x, y) if cmd == "M" else (pos[0] + x, pos[1] + y)
            flush(False); cur = [pos]; start = pos; cmd = "L" if cmd == "M" else "l"; prev_ctrl = None
        elif cmd in "Ll":
            x, y = nxt(2); pos = (x, y) if cmd == "L" else (pos[0] + x, pos[1] + y); cur.append(pos); prev_ctrl = None
        elif cmd in "Hh":
            (x,) = nxt(1); pos = (x if cmd == "H" else pos[0] + x, pos[1]); cur.append(pos); prev_ctrl = None
        elif cmd in "Vv":
            (y,) = nxt(1); pos = (pos[0], y if cmd == "V" else pos[1] + y); cur.append(pos); prev_ctrl = None
        elif cmd in "CcSs":
            if cmd in "Cc":
                v = nxt(6); p1, p2, p3 = (v[0], v[1]), (v[2], v[3]), (v[4], v[5])
            else:
                v = nxt(4); p2, p3 = (v[0], v[1]), (v[2], v[3])
                p1 = (2*pos[0] - prev_ctrl[0], 2*pos[1] - prev_ctrl[1]) if prev_ctrl else pos
                if cmd == "s": p1 = (p1[0], p1[1])
            if cmd in "cs":
                p2 = (pos[0] + p2[0], pos[1] + p2[1]); p3 = (pos[0] + p3[0], pos[1] + p3[1])
                if cmd == "c": p1 = (pos[0] + p1[0], pos[1] + p1[1])
            cur += _bezier(pos, p1, p2, p3); prev_ctrl = p2; pos = p3
        elif cmd in "QqTt":
            if cmd in "Qq":
                v = nxt(4); p1, p2 = (v[0], v[1]), (v[2], v[3])
                if cmd == "q": p1 = (pos[0] + p1[0], pos[1] + p1[1]); p2 = (pos[0] + p2[0], pos[1] + p2[1])
            else:
                v = nxt(2); p2 = (v[0], v[1]) if cmd == "T" else (pos[0] + v[0], pos[1] + v[1])
                p1 = (2*pos[0] - prev_ctrl[0], 2*pos[1] - prev_ctrl[1]) if prev_ctrl else pos
            c1 = (pos[0] + 2/3*(p1[0] - pos[0]), pos[1] + 2/3*(p1[1] - pos[1])); c2 = (p2[0] + 2/3*(p1[0] - p2[0]), p2[1] + 2/3*(p1[1] - p2[1]))
            cur += _bezier(pos, c1, c2, p2, 6); prev_ctrl = p1; pos = p2
        elif cmd in "Aa":
            v = nxt(7); p1 = (v[5], v[6]) if cmd == "A" else (pos[0] + v[5], pos[1] + v[6])
            cur += _arc(pos, v[0], v[1], v[2], bool(v[3]), bool(v[4]), p1); pos = p1; prev_ctrl = None
        elif cmd in "Zz":
            flush(True); pos = start; cur = [pos]; prev_ctrl = None
        else:
            i += 1
    flush(False)
    return subs


def element_polylines(el):
    """Geometry of a basic SVG element in its own coordinates."""
    t = tag(el)
    if t == "rect":
        x, y, w, h = num(el.get("x")), num(el.get("y")), num(el.get("width")), num(el.get("height"))
        return [(True, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)])]
    if t in ("circle", "ellipse"):
        cx, cy = num(el.get("cx")), num(el.get("cy"))
        rx = num(el.get("r")) if t == "circle" else num(el.get("rx")); ry = rx if t == "circle" else num(el.get("ry"))
        return [(True, [(cx + rx*math.cos(a), cy + ry*math.sin(a)) for a in (2*math.pi*k/32 for k in range(32))])]
    if t in ("polygon", "polyline"):
        v = [float(x) for x in re.findall(NUM, el.get("points") or "")]
        return [(t == "polygon", list(zip(v[0::2], v[1::2])))]
    if t == "line":
        return [(False, [(num(el.get("x1")), num(el.get("y1"))), (num(el.get("x2")), num(el.get("y2")))])]
    if t == "path":
        return path_polylines(el.get("d"))
    return []


def bbox(polys):
    pts = [p for _, poly in polys for p in poly]
    if not pts: return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def area(poly):
    return abs(sum(poly[i][0]*poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0]*poly[i][1] for i in range(len(poly)))) / 2


# ---- styles ----------------------------------------------------------------------------------------------------------
def parse_css(text):
    return [(sel.strip(), dict((k.strip(), v.replace("!important", "").strip()) for k, v in
                               (d.split(":", 1) for d in body.split(";") if ":" in d)))
            for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text or "")]


def css_find(rules, *needles):
    """Declarations of the first rule whose selector contains every needle as a whole token, e.g. ('.node', 'rect')."""
    pats = [re.compile(r"(?<![\w.-])" + re.escape(n) + r"(?![\w-])") for n in needles]
    for sel, decls in rules:
        for part in sel.split(","):
            if all(p.search(part) for p in pats): return decls
    return {}


def text_baseline(el, size):
    """y of the first text line: <text y> plus the first <tspan dy> (em or px)."""
    y = num(el.get("y"))
    for ts in el.iter():
        if tag(ts) == "tspan" and ts.get("dy"):
            dy = ts.get("dy").strip()
            y += float(re.sub(r"[a-z]+$", "", dy) or 0) * (size if dy.endswith("em") else 1)
            break
    return y


def own_style(el):
    props = {k: el.get(k) for k in INHERIT if el.get(k) is not None}
    for d in (el.get("style") or "").split(";"):
        if ":" in d:
            k, v = d.split(":", 1); props[k.strip()] = v.replace("!important", "").strip()
    return props


def css_props(rules, el, anc_classes):
    """Declarations of the stylesheet rules that match el (tag/classes of the last compound; ancestor compounds must
    name classes present somewhere up the tree). Simplified CSS, enough for Mermaid's generated stylesheet."""
    out, t, cls = {}, tag(el), set(classes(el))
    for sel, decls in rules:
        for part in sel.split(","):
            toks = [x for x in re.split(r"\s+|>", part.strip()) if x and not x.startswith("#")]   # "#<svg id>" prefix = the root
            if not toks or any(tok.startswith("@") for tok in toks): continue
            last = toks[-1]
            m = re.match(r"^([a-zA-Z]*)((?:\.[\w-]+)*)(?::[\w-]+)?$", last)
            if not m: continue
            ltag, lcls = m.group(1), set(x for x in m.group(2).split(".") if x)
            if (ltag and ltag != t) or not lcls <= cls: continue
            ok = True
            for tok in toks[:-1]:
                am = re.match(r"^([a-zA-Z]*)((?:\.[\w-]+)*)(\[[^\]]*\])?$", tok)
                if not am or not set(x for x in am.group(2).split(".") if x) <= anc_classes: ok = False; break
            if ok: out.update(decls)
    return out


def inherit(inh, el, rules=None):
    out = dict(inh)
    anc = set(inh.get("_anc", ())) | set(classes(el))
    if rules: out.update({k: v for k, v in css_props(rules, el, set(inh.get("_anc", ()))).items() if k in INHERIT})
    out.update({k: v for k, v in own_style(el).items() if k in INHERIT})
    out["_anc"] = frozenset(anc)
    return out


def colour(v, inh, gradients):
    """CSS colour -> '#rrggbb' or None (= none / transparent)."""
    if v is None: return None
    v = v.strip()
    if v in ("none", "transparent") or v.startswith("rgba(0, 0, 0, 0") or v == "revert": return None
    if v == "currentColor": return colour(inh.get("color", "#000000"), inh, gradients)
    m = re.match(r"url\(#([^)]+)\)", v)
    if m: return gradients.get(m.group(1)) or None
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", v)
    if m: return "#%02x%02x%02x" % tuple(int(x) for x in m.groups())
    m = re.match(r"hsla?\(\s*([\d.]+)\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%", v)
    if m:
        h, s, l = float(m.group(1)) / 360, float(m.group(2)) / 100, float(m.group(3)) / 100
        import colorsys; r, g, b = colorsys.hls_to_rgb(h, l, s); return "#%02x%02x%02x" % (int(r*255), int(g*255), int(b*255))
    if re.match(r"^#[0-9a-fA-F]{3}$", v): return "#" + "".join(c*2 for c in v[1:])
    if re.match(r"^#[0-9a-fA-F]{6}", v): return v[:7].lower()
    names = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "blue": "#0000ff", "green": "#008000", "grey": "#808080", "gray": "#808080"}
    return names.get(v.lower())


def gradient_colours(root):
    """gradient id -> representative colour (middle of the stop ramp), for icons whose fills are gradients."""
    out = {}
    for g in root.iter():
        if tag(g) not in ("linearGradient", "radialGradient") or not g.get("id"): continue
        stops = [s.get("stop-color") or re.search(r"stop-color:\s*([^;]+)", s.get("style") or "") for s in g if tag(s) == "stop"]
        stops = [s if isinstance(s, str) else s.group(1) for s in stops if s]
        cols = [colour(s, {}, {}) for s in stops]; cols = [c for c in cols if c]
        if cols:
            mid = [int(cols[0][i:i+2], 16) + int(cols[-1][i:i+2], 16) for i in (1, 3, 5)]
            out[g.get("id")] = "#%02x%02x%02x" % tuple(c // 2 for c in mid)
    return out


def text_of(el):
    """Visible text of a <foreignObject>/<text> subtree; <br> and <p> become line breaks."""
    lines, cur = [], []
    def walk(e):
        nonlocal cur
        t = tag(e)
        if t == "br" or (t == "p" and cur): lines.append("".join(cur).strip()); cur = []
        if t in ("tspan",) and e.get("x") is not None and cur: lines.append("".join(cur).strip()); cur = []
        if e.text: cur.append(e.text)
        for c in e: walk(c); c.tail and cur.append(c.tail)
    walk(el); lines.append("".join(cur).strip())
    return "\n".join(l for l in lines if l)


# ---- VSDX writer -------------------------------------------------------------------------------------------------------
class Vsdx:
    def __init__(self, width_px, height_px, font):
        self.w, self.h = width_px / PX + 2*MARGIN, height_px / PX + 2*MARGIN
        self.font = font; self.shapes = []; self.connects = []; self.n = 0
        self.conn = {}                   # shape id -> connection points (filled while connectors are resolved)

    def nid(self):
        self.n += 1; return self.n

    def x(self, px): return px / PX + MARGIN              # page coordinates (inches, Visio Y up)
    def y(self, px): return self.h - MARGIN - px / PX

    @staticmethod
    def cell(n, v, f=None): return f'<Cell N="{n}" V="{v}"' + (f' F="{escape(f)}"' if f else "") + "/>"

    def shape(self, sid, x, y, w, h, geom, fill=None, line=None, weight=1.0, dash=None, text=None, text_opts=None, kind="Shape", children="", rounding=0.0, transparency=0.0):
        """2-D shape. x,y,w,h in page inches (bottom-left origin); geom = list of geometry section XML strings."""
        w, h = max(w, 0.01), max(h, 0.01); o = text_opts or {}
        c = [self.cell("PinX", f"{x + w/2:.5f}"), self.cell("PinY", f"{y + h/2:.5f}"), self.cell("Width", f"{w:.5f}"), self.cell("Height", f"{h:.5f}"),
             self.cell("LocPinX", f"{w/2:.5f}", "Width*0.5"), self.cell("LocPinY", f"{h/2:.5f}", "Height*0.5"),
             self.cell("Angle", "0"), self.cell("FlipX", "0"), self.cell("FlipY", "0"), self.cell("ResizeMode", "0"),
             self.cell("FillForegnd", fill or "#ffffff"), self.cell("FillPattern", "1" if fill else "0"),
             self.cell("LineColor", line or "#000000"), self.cell("LinePattern", dash if line else "0"), self.cell("LineWeight", f"{max(weight, 0.5) / PX:.4f}")]
        if rounding: c.append(self.cell("Rounding", f"{rounding:.4f}"))
        if transparency: c += [self.cell("FillForegndTrans", f"{transparency:.3f}"), self.cell("LineColorTrans", f"{transparency:.3f}")]
        if o.get("valign") is not None: c.append(self.cell("VerticalAlign", str(o["valign"])))
        for k in ("TopMargin", "BottomMargin", "LeftMargin", "RightMargin"):
            c.append(self.cell(k, f"{o.get(k, 0.02):.3f}"))
        c.append(self.cell("TextBkgnd", "0"))
        if text is not None:
            c.append(f'<Section N="Character"><Row IX="0">{self.cell("Font", escape(o.get("font", self.font)))}{self.cell("Color", o.get("color", "#000000"))}'
                     f'{self.cell("Style", "1" if o.get("bold") else "0")}{self.cell("Size", f"{o.get('size_px', 14) / PX:.4f}")}</Row></Section>')
            c.append(f'<Section N="Paragraph"><Row IX="0">{self.cell("HorzAlign", str(o.get("halign", 1)))}</Row></Section>')
        body = "".join(c) + "".join(geom) + f"<!--CONN{sid}-->"           # replaced by the Connection section in write()
        if text is not None: body += f"<Text>{escape(text)}</Text>"
        if children: body += f"<Shapes>{children}</Shapes>"
        return f'<Shape ID="{sid}" Type="{kind}" LineStyle="0" FillStyle="0" TextStyle="0">{body}</Shape>'

    @staticmethod
    def geom_rect(ix=0, nofill=False, noline=False):
        rows = "".join(f'<Row T="{"RelMoveTo" if i == 1 else "RelLineTo"}" IX="{i}"><Cell N="X" V="{x}"/><Cell N="Y" V="{y}"/></Row>'
                       for i, (x, y) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)], 1))
        return f'<Section N="Geometry" IX="{ix}"><Cell N="NoFill" V="{int(nofill)}"/><Cell N="NoLine" V="{int(noline)}"/>{rows}</Section>'

    @staticmethod
    def geom_ellipse(w, h, ix=0, nofill=False, noline=False):
        return (f'<Section N="Geometry" IX="{ix}"><Cell N="NoFill" V="{int(nofill)}"/><Cell N="NoLine" V="{int(noline)}"/>'
                f'<Row T="Ellipse" IX="1"><Cell N="X" V="{w/2:.5f}" F="Width*0.5"/><Cell N="Y" V="{h/2:.5f}" F="Height*0.5"/>'
                f'<Cell N="A" V="{w:.5f}" F="Width*1"/><Cell N="B" V="{h/2:.5f}" F="Height*0.5"/>'
                f'<Cell N="C" V="{w/2:.5f}" F="Width*0.5"/><Cell N="D" V="{h:.5f}" F="Height*1"/></Row></Section>')

    @staticmethod
    def geom_poly(pts, w, h, closed, ix=0, nofill=False, noline=False):
        """pts in shape-local inches (origin bottom-left). Coordinates carry Width/Height formulas so the shape resizes."""
        rows = []
        for i, (x, y) in enumerate(pts + ([pts[0]] if closed and pts[0] != pts[-1] else []), 1):
            rows.append(f'<Row T="{"MoveTo" if i == 1 else "LineTo"}" IX="{i}"><Cell N="X" V="{x:.5f}" F="Width*{x / w:.6f}"/><Cell N="Y" V="{y:.5f}" F="Height*{y / h:.6f}"/></Row>')
        return f'<Section N="Geometry" IX="{ix}"><Cell N="NoFill" V="{int(nofill)}"/><Cell N="NoLine" V="{int(noline)}"/>{"".join(rows)}</Section>'

    def connection_point(self, node, x, y):
        """Add a connection point on node (sid) at page point (x, y); returns its 1-based row number."""
        sid, (nx, ny, nw, nh) = node
        rows = self.conn.setdefault(sid, [])
        rows.append((x - nx, y - ny, nw, nh))
        return len(rows)

    def connection_sections(self):
        """{sid: <Section N="Connection">} with Width/Height formulas so the points follow a resize."""
        out = {}
        for sid, rows in self.conn.items():
            xml = "".join(f'<Row IX="{i}"><Cell N="X" V="{x:.5f}" F="Width*{x / w:.6f}"/><Cell N="Y" V="{y:.5f}" F="Height*{y / h:.6f}"/>'
                          f'<Cell N="DirX" V="0"/><Cell N="DirY" V="0"/><Cell N="Type" V="0"/><Cell N="AutoGen" V="0"/><Cell N="Prompt" V="" F="No Formula"/></Row>'
                          for i, (x, y, w, h) in enumerate(rows))
            out[sid] = f'<Section N="Connection">{xml}</Section>'
        return out

    def connector(self, sid, pts, colour_, weight, dash, begin_arrow, end_arrow, begin_to=None, end_to=None):
        """1-D line through pts (page inches). begin_to / end_to = (shape id, bbox): the ends are glued to connection
        points placed exactly where Mermaid drew them, so the line stays put but follows the shape when it is moved."""
        (bx, by), (ex, ey) = pts[0], pts[-1]
        dx, dy = ex - bx, ey - by; length = math.hypot(dx, dy)
        if length < 1e-6: return ""
        ux, uy = dx / length, dy / length
        loc = [((px - bx)*ux + (py - by)*uy, -(px - bx)*uy + (py - by)*ux) for px, py in pts]
        bf = ef = None
        if begin_to:
            k = self.connection_point(begin_to, bx, by); bf = f"PAR(PNT(Sheet.{begin_to[0]}!Connections.X{k},Sheet.{begin_to[0]}!Connections.Y{k}))"
            self.connects.append(f'<Connect FromSheet="{sid}" FromCell="BeginX" FromPart="9" ToSheet="{begin_to[0]}" ToCell="Connections.X{k}" ToPart="{99 + k}"/>')
        if end_to:
            k = self.connection_point(end_to, ex, ey); ef = f"PAR(PNT(Sheet.{end_to[0]}!Connections.X{k},Sheet.{end_to[0]}!Connections.Y{k}))"
            self.connects.append(f'<Connect FromSheet="{sid}" FromCell="EndX" FromPart="12" ToSheet="{end_to[0]}" ToCell="Connections.X{k}" ToPart="{99 + k}"/>')
        c = [self.cell("BeginX", f"{bx:.5f}", bf), self.cell("BeginY", f"{by:.5f}", bf), self.cell("EndX", f"{ex:.5f}", ef), self.cell("EndY", f"{ey:.5f}", ef),
             self.cell("PinX", f"{(bx + ex)/2:.5f}", "(BeginX+EndX)/2"), self.cell("PinY", f"{(by + ey)/2:.5f}", "(BeginY+EndY)/2"),
             self.cell("Width", f"{length:.5f}", "SQRT((EndX-BeginX)^2+(EndY-BeginY)^2)"), self.cell("Height", "0"),
             self.cell("LocPinX", f"{length/2:.5f}", "Width*0.5"), self.cell("LocPinY", "0", "Height*0.5"),
             self.cell("Angle", f"{math.atan2(dy, dx):.6f}", "ATAN2(EndY-BeginY,EndX-BeginX)"), self.cell("FlipX", "0"), self.cell("FlipY", "0"),
             self.cell("ObjType", "2"), self.cell("WalkPreference", "0"),
             self.cell("BegTrigger", "2", f"_XFTRIGGER(Sheet.{begin_to[0]}!EventXFMod)" if begin_to else None),
             self.cell("EndTrigger", "2", f"_XFTRIGGER(Sheet.{end_to[0]}!EventXFMod)" if end_to else None),
             self.cell("LineColor", colour_), self.cell("LineWeight", f"{max(weight, 0.75) / PX:.4f}"), self.cell("LinePattern", dash),
             self.cell("BeginArrow", "4" if begin_arrow else "0"), self.cell("EndArrow", "4" if end_arrow else "0"),
             self.cell("BeginArrowSize", "1"), self.cell("EndArrowSize", "1"), self.cell("FillPattern", "0")]
        rows = "".join(f'<Row T="{"MoveTo" if i == 1 else "LineTo"}" IX="{i}"><Cell N="X" V="{x:.5f}"/><Cell N="Y" V="{y:.5f}"/></Row>' for i, (x, y) in enumerate(loc, 1))
        geom = f'<Section N="Geometry" IX="0"><Cell N="NoFill" V="1"/><Cell N="NoLine" V="0"/>{rows}</Section>'
        return f'<Shape ID="{sid}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">{"".join(c)}{geom}</Shape>'

    def write(self, path, title):
        sections = self.connection_sections()
        shapes = re.sub(r"<!--CONN(\d+)-->", lambda m: sections.get(int(m.group(1)), ""), "".join(self.shapes))
        page = (f'<?xml version="1.0" encoding="utf-8"?><PageContents xmlns="{VNS}" xmlns:r="{RNS}" xml:space="preserve">'
                f'<Shapes>{shapes}</Shapes>' + (f'<Connects>{"".join(self.connects)}</Connects>' if self.connects else "") + '</PageContents>')
        pages = (f'<?xml version="1.0" encoding="utf-8"?><Pages xmlns="{VNS}" xmlns:r="{RNS}" xml:space="preserve">'
                 f'<Page ID="0" NameU="Page-1" Name="Page-1" ViewScale="1" ViewCenterX="{self.w/2:.4f}" ViewCenterY="{self.h/2:.4f}">'
                 f'<PageSheet LineStyle="0" FillStyle="0" TextStyle="0"><Cell N="PageWidth" V="{self.w:.4f}"/><Cell N="PageHeight" V="{self.h:.4f}"/>'
                 f'<Cell N="ShdwOffsetX" V="0.125"/><Cell N="ShdwOffsetY" V="-0.125"/><Cell N="PageScale" V="1" U="IN"/><Cell N="DrawingScale" V="1" U="IN"/>'
                 f'<Cell N="DrawingSizeType" V="3"/><Cell N="DrawingScaleType" V="0"/><Cell N="InhibitSnap" V="0"/><Cell N="PageLockReplace" V="0"/>'
                 f'<Cell N="PageLockDuplicate" V="0"/><Cell N="UIVisibility" V="0"/><Cell N="ShdwType" V="0"/><Cell N="ShdwObliqueAngle" V="0"/>'
                 f'<Cell N="ShdwScaleFactor" V="1"/><Cell N="DrawingResizeType" V="1"/><Cell N="PageShapeSplit" V="1"/></PageSheet>'
                 f'<Rel r:id="rId1"/></Page></Pages>')
        style = (f'<StyleSheet ID="0" NameU="No Style" Name="No Style"><Cell N="EnableLineProps" V="1"/><Cell N="EnableFillProps" V="1"/><Cell N="EnableTextProps" V="1"/>'
                 f'<Cell N="HideForApply" V="0"/><Cell N="LineWeight" V="0.01"/><Cell N="LineColor" V="#000000"/><Cell N="LinePattern" V="1"/><Cell N="Rounding" V="0"/>'
                 f'<Cell N="EndArrowSize" V="2"/><Cell N="BeginArrow" V="0"/><Cell N="EndArrow" V="0"/><Cell N="LineCap" V="0"/><Cell N="BeginArrowSize" V="2"/>'
                 f'<Cell N="FillForegnd" V="#ffffff"/><Cell N="FillBkgnd" V="#000000"/><Cell N="FillPattern" V="1"/><Cell N="ShdwForegnd" V="#000000"/><Cell N="ShdwPattern" V="0"/>'
                 f'<Cell N="LeftMargin" V="0.05555556"/><Cell N="RightMargin" V="0.05555556"/><Cell N="TopMargin" V="0.05555556"/><Cell N="BottomMargin" V="0.05555556"/>'
                 f'<Cell N="VerticalAlign" V="1"/><Cell N="TextBkgnd" V="0"/><Cell N="TextDirection" V="0"/><Cell N="TextBkgndTrans" V="0"/>'
                 f'<Section N="Character"><Row IX="0"><Cell N="Font" V="{escape(self.font)}"/><Cell N="Color" V="#000000"/><Cell N="Style" V="0"/><Cell N="Case" V="0"/>'
                 f'<Cell N="Pos" V="0"/><Cell N="FontScale" V="1"/><Cell N="Size" V="0.1666667"/><Cell N="DblUnderline" V="0"/><Cell N="Overline" V="0"/>'
                 f'<Cell N="Strikethru" V="0"/><Cell N="Letterspace" V="0"/><Cell N="ColorTrans" V="0"/><Cell N="AsianFont" V="{escape(self.font)}"/>'
                 f'<Cell N="ComplexScriptFont" V="{escape(self.font)}"/><Cell N="LocalizeFont" V="0"/><Cell N="ComplexScriptSize" V="-1"/><Cell N="LangID" V="en-US"/></Row></Section>'
                 f'<Section N="Paragraph"><Row IX="0"><Cell N="IndFirst" V="0"/><Cell N="IndLeft" V="0"/><Cell N="IndRight" V="0"/><Cell N="SpLine" V="-1.2"/>'
                 f'<Cell N="SpBefore" V="0"/><Cell N="SpAfter" V="0"/><Cell N="HorzAlign" V="1"/><Cell N="Bullet" V="0"/><Cell N="BulletStr" V=""/>'
                 f'<Cell N="BulletFont" V=""/><Cell N="LocalizeBulletFont" V="0"/><Cell N="BulletFontSize" V="-1"/><Cell N="TextPosAfterBullet" V="0"/><Cell N="Flags" V="0"/></Row></Section>'
                 f'<Section N="Tabs"><Row IX="0"/></Section></StyleSheet>')
        doc = (f'<?xml version="1.0" encoding="utf-8"?><VisioDocument xmlns="{VNS}" xmlns:r="{RNS}" xml:space="preserve">'
               f'<DocumentSettings TopPage="0" DefaultTextStyle="0" DefaultLineStyle="0" DefaultFillStyle="0" DefaultGuideStyle="0">'
               f'<GlueSettings>9</GlueSettings><SnapSettings>65847</SnapSettings><SnapExtensions>34</SnapExtensions><SnapAngles/>'
               f'<DynamicGridEnabled>1</DynamicGridEnabled><ProtectStyles>0</ProtectStyles><ProtectShapes>0</ProtectShapes>'
               f'<ProtectMasters>0</ProtectMasters><ProtectBkgnds>0</ProtectBkgnds></DocumentSettings>'
               f'<Colors/><FaceNames><FaceName NameU="{escape(self.font)}"/></FaceNames><StyleSheets>{style}</StyleSheets>'
               f'<DocumentSheet NameU="TheDoc" Name="TheDoc" LineStyle="0" FillStyle="0" TextStyle="0"/></VisioDocument>')
        windows = (f'<?xml version="1.0" encoding="utf-8"?><Windows ClientWidth="1600" ClientHeight="900" xmlns="{VNS}" xmlns:r="{RNS}" xml:space="preserve">'
                   f'<Window ID="0" WindowType="Drawing" WindowState="1073741824" WindowLeft="0" WindowTop="0" WindowWidth="1600" WindowHeight="900" ContainerType="Page" Page="0" '
                   f'ViewScale="1" ViewCenterX="{self.w/2:.4f}" ViewCenterY="{self.h/2:.4f}"><ShowRulers>1</ShowRulers><ShowGrid>1</ShowGrid><ShowPageBreaks>0</ShowPageBreaks>'
                   f'<ShowGuides>1</ShowGuides><ShowConnectionPoints>1</ShowConnectionPoints><GlueSettings>9</GlueSettings><SnapSettings>65847</SnapSettings>'
                   f'<SnapExtensions>34</SnapExtensions><SnapAngles/><DynamicGridEnabled>1</DynamicGridEnabled><TabSplitterPos>0.5</TabSplitterPos></Window></Windows>')
        ct = ('<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/visio/document.xml" ContentType="application/vnd.ms-visio.drawing.main+xml"/>'
              '<Override PartName="/visio/pages/pages.xml" ContentType="application/vnd.ms-visio.pages+xml"/>'
              '<Override PartName="/visio/pages/page1.xml" ContentType="application/vnd.ms-visio.page+xml"/>'
              '<Override PartName="/visio/windows.xml" ContentType="application/vnd.ms-visio.windows+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
              '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>')
        rels = ('<?xml version="1.0" encoding="utf-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/document" Target="visio/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>')
        drels = ('<?xml version="1.0" encoding="utf-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/pages" Target="pages/pages.xml"/>'
                 '<Relationship Id="rId2" Type="http://schemas.microsoft.com/visio/2010/relationships/windows" Target="windows.xml"/></Relationships>')
        prels = ('<?xml version="1.0" encoding="utf-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/page" Target="page1.xml"/></Relationships>')
        core = ('<?xml version="1.0" encoding="utf-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                f'<dc:title>{escape(title)}</dc:title><dc:creator>dt-report-kit</dc:creator><dc:description>Generated from a Mermaid fence by dt-report-kit (svg2vsdx.py); the Markdown is the source.</dc:description></cp:coreProperties>')
        app = ('<?xml version="1.0" encoding="utf-8"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
               '<Application>Microsoft Visio</Application><AppVersion>16.0000</AppVersion></Properties>')
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in (("[Content_Types].xml", ct), ("_rels/.rels", rels), ("docProps/core.xml", core), ("docProps/app.xml", app),
                               ("visio/document.xml", doc), ("visio/windows.xml", windows), ("visio/_rels/document.xml.rels", drels), ("visio/pages/pages.xml", pages),
                               ("visio/pages/_rels/pages.xml.rels", prels), ("visio/pages/page1.xml", page)):
                z.writestr(name, data.encode("utf-8"))


# ---- SVG walker --------------------------------------------------------------------------------------------------------
class Converter:
    def __init__(self, root):
        self.root = root
        vb = [float(x) for x in re.split(r"[\s,]+", (root.get("viewBox") or "").strip()) if x]
        self.vb = vb if len(vb) == 4 else [0, 0, num(root.get("width"), 800), num(root.get("height"), 600)]
        self.css = parse_css("".join(s.text or "" for s in root.iter() if tag(s) == "style"))
        self.gradients = gradient_colours(root)
        font = (css_find(self.css, "font-family").get("font-family") or root.get("font-family") or "Arial").split(",")[0].strip(" '\"")
        self.font = {"TeleNeoWeb": "TeleNeo Office"}.get(font, font)
        self.base_size = num(css_find(self.css, "font-size").get("font-size"), 14) or 14
        self.v = Vsdx(self.vb[2], self.vb[3], self.font)
        self.nodes = {}          # mermaid node id -> visio shape id (for glue)
        self.pending = []        # connectors, emitted once every node id is known
        self.parent = {c: p for p in root.iter() for c in p}
        self.node_def = css_find(self.css, ".node", "rect")
        self.cluster_def = css_find(self.css, ".cluster", "rect")
        self.edge_def = css_find(self.css, ".flowchart-link") or css_find(self.css, ".edgePath", ".path") or css_find(self.css, ".transition") or css_find(self.css, ".relation")
        self.label_col = colour(css_find(self.css, ".label").get("color"), {}, {}) or colour(css_find(self.css, ".nodeLabel").get("color"), {}, {}) or "#000000"
        pill = css_find(self.css, ".edgeLabel", ".labelBkg")
        self.pill_line = colour(re.sub(r".*solid\s+", "", pill.get("border", "")), {}, {}) if "solid" in pill.get("border", "") else None
        self.cluster_bold = css_find(self.css, ".cluster-label").get("font-weight") in ("700", "bold")

    # -- coordinate helpers
    def page_pts(self, polys, m):
        return [(closed, [(self.v.x(px), self.v.y(py)) for px, py in (apply(m, p) for p in poly)]) for closed, poly in polys]

    def page_bbox(self, polys, m):
        pts = [q for _, poly in self.page_pts(polys, m) for q in poly]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)

    def class_style(self, el):
        """classDef colours Mermaid writes as `.<cls>>*{...}` for a node/cluster <g>."""
        for c in classes(el):
            d = css_find(self.css, f".{c}>*")
            if d: return d
        return {}

    def first_shape(self, g):
        for e in g.iter():
            if e is not g and tag(e) in ("rect", "path", "polygon", "circle", "ellipse") and element_polylines(e):
                return e
        return None

    def ancestors_matrix(self, g, target, m):
        """Transform of `target` relative to g's matrix m (walks down the subtree)."""
        def find(e, mm):
            mm = mul(mm, parse_transform(e.get("transform"))) if e is not g else mm
            if tag(e) == "svg" and e is not g: mm = mul(mm, viewbox_matrix(e))
            if e is target: return mm
            for c in e:
                r = find(c, mm)
                if r: return r
        return find(g, m) or m

    @staticmethod
    def lineage(g, target):
        """Ancestors of target below g (empty when target is not inside g)."""
        def find(e, acc):
            if e is target: return acc
            for c in e:
                r = find(c, acc + [e])
                if r is not None: return r
        return find(g, []) or []

    def label_in(self, g):
        for e in g.iter():
            if tag(e) == "foreignObject": return text_of(e)
        texts = [text_of(e) for e in g.iter() if tag(e) == "text"]
        return "\n".join(t for t in texts if t)

    def dash_of(self, props, el=None):
        da = (props.get("stroke-dasharray") or "").strip()
        cls = classes(el) if el is not None else []
        if "edge-pattern-dotted" in cls: return "3"
        if "edge-pattern-dashed" in cls: return "2"
        if el is not None and "edge" in " ".join(cls) and da: return "1"      # Mermaid's animation dash on solid edges
        if not da or da in ("none", "0"): return "1"
        parts = [float(x) for x in re.findall(NUM, da)]
        return "3" if parts and max(parts) <= 2.5 else "2"

    # -- emitters
    def emit_cluster(self, g, m):
        rect = next((e for e in g.iter() if tag(e) == "rect"), None)
        if rect is None: return
        rm = self.ancestors_matrix(g, rect, m)
        x, y, w, h = self.page_bbox(element_polylines(rect), rm)
        props = {**self.cluster_def, **self.class_style(g), **own_style(rect)}
        inh = {}
        fill, line = colour(props.get("fill"), inh, self.gradients), colour(props.get("stroke"), inh, self.gradients)
        text = self.label_in(g)
        opts = {"valign": 0, "TopMargin": 0.04, "bold": self.cluster_bold, "size_px": self.base_size, "color": colour(css_find(self.css, ".cluster-label", "text").get("fill"), {}, {}) or self.label_col}
        self.v.shapes.append(self.v.shape(self.v.nid(), x, y, w, h, [self.v.geom_rect(nofill=fill is None, noline=line is None)], fill, line,
                                          num(props.get("stroke-width"), 1), self.dash_of(props), text or None, opts))

    def node_key(self, g):
        i = re.sub(r"^mmd-[0-9a-f]+-", "", g.get("id") or "")
        i = re.sub(r"^(flowchart|state|service|junction)-", "", i)
        return re.sub(r"-\d+$", "", i)

    def subtree_bbox(self, g, m):
        """Union of the drawn primitives (and text estimates) below g, in page inches: (x, y, w, h) or None."""
        pts = []
        def walk(e, mm, first):
            t = tag(e)
            if t in SKIP: return
            if not first:
                mm = mul(mm, parse_transform(e.get("transform")))
                if t == "svg": mm = mul(mm, viewbox_matrix(e))
            if t in ("rect", "circle", "ellipse", "polygon", "polyline", "line", "path"):
                polys = element_polylines(e)
                if polys and not (e.get("fill") in ("none", "transparent") and (e.get("stroke") in (None, "none"))):
                    pts.extend(q for _, poly in self.page_pts(polys, mm) for q in poly)
            elif t == "foreignObject":
                w_px, h_px = num(e.get("width")), num(e.get("height"))
                pts.extend(q for _, poly in self.page_pts([(True, [(0, 0), (w_px, 0), (w_px, h_px), (0, h_px)])], mm) for q in poly)
            elif t == "text":
                txt = text_of(e); size = self.base_size
                if txt:
                    w_px = max(len(l) for l in txt.split("\n")) * size * 0.62 + 12; h_px = size * 1.35 * len(txt.split("\n"))
                    x0, top = num(e.get("x")), text_baseline(e, size) - size
                    pts.extend(q for _, poly in self.page_pts([(True, [(x0 - w_px/2, top), (x0 + w_px/2, top), (x0 + w_px/2, top + h_px), (x0 - w_px/2, top + h_px)])], mm) for q in poly)
            for c in e: walk(c, mm, False)
        walk(g, m, True)
        if not pts: return None
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)

    def emit_node(self, g, m, inh):
        shp = self.first_shape(g)
        if shp is None: return
        sm = self.ancestors_matrix(g, shp, m)
        polys = self.page_pts(element_polylines(shp), sm)
        x, y, w, h = self.page_bbox(element_polylines(shp), sm)
        # the "neo" look draws fill and outline as separate paths: take the first explicit fill and the first real stroke
        props = {**self.node_def, **self.class_style(g)}
        for e in g.iter():
            if tag(e) in ("rect", "path", "polygon", "circle", "ellipse") and not any(tag(a) == "foreignObject" for a in self.lineage(g, e)):
                s = own_style(e)
                for k in ("fill", "stroke", "stroke-width"):       # dash comes from the class, not from the look's helper paths
                    if s.get(k) not in (None, "none", "0", "transparent") and f"_{k}" not in props: props[k] = s[k]; props[f"_{k}"] = 1
        fill, line = colour(props.get("fill"), inh, self.gradients), colour(props.get("stroke"), inh, self.gradients)
        if "fill" not in props: fill = "#ffffff"
        text = self.label_in(g); sid = self.v.nid(); self.nodes[self.node_key(g)] = (sid, (x, y, max(w, 0.01), max(h, 0.01)))
        opts = {"size_px": num(props.get("font-size"), self.base_size) or self.base_size, "color": colour(self.class_style(g).get("color"), {}, {}) or self.label_col}
        t = tag(shp); rounding = 0.0; geom = None
        if t == "rect":
            rounding = num(shp.get("rx")) * scale_of(sm) / PX
        elif t in ("circle", "ellipse"):
            geom = self.v.geom_ellipse(w, h, nofill=fill is None, noline=line is None)
        else:
            outer = max((poly for closed, poly in polys if closed or len(poly) > 2), key=len, default=None)
            ratio = area(outer) / (w * h) if outer and w * h > 0 else 0
            has_curves = bool(re.search(r"[CcSsQqAa]", shp.get("d") or "")) if t == "path" else False
            if has_curves and ratio >= 0.9:
                rounding = min(math.sqrt(max(0.0, w*h - area(outer)) / (4 - math.pi)), min(w, h) / 2)
            elif has_curves and 0.72 <= ratio < 0.9 and abs(w - h) / max(w, h) < 0.35:
                geom = self.v.geom_ellipse(w, h, nofill=fill is None, noline=line is None)
            elif outer:
                local = [(px - x, py - y) for px, py in outer]
                geom = self.v.geom_poly(local, w, h, True, nofill=fill is None, noline=line is None)
        if geom is None: geom = self.v.geom_rect(nofill=fill is None, noline=line is None)
        self.v.shapes.append(self.v.shape(sid, x, y, w, h, [geom], fill, line, num(props.get("stroke-width"), 1), self.dash_of(props), text, opts, rounding=rounding))

    def emit_icon_node(self, g, m, inh):
        """Icon node (flowchart `@{ icon: … }`) or architecture service: a group of the icon's vector paths with the label
        beneath. The outer box is Mermaid's transparent hit path when present, else the union of what is drawn."""
        boxes = [e for e in g.iter() if tag(e) == "path" and (e.get("fill") in ("transparent", "none")) and e.get("d")]
        box = max(boxes, key=lambda e: bbox(element_polylines(e))[2] * bbox(element_polylines(e))[3]) if boxes else None
        bb = self.page_bbox(element_polylines(box), self.ancestors_matrix(g, box, m)) if box is not None else self.subtree_bbox(g, m)
        if bb is None: return
        x, y, w, h = bb
        sid = self.v.nid()
        text = self.label_in(g)
        fo = next((e for e in g.iter() if tag(e) == "foreignObject"), None)
        need = (num(fo.get("width")) * 1.2 / PX + 0.1) if fo is not None else ((max(len(l) for l in text.split("\n")) * self.base_size * 0.62 + 16) / PX if text else 0)
        if need > w: x, w = x - (need - w) / 2, need      # room for the label so Visio does not wrap it
        self.nodes[self.node_key(g)] = (sid, (x, y, max(w, 0.01), max(h, 0.01)))
        children = []                       # card (form: rounded) and the icon's own vector paths, in group coordinates
        for child in g:
            if tag(child) == "g" and "label" in classes(child): continue
            self.walk_generic(child, m, inh, sink=children, origin=(x, y), skip=(box,) if box is not None else ())
        opts = {"valign": 2, "size_px": self.base_size, "color": self.label_col, "BottomMargin": 0.0, "LeftMargin": 0.0, "RightMargin": 0.0}
        geom = self.v.geom_rect(nofill=True, noline=True)
        self.v.shapes.append(self.v.shape(sid, x, y, w, h, [geom], None, None, 1, "0", text or None, opts, kind="Group", children="".join(children)))

    def emit_edge_label(self, g, m):
        fo = next((e for e in g.iter() if tag(e) == "foreignObject"), None)
        if fo is None: return
        fm = self.ancestors_matrix(g, fo, m)
        w_px, h_px = num(fo.get("width")), num(fo.get("height"))
        x, y, w, h = self.page_bbox([(True, [(0, 0), (w_px, 0), (w_px, h_px), (0, h_px)])], fm)
        text = text_of(fo)
        if not text: return
        pad = 0.04
        if self.pill_line:
            geom = self.v.geom_rect(); fill, line, rounding = "#ffffff", self.pill_line, min(w, h) / 2 + pad
            opts = {"size_px": self.base_size, "color": self.pill_line, "bold": True}
        else:
            geom = self.v.geom_rect(noline=True); fill, line, rounding = "#ffffff", None, 0
            opts = {"size_px": self.base_size, "color": self.label_col}
        self.v.shapes.append(self.v.shape(self.v.nid(), x - pad, y - pad, w + 2*pad, h + 2*pad, [geom], fill, line, 1, "1", text, opts, rounding=rounding))

    def emit_connector(self, el, m, inh):
        polys = self.page_pts(element_polylines(el), m)
        pts = [p for _, poly in polys for p in poly]
        if len(pts) < 2: return
        props = {**self.edge_def, **inherit(inh, el, self.css)}
        col = colour(props.get("stroke"), inh, self.gradients) or "#000000"
        weight = min(num(props.get("stroke-width"), 1), 2.5) * (2 if "edge-thickness-thick" in classes(el) else 1)
        begin_arrow = bool(el.get("marker-start")); end_arrow = bool(el.get("marker-end"))
        # architecture diagrams draw the arrowhead as a sibling <polygon class="arrow"> (skipped in walk)
        if any(tag(s) == "polygon" and "arrow" in classes(s) for s in self.parent.get(el, [])): end_arrow = True
        key = re.sub(r"_\d+$", "", re.sub(r"^L[_-]", "", el.get("data-id") or re.sub(r"^mmd-[0-9a-f]+-", "", el.get("id") or "")))
        # edges precede nodes in Mermaid's SVG, so glue targets are resolved after the walk (see run)
        self.pending.append((len(self.v.shapes), self.v.nid(), pts, col, weight, self.dash_of(props, el), begin_arrow, end_arrow, key))
        self.v.shapes.append("")

    def nearest_node(self, pt, tol=0.2):
        """Node whose box the point touches (within tol inches) — used when the edge id does not encode its ends."""
        best = None
        for sid, (x, y, w, h) in self.nodes.values():
            dx = max(x - pt[0], 0, pt[0] - (x + w)); dy = max(y - pt[1], 0, pt[1] - (y + h))
            d = math.hypot(dx, dy)
            if d <= tol and (best is None or d < best[0]): best = (d, (sid, (x, y, w, h)))
        return best[1] if best else None

    def resolve_connectors(self):
        for idx, sid, pts, col, weight, dash, ba, ea, key in self.pending:
            src = dst = None
            for i in [k for k, ch in enumerate(key) if ch in "_-"]:          # Mermaid default ids: L_<src>_<dst>_n
                a, b = key[:i], key[i + 1:]
                if a in self.nodes and b in self.nodes: src, dst = self.nodes[a], self.nodes[b]; break
            if src is None: src = self.nearest_node(pts[0])                  # user edge ids (A e1@--> B): by geometry
            if dst is None: dst = self.nearest_node(pts[-1])
            self.v.shapes[idx] = self.v.connector(sid, pts, col, weight, dash, ba, ea, src, dst)
        self.v.shapes = [s for s in self.v.shapes if s]

    def emit_text(self, el, m, inh):
        text = text_of(el)
        if not text: return
        props = inherit(inh, el, self.css)
        size = num(props.get("font-size"), self.base_size) * scale_of(m) or self.base_size
        anchor = props.get("text-anchor", "start")
        x0, y0 = apply(m, (num(el.get("x")), text_baseline(el, size / scale_of(m))))
        # rules written for the inner tspans (Mermaid: `text.actor>tspan{fill:…}`) decide the colour
        props.update({k: v for k, v in css_props(self.css, ET.Element("tspan"), set(props.get("_anc", ())) | set(classes(el))).items() if k in ("fill", "font-weight")})
        lines = text.split("\n")
        w_px = max(len(l) for l in lines) * size * 0.62 + 12; h_px = size * 1.35 * len(lines)
        left = x0 - (w_px / 2 if anchor == "middle" else w_px - 6 if anchor == "end" else 6)
        x, y, w, h = self.v.x(left), self.v.y(y0 + size * 0.35), w_px / PX, h_px / PX
        col = colour(props.get("fill"), inh, self.gradients) or "#000000"
        opts = {"size_px": size, "color": col, "halign": {"middle": 1, "end": 2}.get(anchor, 0), "bold": props.get("font-weight") in ("bold", "700"), "LeftMargin": 0.0, "RightMargin": 0.0}
        self.v.shapes.append(self.v.shape(self.v.nid(), x, y, w, h, [self.v.geom_rect(nofill=True, noline=True)], None, None, 1, "0", text, opts))

    def emit_fo_text(self, el, m, inh):
        text = text_of(el)
        if not text: return
        w_px, h_px = num(el.get("width")), num(el.get("height"))
        x, y, w, h = self.page_bbox([(True, [(0, 0), (w_px, 0), (w_px, h_px), (0, h_px)])], m)
        pad = 0.06
        opts = {"size_px": num(inh.get("font-size"), self.base_size) or self.base_size, "color": self.label_col, "LeftMargin": 0.0, "RightMargin": 0.0}
        self.v.shapes.append(self.v.shape(self.v.nid(), x - pad, y, w + 2*pad, h, [self.v.geom_rect(nofill=True, noline=True)], None, None, 1, "0", text, opts))

    def emit_generic(self, el, m, inh, sink=None, origin=None):
        polys = element_polylines(el)
        if not polys: return
        props = inherit(inh, el, self.css)
        fill = colour(props.get("fill", "#000000"), inh, self.gradients)
        line = colour(props.get("stroke"), inh, self.gradients)
        if tag(el) in ("line", "polyline") and line is None: line = "#000000"
        if tag(el) in ("line", "polyline"): fill = None
        if fill is None and line is None: return
        pp = self.page_pts(polys, m)
        x, y, w, h = self.page_bbox(polys, m)
        if w < 1e-4 and h < 1e-4: return
        if origin: x, y = x - origin[0], y - origin[1]
        w, h = max(w, 0.01), max(h, 0.01)
        geoms = []
        for ix, (closed, poly) in enumerate(pp):
            local = [(px - (x + (origin[0] if origin else 0)), py - (y + (origin[1] if origin else 0))) for px, py in poly]
            geoms.append(self.v.geom_poly(local, w, h, closed, ix=ix, nofill=fill is None, noline=line is None))   # SVG fills open paths too
        weight = num(props.get("stroke-width"), 1) * scale_of(m)
        opacity = num(props.get("opacity"), 1) * num(props.get("fill-opacity"), 1)
        xml = self.v.shape(self.v.nid(), x, y, w, h, geoms, fill, line, weight, self.dash_of(props), transparency=max(0.0, min(1.0, 1 - opacity)))
        (sink if sink is not None else self.v.shapes).append(xml)

    def emit_generic_group(self, g, m, inh):
        for c in g: self.walk(c, m, inh)

    def walk_generic(self, el, m, inh, sink, origin, skip=()):
        t = tag(el)
        if t in SKIP or el in skip: return
        m = mul(m, parse_transform(el.get("transform")))
        if t == "svg": m = mul(m, viewbox_matrix(el))
        inh = inherit(inh, el, self.css)
        if t in ("rect", "circle", "ellipse", "polygon", "polyline", "line", "path"): self.emit_generic(el, m, inh, sink, origin)
        elif t in ("foreignObject", "text"): return
        else:
            for c in el: self.walk_generic(c, m, inh, sink, origin, skip)

    EDGE_CLASSES = {"flowchart-link", "transition", "relation", "edge", "edge-path", "messageLine0", "messageLine1", "er", "relationshipLine"}

    def walk(self, el, m, inh, edges=False):
        t = tag(el)
        if t in SKIP: return
        m = mul(m, parse_transform(el.get("transform")))
        if t == "svg" and el is not self.root: m = mul(m, viewbox_matrix(el))
        inh = inherit(inh, el, self.css)
        cls = classes(el)
        if t == "g":
            if "cluster" in cls: return self.emit_cluster(el, m)
            if "node" in cls: return self.emit_node(el, m, inh)
            if {"icon-shape", "image-shape", "architecture-service", "architecture-junction"} & set(cls): return self.emit_icon_node(el, m, inh)
            if "edgeLabel" in cls: return self.emit_edge_label(el, m)
            edges = edges or bool({"edgePaths", "edges", "transitions", "relations", "architecture-edges"} & set(cls))
            for c in el: self.walk(c, m, inh, edges)
            return
        if t in ("path", "line") and (edges or self.EDGE_CLASSES & set(cls) or (t == "line" and (el.get("marker-end") or el.get("marker-start")))):
            return self.emit_connector(el, m, inh)
        if t == "polygon" and "arrow" in cls and any(tag(s) in ("path", "line") and self.EDGE_CLASSES & set(classes(s)) for s in self.parent.get(el, [])):
            return                                   # drawn as the connector's arrowhead
        if t in ("rect", "circle", "ellipse", "polygon", "polyline", "line", "path"): return self.emit_generic(el, m, inh)
        if t == "text": return self.emit_text(el, m, inh)
        if t == "foreignObject": return self.emit_fo_text(el, m, inh)
        for c in el: self.walk(c, m, inh, edges)

    def run(self, out, title):
        # clusters first (background), then everything else in document order: edges before nodes so lines sit under boxes
        root_m = (1, 0, 0, 1, -self.vb[0], -self.vb[1])
        self.walk(self.root, root_m, {})
        self.resolve_connectors()
        self.v.write(out, title)
        return len(self.v.shapes), len(self.v.connects)


def convert(svg_path, vsdx_path, title=None):
    root = ET.parse(svg_path).getroot()
    conv = Converter(root)
    return conv.run(vsdx_path, title or re.sub(r"\.svg$", "", svg_path.replace("\\", "/").rsplit("/", 1)[-1]))


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    n, c = convert(sys.argv[1], sys.argv[2])
    print(f"wrote {sys.argv[2]}: {n} shape(s), {c} glue point(s)")
