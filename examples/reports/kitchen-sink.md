---
title: "Kitchen sink — every element in the golden format"
subtitle: "Headings, text, lists, tables, badges, code, quotes, diagrams, images, footnotes"
date: 2026-01-15
author: "Example Team"
classification: "Internal"
---

# Heading level 1

Lorem ipsum dolor sit amet, **bold**, *italic*, ***bold italic***, ~~strikethrough~~, `inline code`,
[a link](https://lorem.example) and a footnote.[^1] Superscript^2^ and subscript H~2~O.

## Heading level 2

Sed ut perspiciatis unde omnis iste natus error sit voluptatem accusantium doloremque laudantium, totam rem aperiam.

### Heading level 3

Nemo enim ipsam voluptatem quia voluptas sit aspernatur aut odit aut fugit.

#### Heading level 4

Neque porro quisquam est, qui dolorem ipsum quia dolor sit amet.

## Lists

- Lorem ipsum
- Dolor sit amet
  - Nested consectetur
  - Nested adipiscing
- Sed do eiusmod

1. First lorem
2. Second ipsum
   1. Nested dolor
3. Third sit

Term one
:   Definition of lorem ipsum.

Term two
:   Definition of dolor sit amet.

## Result badges

The fixed result vocabulary. Write `[PASS]{.badge .pass}` in Markdown.

| Result | Badge | Meaning |
|---|---|---|
| PASS | [PASS]{.badge .pass} | Worked, with evidence |
| PASS-WITH-LIMITATION / PARTIAL | [PASS-WITH-LIMITATION]{.badge .partial} | Works with a caveat |
| FAIL / DEFECT-CANDIDATE | [FAIL]{.badge .fail} | Did not work |
| BLOCKED | [BLOCKED]{.badge .blocked} | Could not run yet |
| INCONCLUSIVE / RETEST | [INCONCLUSIVE]{.badge .inconclusive} | Unclear or to be rerun |
| NOT-APPLICABLE | [NOT-APPLICABLE]{.badge .ns} | Does not apply |
| NOT-RUN | [NOT-RUN]{.badge .notrun} | Planned, not executed |

## Table with alignment

| Left | Centre | Right |
|:---|:---:|---:|
| Lorem | ipsum | 1 |
| Dolor | sit | 22 |
| Amet | consectetur | 333 |

## Quote

> Lorem ipsum dolor sit amet, consectetur adipiscing elit. Quotes render as an informational note.
>
> — Example Team

## Code

```bash
for i in 1 2 3; do echo "lorem $i"; done
```

```powershell
Get-ChildItem reports -Filter *.md | ForEach-Object { $_.Name }
```

```yaml
project:
  name: "Lorem Ipsum Programme"
  author: "Example Team"
```

```json
{ "lorem": "ipsum", "dolor": [1, 2, 3] }
```

## Diagrams

```mermaid
sequenceDiagram
  participant U as User
  participant P as Portal
  participant A as API
  U->>P: Lorem request
  P->>A: Ipsum call
  A-->>P: Dolor response
  P-->>U: Sit amet
```

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> Ready
  Ready --> Deleted
  Deleted --> [*]
```

A plain `dt` flowchart with one shaded group and one status accent (named classes; the full set of presets, classes and
icons is in [Diagram styles](diagram-styles.html)):

```mermaid
flowchart LR
  A[Lorem] --> B[Ipsum] --> C[(Dolor)]
  subgraph zone["Sit amet"]
    B
  end
  class zone dt-blue
  C:::fail
```

## Image

![The magenta T logo (any image path relative to the .md)](assets/brand/T_logo_rgb_p.png){width=96px}

---

Lorem ipsum after a horizontal rule.

[^1]: Footnotes are collected at the end of the page and in Word.
