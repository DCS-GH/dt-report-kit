-- dt-report-kit pandoc filter (DOCX only): map the HTML classes of the golden format onto the Word styles defined in
-- dt-reference.docx, so the .docx carries the same Telekom Scale look as the .html.
--   [PASS]{.badge .pass}        -> character style "Badge Pass" (all seven result classes)
--   ::: {.plain-language} :::   -> paragraph styles "Plain Language Title" / "Plain Language" / "Plain Language Note"
--   ```lang code blocks          -> no syntax colouring (Scale code is monochrome; "Source Code" style gives the box)
if not FORMAT:match("docx") then return {} end

local BADGES = { pass = "Badge Pass", partial = "Badge Partial", fail = "Badge Fail", blocked = "Badge Blocked",
                 inconclusive = "Badge Inconclusive", ns = "Badge Ns", notrun = "Badge Notrun" }
local NBSP = "\u{00A0}"

function Span(el)
  if not el.classes:includes("badge") then return nil end
  for _, c in ipairs(el.classes) do
    if BADGES[c] then
      local content = { pandoc.Str(NBSP) }
      for _, i in ipairs(el.content) do table.insert(content, i) end
      table.insert(content, pandoc.Str(NBSP))
      return pandoc.Span(content, { ["custom-style"] = BADGES[c] })
    end
  end
  return nil
end

function Div(el)
  if not el.classes:includes("plain-language") then return nil end
  local out, n = {}, #el.content
  for i, b in ipairs(el.content) do
    local style = (i == 1 and "Plain Language Title") or (i == n and n > 2 and "Plain Language Note") or "Plain Language"
    table.insert(out, pandoc.Div({ b }, { ["custom-style"] = style }))
  end
  return out
end

function CodeBlock(el)
  el.classes = {}
  return el
end
