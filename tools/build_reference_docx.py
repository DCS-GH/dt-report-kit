#!/usr/bin/env python3
"""Kit development tool: (re)generate skills/dt-report-kit/assets/report-assets/dt-reference.docx, the Word reference that
gives every .docx the Telekom Scale look (same tokens as scale-report.css).

  python tools/build_reference_docx.py [--scale <dir containing dist/scale-components.css>]

Colours are read from the vendored Scale CSS when --scale is given (light mode), otherwise from the built-in token table
below (resolved from @telekom/scale-components 3.x). Starts from pandoc's own reference.docx so every pandoc style exists,
then overrides styles, fonts, page setup, header and footer. The header/footer carry {{PLACEHOLDERS}} that
scripts/docxlib.py fills per document (app name, subtitle, author, classification, org, date).
Projects never run this; they receive the generated file through dtkit init/upgrade.
"""
import io, os, re, struct, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "skills", "dt-report-kit", "assets", "report-assets")
OUT = os.path.join(ASSETS, "dt-reference.docx")

FONT = "TeleNeo Office"          # DT corporate Office font; Word substitutes FALLBACK where it is not installed
FALLBACK = "Arial"
MONO = "Consolas"

TOKENS = {  # --telekom-color-* (light) -> hex
    "primary-standard": "e20074", "text-and-icon-standard": "000000", "text-and-icon-additional": "595959",
    "text-and-icon-white-standard": "ffffff", "text-and-icon-link-standard": "2238df",
    "background-surface-subtle": "efeff0", "background-canvas-subtle": "fbfbfb", "ui-faint": "dfdfe1", "ui-subtle": "efeff0",
    "ui-border-standard": "8f8f8f", "ui-extra-strong": "242426",
    "functional-success-subtle": "ccf0e1", "text-and-icon-on-subtle-success": "00774b",
    "functional-warning-subtle": "fee2d0", "text-and-icon-on-subtle-warning": "b63d00",
    "functional-danger-subtle": "fad2cf", "text-and-icon-on-subtle-danger": "c30a03",
    "functional-informational-subtle": "d3d7f9", "text-and-icon-on-subtle-informational": "2238df",
    "functional-informational-standard": "2238df",
    "additional-violet-subtle": "e4dbfb", "text-and-icon-on-subtle-violet": "6c3bdb",
}
PRIMARY_SUBTLE = "fdf0f7"        # the single literal also used by scale-report.css (.plain-language fallback)


def blend_on_white(rgba):
    m = re.match(r"hsla?\(\s*0\s*,\s*0%\s*,\s*(\d+)%\s*,\s*([\d.]+)\s*\)", rgba)
    if not m: return None
    l, a = int(m.group(1)) / 100 * 255, float(m.group(2))
    v = round(l * a + 255 * (1 - a)); return f"{v:02x}" * 3


def load_tokens(scale_dir):
    css = open(os.path.join(scale_dir, "dist", "scale-components.css"), encoding="utf-8").read()
    for k in TOKENS:
        m = re.search(rf"--telekom-color-{re.escape(k)}\s*:\s*([^;]+);", css)
        if not m: continue
        v = m.group(1).strip()
        hexv = v[1:].lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", v) else blend_on_white(v)
        if hexv: TOKENS[k] = hexv


def T(k): return TOKENS[k].upper()


# ---------- styles ----------
def rpr(size=None, color=None, bold=False, italic=False, caps=False, font=None, shd=None, spacing=None, u=False):
    s = ""
    if font: s += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>'
    if bold: s += "<w:b/><w:bCs/>"
    if italic: s += "<w:i/><w:iCs/>"
    if caps: s += "<w:caps/>"
    if color: s += f'<w:color w:val="{color}"/>'
    if spacing: s += f'<w:spacing w:val="{spacing}"/>'
    if size: s += f'<w:sz w:val="{int(size * 2)}"/><w:szCs w:val="{int(size * 2)}"/>'
    if u: s += '<w:u w:val="single"/>'
    if shd: s += f'<w:shd w:val="clear" w:color="auto" w:fill="{shd}"/>'
    return f"<w:rPr>{s}</w:rPr>" if s else ""


def border(side, sz, color, space=0): return f'<w:{side} w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color}"/>'


def border_block(side, sz, color, space): return "<w:pBdr>" + border(side, sz, color, space) + "</w:pBdr>"


