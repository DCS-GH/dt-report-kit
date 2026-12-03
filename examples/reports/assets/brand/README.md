# Brand assets

Deutsche Telekom and DCS marks used by the kit. These files are trademarks of their owners and are **not** covered by the repository's MIT licence. Use them only for Deutsche Telekom / DCS work, as the brand owners allow.

| File | Use |
|---|---|
| `t-logo.svg` | The "T" mark rendered inline in every report app bar and footer (magenta `#E20074`). Same path data lives in `kitlib.T_LOGO` and `scale-template.html`. |
| `T_logo_rgb_{p,n,k}.png` | T logo — positive (magenta on light), negative (white on magenta), black. For slides, Word covers, mails. |
| `T_logo_claim_rgb_{p,n,k}.png` | T logo with claim line. |
| `T_logo_carrier_surface_rgb_{p,n}.png` | T logo on carrier surface (square tile). |
| `favicon/T_favicon.ico`, `T_favicon_{180,192,512}x…px.png` | Browser tab / home-screen icons. Wired into every report and the portal `<head>`. |
| `dcs/dcs.svg`, `dcs/DCS-logo-horizontal-RGB[-invert].png`, `dcs/logo-DCS-RGB[-invert].png` | DCS co-brand. Optional footer logo via `project.cobrand_logo` in `publish.yaml`. |

Only the runtime subset (`favicon/`, `dcs/dcs.svg`, `dcs/DCS-logo-horizontal-RGB*.png`) is shipped inside the skill at
`skills/dt-report-kit/assets/report-assets/brand/` and copied into a project's `reports/assets/brand/`.
