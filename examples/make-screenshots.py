#!/usr/bin/env python3
"""Refresh examples/screenshots/*.png from the built sample HTML with headless Chrome or Edge.
  python examples/make-screenshots.py            (after the examples build; needs Chrome/Edge, or set BROWSER)
"""
import os, pathlib, shutil, subprocess, sys, tempfile, time, uuid

HERE = pathlib.Path(__file__).resolve().parent
PAGES = {  # page -> (screenshot name, window height)
    "reports/index.html": ("portal.png", 5600),
    "reports/sample-report.html": ("report.png", 2000),
    "reports/defects/EX-001-lorem-ipsum-defect.html": ("defect.png", 1800),
    "docs/sample-document.html": ("document.png", 1500),
    "reports/00-index.html": ("index.png", 1300),
    "reports/plain-language-guide.html": ("plain-language-guide.png", 2600),
    "reports/kitchen-sink.html": ("kitchen-sink.png", 3000),
}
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
                        f"--screenshot={target}", (HERE / page).as_uri()], check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(240):                     # the Windows launcher can return before the headless child writes the file
            if target.exists() and target.stat().st_size: break
            time.sleep(0.5)
        else: sys.exit(f"no screenshot written for {page}")
        print(f"screenshots/{name}  <-  {page}")
    finally:
        shutil.rmtree(profile, ignore_errors=True)
