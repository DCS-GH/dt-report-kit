# Sample output — every artefact in the golden format

A complete project built with the kit and filled with lorem-ipsum placeholder text. The content is fake; the
**look is the reference**. It's also a working example of a docs root set up with `dtkit.py init` (ADOPTING.md path A).

| Artefact | Source | HTML | Word | Preview |
|---|---|---|---|---|
| Portal (every section type) | [portal.yaml](reports/portal.yaml) + [CSV](data/) | [index.html](reports/index.html) | — | [portal.png](screenshots/portal.png) |
| Technical report (table, badges, code, Mermaid) | [sample-report.md](reports/sample-report.md) | [html](reports/sample-report.html) | [docx](reports/sample-report.docx) | [report.png](screenshots/report.png) |
| Defect record | [EX-001…md](reports/defects/EX-001-lorem-ipsum-defect.md) | [html](reports/defects/EX-001-lorem-ipsum-defect.html) | [docx](reports/defects/EX-001-lorem-ipsum-defect.docx) | [defect.png](screenshots/defect.png) |
| Project document (no front matter) | [sample-document.md](docs/sample-document.md) | [html](docs/sample-document.html) | [docx](docs/sample-document.docx) | [document.png](screenshots/document.png) |
| Index report | [00-index.md](reports/00-index.md) | [html](reports/00-index.html) | [docx](reports/00-index.docx) | [index.png](screenshots/index.png) |
| Plain-language guide (generated) | [plain-language.yaml](reports/plain-language.yaml) | [html](reports/plain-language-guide.html) | [docx](reports/plain-language-guide.docx) | [plain-language-guide.png](screenshots/plain-language-guide.png) |
| Kitchen sink (every Markdown element and badge) | [kitchen-sink.md](reports/kitchen-sink.md) | [html](reports/kitchen-sink.html) | [docx](reports/kitchen-sink.docx) | [kitchen-sink.png](screenshots/kitchen-sink.png) |
| Diagram styles (`dt` · `dt-colour` · `azure`, named classes, icons, what combines) | [diagram-styles.md](reports/diagram-styles.md) | [html](reports/diagram-styles.html) | [docx](reports/diagram-styles.docx) | [diagram-styles.png](screenshots/diagram-styles.png) |
| Azure architecture document (`azure` preset, official icons, architecture-beta, hybrid) | [azure-architecture.md](reports/azure-architecture.md) | [html](reports/azure-architecture.html) | [docx](reports/azure-architecture.docx) | [azure-architecture.png](screenshots/azure-architecture.png) |
| Request walkthrough (animated step player over a diagram; ```` ```walkthrough ```` fence) | [request-walkthrough.md](reports/request-walkthrough.md) | [html](reports/request-walkthrough.html) | [docx](reports/request-walkthrough.docx) | [request-walkthrough.png](screenshots/request-walkthrough.png) |

Word previews (rendered by Word from the committed `.docx`): [report p1](screenshots/word-report-p1.png) ·
[report p2](screenshots/word-report-p2.png) · [defect](screenshots/word-defect-p1.png) ·
[kitchen sink p1](screenshots/word-kitchen-sink-p1.png) · [kitchen sink p2](screenshots/word-kitchen-sink-p2.png) ·
[Azure architecture p1](screenshots/word-azure-architecture-p1.png) · [p2](screenshots/word-azure-architecture-p2.png)

Every `.html` and `.docx` here is **standalone**: copy or mail a single file and it keeps its exact look. The gallery has
`mermaid.visio: true`, so every diagram also exists as an editable [`.vsdx`](reports/assets/mermaid-out/) and each HTML
figure offers "Open in Visio".

![Portal](screenshots/portal.png)

![Word report, page 1](screenshots/word-report-p1.png)

## Viewing

- **On GitHub:** open the screenshots above. Word files can be downloaded and opened directly.
- **HTML locally:** open any `.html` directly. Every file is standalone (CSS, TeleNeo fonts, logos and diagrams are
  inside it), so a single file can also be mailed or copied elsewhere.

## Rebuilding (after a kit change)

```powershell
python skills\dt-report-kit\assets\scripts\dtkit.py upgrade examples     # from the repo root
cd examples; python scripts\fetch_scale.py; .\scripts\build-docs.ps1     # bash: bash scripts/build-docs.sh
python make-screenshots.py                                               # Chrome/Edge; Word previews: Word or LibreOffice + pymupdf
```

Commit the `.md`, `.html`, `.docx`, `reports/assets/mermaid-out/`, `.dt-report-kit.json` and `screenshots/` together.
CI fails if the kit copy here differs from the kit (`dtkit.py verify examples`) or if any `.html`/`.docx` is stale.
