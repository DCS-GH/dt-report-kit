-- dt-report-kit pandoc filter: ```mermaid fences → images pre-rendered by scripts/render_mermaid.py.
-- Lookup key is the same sha1[:16] of the trimmed fence source + "\n" that render_mermaid.py uses.
-- HTML : <figure class="mermaid-figure"><img class="mermaid-static" src="<hash>.svg"></figure>; publish.py then inlines
--        the SVG markup (kitlib.make_standalone): self-contained page, diagram text in the page's TeleNeo font.
-- DOCX : the PNG as a block image (Word cannot run JS; PNG is the safe embed), linked to "<same name>.html#fig-<hash>":
--        a click in Word opens the diagram enlarged in the HTML version next to it (scale-zoom.js).
-- Visio: with metadata `mermaid-visio=true` the HTML figure also carries <a class="mermaid-visio" href="<hash>.vsdx" download>;
--        kitlib.make_standalone turns it into a data: URI so the page stays a single file.
-- Needs pandoc >= 3 (pandoc.utils.sha1) and metadata variable `mermaid-out` (relative path from the output file).
local out_dir = "mermaid-out"
local visio = false

local function hash(src)
  local s = src:gsub("^%s+", ""):gsub("%s+$", "") .. "\n"
  return pandoc.utils.sha1(s):sub(1, 16)
end

function Meta(m)
  if m["mermaid-out"] then out_dir = pandoc.utils.stringify(m["mermaid-out"]) end
  if m["mermaid-visio"] then visio = pandoc.utils.stringify(m["mermaid-visio"]) == "true" end
end

function CodeBlock(el)
  if not el.classes:includes("mermaid") then return nil end
  local h = hash(el.text)
  if FORMAT:match("docx") or FORMAT:match("odt") then
    local image = pandoc.Image({}, out_dir .. "/" .. h .. ".png", "", { class = "mermaid" })
    local out = PANDOC_STATE.output_file
    if out then
      local page = out:gsub("^.*[/\\]", ""):gsub("%.[^.]+$", "") .. ".html#fig-" .. h
      return pandoc.Para({ pandoc.Link({ image }, page, "Open this diagram enlarged in the HTML version") })
    end
    return pandoc.Para({ image })
  end
  if FORMAT:match("html") then
    local img = "<img class=\"mermaid-static\" src=\"" .. out_dir .. "/" .. h .. ".svg\" alt=\"diagram\">"
    local link = ""
    if visio then
      link = "<a class=\"mermaid-visio\" href=\"" .. out_dir .. "/" .. h .. ".vsdx\" download=\"diagram-" .. h .. ".vsdx\" title=\"Editable copy of this diagram for Microsoft Visio\">Open in Visio</a>"
    end
    return pandoc.RawBlock("html", "<figure class=\"mermaid-figure\" data-mermaid=\"" .. h .. "\" id=\"fig-" .. h .. "\">" .. img .. link .. "</figure>")
  end
  return nil
end

return { { Meta = Meta }, { CodeBlock = CodeBlock } }
