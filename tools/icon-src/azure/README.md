# Azure architecture icons — pack source

Official Microsoft icon set, downloaded from the Azure Architecture Center
(<https://learn.microsoft.com/azure/architecture/icons/>), release **V25** (`Azure_Public_Service_Icons_V25.zip`).
One folder per Learn category, one 18×18 SVG per service, unchanged. `Microsoft_Terms_of_Use.pdf` and
`Azure_Icons_FAQ.pdf` are the files shipped in the archive.

These SVGs are **not** used directly. `python tools/build_icon_pack.py` turns them into the Iconify pack
`skills/dt-report-kit/assets/report-assets/diagram-icons/azure.json` (kit-owned, copied into every project) and the
catalogue `skills/dt-report-kit/references/azure-icons.md`. Rerun it after replacing this folder with a newer release,
then `dtkit.py manifest`, version bump, `dtkit.py upgrade examples`, rebuild (ADOPTING.md §F).

## Terms (summary — the PDF is authoritative)

Microsoft permits the use of these icons in architectural diagrams, training materials or documentation. They may be
copied, distributed and displayed only for that purpose.

- Do: use the icon to show how products work together; put the product name next to the icon; use icons as they appear
  in Azure.
- Don't: crop, flip or rotate; distort or change the shape; recolour; use a Microsoft product icon to represent your own
  product or service.

The kit honours this: icons are embedded unchanged (gradients and colours intact) in every preset; only the boxes and
lines around them follow the kit's palettes.