def pstyle(sid, name, based="Normal", nxt=None, ppr="", r="", outline=None, qformat=True):
    b = f'<w:basedOn w:val="{based}"/>' if based else ""
    nx = f'<w:next w:val="{nxt}"/>' if nxt else ""
    ol = f'<w:outlineLvl w:val="{outline}"/>' if outline is not None else ""
    q = "<w:qFormat/>" if qformat else ""
    return f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>{b}{nx}{q}<w:pPr>{ppr}{ol}</w:pPr>{r}</w:style>'


def cstyle(sid, name, r, based="DefaultParagraphFont"):
    return f'<w:style w:type="character" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="{based}"/>{r}</w:style>'


def sp(before=0, after=0, line=None):
    ln = f' w:line="{line}" w:lineRule="auto"' if line else ""
    return f'<w:spacing w:before="{before}" w:after="{after}"{ln}/>'


def shd(fill): return f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'


def styles_xml():
    P, TXT, ADD, FAINT = T("primary-standard"), T("text-and-icon-standard"), T("text-and-icon-additional"), T("ui-faint")
    S = []
    S.append(pstyle("Normal", "Normal", based=None, ppr=sp(0, 120, 276), r=rpr(10.5, TXT)))
    S.append(pstyle("BodyText", "Body Text", ppr=sp(0, 140, 276)))
    S.append(pstyle("FirstParagraph", "First Paragraph", based="BodyText", nxt="BodyText"))
    S.append(pstyle("Compact", "Compact", based="BodyText", ppr=sp(20, 40)))
    S.append(pstyle("Kicker", "Kicker", nxt="Title", ppr=sp(0, 80), r=rpr(9, P, bold=True, caps=True, spacing=10)))
    S.append(pstyle("Title", "Title", nxt="Subtitle", ppr=sp(0, 80, 240) + "<w:keepNext/>", r=rpr(26, TXT, bold=True)))
    S.append(pstyle("Subtitle", "Subtitle", based="Title", nxt="DocMeta", ppr=sp(0, 160, 260), r='<w:rPr><w:b w:val="0"/><w:bCs w:val="0"/>'
                    f'<w:color w:val="{ADD}"/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr>'))
    S.append(pstyle("DocMeta", "Doc Meta", nxt="BodyText", ppr=sp(80, 240) + border_block("bottom", 6, FAINT, 12), r=rpr(9)))
    S.append(pstyle("Author", "Author", nxt="Date", ppr=sp(0, 0), r=rpr(9, ADD)))
    S.append(pstyle("Date", "Date", nxt="BodyText", ppr=sp(0, 160), r=rpr(9, ADD)))
    S.append(pstyle("Abstract", "Abstract", nxt="BodyText", ppr=sp(120, 240), r=rpr(10, ADD)))
    heads = [(1, 20, ""), (2, 15, border_block("bottom", 6, FAINT, 4)), (3, 12.5, ""), (4, 10.5, ""), (5, 10.5, ""), (6, 10.5, "")]
    for lvl, size, extra in heads:
        S.append(pstyle(f"Heading{lvl}", f"heading {lvl}", nxt="BodyText", outline=lvl - 1,
                        ppr=sp(360 if lvl <= 2 else 240, 120, 240) + "<w:keepNext/><w:keepLines/>" + extra,
                        r=rpr(size, TXT, bold=lvl < 6, italic=(lvl == 6))))
    S.append(pstyle("TOCHeading", "TOC Heading", based="Heading1", nxt="BodyText", ppr=sp(240, 120) + '<w:outlineLvl w:val="9"/>', r=rpr(15, TXT, bold=True)))
    for i in range(1, 4):
        S.append(pstyle(f"TOC{i}", f"toc {i}", nxt="BodyText", qformat=False, ppr=sp(0, 40) + f'<w:ind w:left="{(i - 1) * 240}"/>', r=rpr(10)))
    S.append(pstyle("BlockText", "Block Text", based="BodyText", nxt="BodyText",
                    ppr=sp(80, 80) + border_block("left", 24, T("functional-informational-standard"), 8)
                    + shd(T("functional-informational-subtle")) + '<w:ind w:left="170" w:right="113"/>'))
    box4 = lambda sz, color, space: "<w:pBdr>" + "".join(border(s, sz, color, space) for s in ("top", "left", "bottom", "right")) + "</w:pBdr>"
    S.append(pstyle("SourceCode", "Source Code", nxt="BodyText", qformat=False,
                    ppr=sp(80, 160, 240) + box4(4, FAINT, 6) + shd(T("background-surface-subtle")) + '<w:ind w:left="113" w:right="113"/>',
                    r=rpr(9, TXT, font=MONO)))
    pl_box = box4(8, P, 10) + shd(PRIMARY_SUBTLE.upper()) + '<w:ind w:left="227" w:right="227"/>'
    S.append(pstyle("PlainLanguage", "Plain Language", based="BodyText", ppr=sp(0, 100) + pl_box))
    S.append(pstyle("PlainLanguageTitle", "Plain Language Title", based="PlainLanguage", nxt="PlainLanguage",
                    ppr=sp(240, 80) + "<w:keepNext/>" + pl_box, r=rpr(13, P, bold=True)))
    S.append(pstyle("PlainLanguageNote", "Plain Language Note", based="PlainLanguage", ppr=sp(0, 360) + pl_box, r=rpr(8, ADD)))
    S.append(pstyle("Caption", "caption", ppr=sp(60, 200), r=rpr(9, ADD)))
    S.append(pstyle("ImageCaption", "Image Caption", based="Caption", r=rpr(9, ADD)))
    S.append(pstyle("TableCaption", "Table Caption", based="Caption", r=rpr(9, ADD)))
    S.append(pstyle("Figure", "Figure", ppr=sp(120, 120) + '<w:jc w:val="center"/>'))
    S.append(pstyle("CaptionedFigure", "Captioned Figure", based="Figure", ppr='<w:keepNext/>'))
    S.append(pstyle("FootnoteText", "footnote text", qformat=False, ppr=sp(0, 40), r=rpr(8.5, ADD)))
    S.append(pstyle("Header", "header", qformat=False, ppr=sp(0, 0, 240), r=rpr(8.5)))
    S.append(pstyle("Footer", "footer", qformat=False, ppr=sp(0, 0, 240), r=rpr(8)))
    S.append(cstyle("BodyTextChar", "Body Text Char", rpr(10.5)))
    S.append(cstyle("VerbatimChar", "Verbatim Char", rpr(9, TXT, font=MONO, shd=T("background-surface-subtle"))))
    S.append(cstyle("Hyperlink", "Hyperlink", rpr(color=T("text-and-icon-link-standard"), u=True)))
    S.append(cstyle("FootnoteReference", "Footnote Reference", '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'))
    S.append(cstyle("Chip", "Chip", rpr(9, TXT, bold=True, shd=T("ui-subtle"))))
    S.append(cstyle("ChipPrimary", "Chip Primary", rpr(9, T("text-and-icon-white-standard"), bold=True, shd=P)))
    badges = {"Pass": ("functional-success-subtle", "text-and-icon-on-subtle-success"), "Partial": ("functional-warning-subtle", "text-and-icon-on-subtle-warning"),
              "Fail": ("functional-danger-subtle", "text-and-icon-on-subtle-danger"), "Blocked": ("functional-informational-subtle", "text-and-icon-on-subtle-informational"),
              "Inconclusive": ("ui-subtle", "text-and-icon-additional"), "Ns": ("additional-violet-subtle", "text-and-icon-on-subtle-violet"),
              "Notrun": ("ui-faint", "text-and-icon-additional")}
    for k, (bg, fg) in badges.items():
        S.append(cstyle(f"Badge{k}", f"Badge {k}", rpr(8.5, T(fg), bold=True, shd=T(bg))))
    S.append('<w:style w:type="table" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/><w:qFormat/>'
             f'<w:pPr>{sp(40, 40, 240)}</w:pPr>{rpr(9)}'
             '<w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblBorders>' + border("bottom", 4, FAINT) + border("insideH", 4, FAINT) + '</w:tblBorders>'
             '<w:tblCellMar><w:top w:w="57" w:type="dxa"/><w:left w:w="113" w:type="dxa"/><w:bottom w:w="57" w:type="dxa"/><w:right w:w="113" w:type="dxa"/></w:tblCellMar></w:tblPr>'
             '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:bCs/></w:rPr><w:tblPr/><w:trPr><w:tblHeader/></w:trPr>'
             f'<w:tcPr><w:tcBorders>{border("bottom", 6, T("ui-border-standard"))}</w:tcBorders>{shd(T("background-surface-subtle"))}</w:tcPr></w:tblStylePr>'
             '</w:style>')
    return S


