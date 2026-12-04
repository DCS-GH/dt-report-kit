#!/usr/bin/env python3
"""Refresh examples/screenshots/*.png from the built samples.
  python examples/make-screenshots.py            (after the examples build)
HTML pages: headless Chrome or Edge (or set BROWSER). Word previews (word-*.png, page 1 and 2): optional, need
Microsoft Word (Windows, via pywin32 or PowerShell COM) or LibreOffice (soffice) to make a PDF, plus `pip install pymupdf`.
"""
import os, pathlib, shutil, subprocess, sys, tempfile, time, uuid

HERE = pathlib.Path(__file__).resolve().parent
PAGES = {  # page -> (screenshot name, window height)
    "reports/index.html": ("portal.png", 5600),
    "reports/index.html#top": ("portal-top.png", 1000),
    "reports/sample-report.html": ("report.png", 2000),
    "reports/defects/EX-001-lorem-ipsum-defect.html": ("defect.png", 1800),
    "docs/sample-document.html": ("document.png", 1500),
    "reports/00-index.html": ("index.png", 1300),
    "reports/plain-language-guide.html": ("plain-language-guide.png", 2600),
    "reports/kitchen-sink.html": ("kitchen-sink.png", 3000),
    "reports/azure-architecture.html": ("azure-architecture.png", 2400),
    "reports/diagram-styles.html": ("diagram-styles.png", 5000),
    "reports/request-walkthrough.html": ("request-walkthrough.png", 1700),
}
DOCS = {"reports/sample-report.docx": "word-report", "reports/kitchen-sink.docx": "word-kitchen-sink",
        "reports/defects/EX-001-lorem-ipsum-defect.docx": "word-defect", "reports/azure-architecture.docx": "word-azure-architecture"}
CANDIDATES = [os.environ.get("BROWSER"), "chrome", "google-chrome", "chromium", "msedge", "microsoft-edge",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
browser = next((c for c in CANDIDATES if c and (shutil.which(c) or os.path.exists(c))), None)
if not browser: sys.exit("no Chrome/Edge found - set BROWSER to its executable")
if not (HERE / "reports/assets/scale/dist/scale-components.css").exists():
    sys.exit("run the examples build first (python scripts/fetch_scale.py + build-docs) so the pages render with Scale")
out = HERE / "screenshots"; out.mkdir(exist_ok=True)
for page, (name, height) in PAGES.items():
    # fresh profile per page (a shared one hands off to a running instance). Let the browser create it: mkdtemp's
    # owner-only ACL on Windows locks out the sandboxed child processes.
    profile = os.path.join(tempfile.gettempdir(), f"dtkit-shot-{uuid.uuid4().hex}")
    try:
        target = out / name
        if target.exists(): target.unlink()
        subprocess.run([shutil.which(browser) or browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={profile}", f"--window-size=1440,{height}", "--virtual-time-budget=4000",
                        f"--screenshot={target}", (HERE / page.split("#")[0]).as_uri()], check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(240):                     # the Windows launcher can return before the headless child writes the file
            if target.exists() and target.stat().st_size: break
            time.sleep(0.5)
        else: sys.exit(f"no screenshot written for {page}")
        print(f"screenshots/{name}  <-  {page}")
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def docx_to_pdf(docx, pdf):
    if shutil.which("soffice"):
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(pdf.parent), str(docx)], check=True, capture_output=True)
        pathlib.Path(pdf.parent, docx.stem + ".pdf").replace(pdf); return True
    if os.name == "nt":
        ps = (f"$w=New-Object -ComObject Word.Application; $d=$w.Documents.Open('{docx}',$false,$true); $d.Fields.Update()|Out-Null; "
              f"$d.ExportAsFixedFormat('{pdf}',17); $d.Close(0); $w.Quit()")
        return subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True).returncode == 0 and pdf.exists()
    return False


try:
    import pymupdf
except ImportError:
    pymupdf = None
if pymupdf is None: print("Word previews skipped (pip install pymupdf)")
else:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="dtkit-docx-"))
    try:
        for docx, name in DOCS.items():
            pdf = tmp / (name + ".pdf")
            if not docx_to_pdf((HERE / docx).resolve(), pdf): print("Word previews skipped (no Word or LibreOffice)"); break
            with pymupdf.open(pdf) as d:
                for i in range(min(2, len(d))):
                    d[i].get_pixmap(dpi=80).save(str(out / f"{name}-p{i + 1}.png")); print(f"screenshots/{name}-p{i + 1}.png  <-  {docx}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
