-- dt-report-kit pandoc filter: ```mermaid fences → images pre-rendered by scripts/render_mermaid.py.
-- Lookup key is the same sha1[:16] of the trimmed fence source + "\n" that render_mermaid.py uses.
-- HTML : <figure class="mermaid-figure"><pre class="mermaid">src</pre><noscript><img svg></noscript></figure>
--        (mermaid.js in the template renders live; the SVG covers no-JS / print).
-- DOCX : the PNG as a block image (Word cannot run JS; PNG is the safe embed).
-- Needs pandoc >= 3 (pandoc.utils.sha1) and metadata variable `mermaid-out` (relative path from the output file).
local out_dir = "mermaid-out"

local function hash(src)
  local s = src:gsub("^%s+", ""):gsub("%s+$", "") .. "\n"
  return pandoc.utils.sha1(s):sub(1, 16)
end

function Meta(m)
  if m["mermaid-out"] then out_dir = pandoc.utils.stringify(m["mermaid-out"]) end
end

function CodeBlock(el)
  if not el.classes:includes("mermaid") then return nil end
  local h = hash(el.text)
  if FORMAT:match("docx") or FORMAT:match("odt") then
    return pandoc.Para({ pandoc.Image({}, out_dir .. "/" .. h .. ".png", "", { class = "mermaid" }) })
  end
  if FORMAT:match("html") then
    local pre = "<pre class=\"mermaid\">" .. el.text:gsub("&", "&amp;"):gsub("<", "&lt;") .. "</pre>"
    local img = "<noscript><img class=\"mermaid-static\" src=\"" .. out_dir .. "/" .. h .. ".svg\" alt=\"diagram\"></noscript>"
    return pandoc.RawBlock("html", "<figure class=\"mermaid-figure\" data-mermaid=\"" .. h .. "\">" .. pre .. img .. "</figure>")
  end
  return nil
end

return { { Meta = Meta }, { CodeBlock = CodeBlock } }