def patch_styles(xml):
    defaults = ('<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:asciiTheme="minorHAnsi" w:hAnsiTheme="minorHAnsi" w:eastAsiaTheme="minorHAnsi" w:cstheme="minorBidi"/>'
                f'<w:color w:val="{T("text-and-icon-standard")}"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault>'
                f'<w:pPrDefault><w:pPr>{sp(0, 120, 276)}</w:pPr></w:pPrDefault></w:docDefaults>')
    xml = re.sub(r"<w:docDefaults>.*?</w:docDefaults>", defaults, xml, flags=re.S)
    for st in styles_xml():
        sid = re.search(r'w:styleId="([^"]+)"', st).group(1)
        xml = re.sub(rf'<w:style\b[^>]*w:styleId="{sid}"[^>]*>.*?</w:style>', "", xml, flags=re.S)
        xml = xml.replace("</w:styles>", st + "</w:styles>")
    return xml


def patch_theme(xml):
    xml = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*', rf"\g<1>{FONT}", xml)
    xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', rf"\g<1>{FONT}", xml)
    xml = re.sub(r'(<a:accent1>\s*<a:srgbClr val=")[0-9A-Fa-f]{6}', rf"\g<1>{T('primary-standard')}", xml)
    xml = re.sub(r'(<a:hlink>\s*<a:srgbClr val=")[0-9A-Fa-f]{6}', rf"\g<1>{T('text-and-icon-link-standard')}", xml)
    return xml


