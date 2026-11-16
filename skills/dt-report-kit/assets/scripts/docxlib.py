#!/usr/bin/env python3
"""DOCX finishing for dt-report-kit (stdlib only). Called by publish.py after pandoc wrote a .docx:
  - fills the {{PLACEHOLDERS}} in the header/footer that dt-reference.docx carries (app name, subtitle, author,
    classification, org, date) - the Word equivalent of the HTML app bar and dark footer;
  - turns pandoc's title block into the golden-format one: magenta kicker above the title, and the Author/Date lines
    replaced by chips (classification = magenta chip, date and author = grey chips), like .scl-doc-meta in the HTML.
The result is a self-contained .docx: every image, the logos and all styles live inside the file.
"""
import html, re, shutil, tempfile, zipfile


def _esc(s): return html.escape(str(s or ""), quote=False)


def _para(style, body): return f'<w:p><w:pPr><w:pStyle w:val="{style}" /></w:pPr>{body}</w:p>'


def _run(text, rstyle=None):
    rp = f'<w:rPr><w:rStyle w:val="{rstyle}" /></w:rPr>' if rstyle else ""
    return f'<w:r>{rp}<w:t xml:space="preserve">{_esc(text)}</w:t></w:r>'


def _find_para(xml, style):
    m = re.search(rf'<w:p>(?:(?!<w:p>).)*?<w:pStyle w:val="{style}"\s*/>.*?</w:p>', xml, re.S)
    return m


def _title_block(xml, kicker, chips):
    t = _find_para(xml, "Title")
    if not t: return xml
    if kicker: xml = xml[:t.start()] + _para("Kicker", _run(kicker)) + xml[t.start():]
    for st in ("Author", "Date"):
        m = _find_para(xml, st)
        if m: xml = xml[:m.start()] + xml[m.end():]
    chip_runs = ""
    for i, (text, primary) in enumerate((c for c in chips if c[0])):
        if i: chip_runs += _run("  ")
        chip_runs += _run(f"\u00a0{text}\u00a0", "ChipPrimary" if primary else "Chip")
    if chip_runs:
        anchor = _find_para(xml, "Subtitle") or _find_para(xml, "Title")
        xml = xml[:anchor.end()] + _para("DocMeta", chip_runs) + xml[anchor.end():]
    return xml


def finish(path, fields, kicker, chips):
    """fields: APPNAME, APPSUBTITLE, AUTHOR, CLASSIFICATION, ORG, DATE. chips: [(text, is_primary), ...]."""
    tmp = tempfile.mktemp(suffix=".docx")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.match(r"word/(header|footer)\d*\.xml$", item.filename):
                text = data.decode("utf-8")
                for k, v in fields.items(): text = text.replace("{{" + k + "}}", _esc(v))
                data = text.encode("utf-8")
            elif item.filename == "word/document.xml":
                data = _title_block(data.decode("utf-8"), kicker, chips).encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, path)