def patch_fonts(xml):
    entry = (f'<w:font w:name="{FONT}"><w:altName w:val="{FALLBACK}"/><w:panose1 w:val="020B0604020202020204"/>'
             '<w:charset w:val="00"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font>')
    xml = re.sub(rf'<w:font w:name="{re.escape(FONT)}">.*?</w:font>', "", xml, flags=re.S)
    return xml.replace("</w:fonts>", entry + "</w:fonts>")


# ---------- header / footer ----------
def png_size(path):
    with open(path, "rb") as f: head = f.read(24)
    return struct.unpack(">II", head[16:24])


def inline_img(rid, path, height_cm, pid):
    w, h = png_size(path); cy = int(height_cm * 360000); cx = int(cy * w / h)
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{pid}" name="logo{pid}"/><a:graphic>'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{pid}" name="logo{pid}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')


NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
TEXT_W = 11906 - 2 * 1134  # A4 width minus 2 cm margins (twips)


def run(text, size, color=None, bold=False):
    return f'<w:r>{rpr(size, color, bold=bold)}<w:t xml:space="preserve">{text}</w:t></w:r>'


def header_xml(logo):
    ADD, FAINT = T("text-and-icon-additional"), T("ui-faint")

    def cell(w, body, jc="left"):
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="Header"/><w:jc w:val="{jc}"/></w:pPr>{body}</w:p></w:tc>')
    name = run("{{APPNAME}}", 10, T("text-and-icon-standard"), True) + "<w:r><w:br/></w:r>" + run("{{APPSUBTITLE}}", 8, ADD)
    meta = run("{{AUTHOR}}", 8, ADD) + "<w:r><w:br/></w:r>" + run("{{CLASSIFICATION}}", 8, ADD)
    cols = (700, TEXT_W - 700 - 3200, 3200)
    grid = "".join(f'<w:gridCol w:w="{c}"/>' for c in cols)
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {NS}>'
            f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_W}" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>{border("bottom", 4, FAINT)}</w:tblBorders>'
            '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="113" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            f'<w:tblGrid>{grid}</w:tblGrid><w:tr>'
            + cell(cols[0], inline_img("rIdLogo", logo, 0.8, 901)) + cell(cols[1], name) + cell(cols[2], meta, "right")
            + '</w:tr></w:tbl><w:p><w:pPr><w:pStyle w:val="Header"/><w:spacing w:after="0"/><w:rPr><w:sz w:val="8"/></w:rPr></w:pPr></w:p></w:hdr>')


def footer_xml(logo):
    W = T("text-and-icon-white-standard"); fill = T("ui-extra-strong")

    def fld(instr):
        return (f'<w:r>{rpr(8, W)}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rpr(8, W)}<w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
                f'<w:r>{rpr(8, W)}<w:fldChar w:fldCharType="separate"/></w:r>{run("1", 8, W)}<w:r>{rpr(8, W)}<w:fldChar w:fldCharType="end"/></w:r>')
    box = "".join(border(s, 4, fill, 4) for s in ("top", "left", "bottom", "right"))
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}>'
            f'<w:p><w:pPr><w:pStyle w:val="Footer"/><w:pBdr>{box}</w:pBdr>{shd(fill)}'
            f'<w:tabs><w:tab w:val="right" w:pos="{TEXT_W - 120}"/></w:tabs><w:ind w:left="57" w:right="57"/></w:pPr>'
            + inline_img("rIdLogo", logo, 0.45, 902)
            + run("   {{ORG}} · Classification: {{CLASSIFICATION}} · Generated {{DATE}}", 8, W)
            + f'<w:r>{rpr(8, W)}<w:tab/></w:r>' + run("Page ", 8, W) + fld("PAGE") + run(" of ", 8, W) + fld("NUMPAGES")
            + '</w:p></w:ftr>')


REL = '<Relationship Id="{id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{t}" Target="{target}"/>'


def main():
    if "--scale" in sys.argv: load_tokens(sys.argv[sys.argv.index("--scale") + 1])
    base = subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], capture_output=True, check=True).stdout
    zin = zipfile.ZipFile(io.BytesIO(base))
    files = {n: zin.read(n) for n in zin.namelist()}
    brand = os.path.join(ASSETS, "brand")
    files["word/styles.xml"] = patch_styles(files["word/styles.xml"].decode("utf-8")).encode("utf-8")
    files["word/theme/theme1.xml"] = patch_theme(files["word/theme/theme1.xml"].decode("utf-8")).encode("utf-8")
    files["word/fontTable.xml"] = patch_fonts(files["word/fontTable.xml"].decode("utf-8")).encode("utf-8")
    hdr_logo, ftr_logo = os.path.join(brand, "T_logo_rgb_p.png"), os.path.join(brand, "T_logo_rgb_n.png")
    files["word/header1.xml"] = header_xml(hdr_logo).encode("utf-8")
    files["word/footer1.xml"] = footer_xml(ftr_logo).encode("utf-8")
    files["word/media/dt-logo-header.png"] = open(hdr_logo, "rb").read()
    files["word/media/dt-logo-footer.png"] = open(ftr_logo, "rb").read()

    def rels(target):
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + REL.format(id="rIdLogo", t="image", target=f"media/{target}") + "</Relationships>")
    files["word/_rels/header1.xml.rels"] = rels("dt-logo-header.png").encode("utf-8")
    files["word/_rels/footer1.xml.rels"] = rels("dt-logo-footer.png").encode("utf-8")
    drels = files["word/_rels/document.xml.rels"].decode("utf-8")
    drels = drels.replace("</Relationships>", REL.format(id="rIdDtHeader", t="header", target="header1.xml")
                          + REL.format(id="rIdDtFooter", t="footer", target="footer1.xml") + "</Relationships>")
    files["word/_rels/document.xml.rels"] = drels.encode("utf-8")
    ct = files["[Content_Types].xml"].decode("utf-8")
    if 'Extension="png"' not in ct: ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    ct = ct.replace("</Types>", '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
                    '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    files["[Content_Types].xml"] = ct.encode("utf-8")
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rIdDtHeader"/><w:footerReference w:type="default" r:id="rIdDtFooter"/>'
            '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1531" w:right="1134" w:bottom="1304" w:left="1134" w:header="567" w:footer="454" w:gutter="0"/>'
            '<w:cols w:space="720"/></w:sectPr>')
    doc = files["word/document.xml"].decode("utf-8")
    doc = re.sub(r"<w:sectPr\b.*?</w:sectPr>|<w:sectPr\b[^>]*/>", "", doc, flags=re.S).replace("</w:body>", sect + "</w:body>")
    files["word/document.xml"] = doc.encode("utf-8")
    core = files["docProps/core.xml"].decode("utf-8")
    core = re.sub(r"<dc:title>.*?</dc:title>", "<dc:title>dt-report-kit reference</dc:title>", core)
    core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>dt-report-kit</dc:creator>", core)
    files["docProps/core.xml"] = core.encode("utf-8")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n in ["[Content_Types].xml"] + [n for n in files if n != "[Content_Types].xml"]:
            zi = zipfile.ZipInfo(n, date_time=(2026, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, files[n])
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
