-- dt-report-kit pandoc filter: ```mermaid fences → images pre-rendered by scripts/render_mermaid.py.
-- Lookup key is the same sha1[:16] of the trimmed fence source + "\n" that render_mermaid.py uses.
-- HTML : <figure class="mermaid-figure"><img class="mermaid-static" src="<hash>.svg"></figure>; publish.py then inlines
--        the SVG markup (kitlib.make_standalone): self-contained page, diagram text in the page's TeleNeo font.
-- DOCX : the PNG as a block image (Word cannot run JS; PNG is the safe embed).
-- Visio: with metadata `mermaid-visio=true` the HTML figure also carries <a class="mermaid-visio" href="<hash>.vsdx" download>;
--        kitlib.make_standalone turns it into a data: URI so the page stays a single file.
-- Walkthrough (opt-in, since 1.4.0): a ```walkthrough fence directly after a ```mermaid flowchart fence holds a YAML list of
--        steps (edge / edges, node / nodes, title, text, figure). HTML: the figure becomes a step player — the diagram plus a
--        Scale-styled panel with the active step, Back / Replay / Play all / Next, driven by <assets>/walkthrough.js (inlined
--        by kitlib.make_standalone; without JavaScript every step is listed beside the diagram). DOCX: the PNG followed by the
--        numbered steps. The fence holds either the bare list or `mode: autoplay|manual` + `steps:`; mode precedence:
--        YAML `mode` > fence class (```{.walkthrough .autoplay}) > metadata `mermaid-walkthrough` > manual.
--        Step ids are validated against the diagram source by scripts/render_mermaid.py --check.
-- Needs pandoc >= 3 (pandoc.utils.sha1) and metadata variable `mermaid-out` (relative path from the output file).
local out_dir = "mermaid-out"
local visio = false
local walk_mode = "manual"
local script_emitted = false

local function hash(src)
  local s = src:gsub("^%s+", ""):gsub("%s+$", "") .. "\n"
  return pandoc.utils.sha1(s):sub(1, 16)
end

local function esc(s)
  return (s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"):gsub('"', "&quot;"))
end

-- ---- walkthrough steps: parse the YAML list through pandoc's own metadata reader (no extra dependency) ----
local function parse_steps(yaml)
  local lines = {}
  for line in (yaml:gsub("\r\n", "\n") .. "\n"):gmatch("(.-)\n") do table.insert(lines, "  " .. line) end
  local ok, doc = pcall(pandoc.read, "---\nsteps:\n" .. table.concat(lines, "\n") .. "\n---\n", "markdown")
  if not ok or not doc.meta.steps then return {}, nil end
  local list, mode = doc.meta.steps, nil
  if pandoc.utils.type(list) == "table" then          -- map form: mode: autoplay / steps: [...]
    if list.mode then mode = pandoc.utils.stringify(list.mode) end
    list = list.steps
  end
  if not list or pandoc.utils.type(list) ~= "List" then return {}, mode end
  local steps = {}
  for _, m in ipairs(list) do
    if pandoc.utils.type(m) == "table" then
      local function ids(a, b)
        local v = m[a] or m[b]
        if not v then return {} end
        local out = {}
        if pandoc.utils.type(v) == "List" then
          for _, x in ipairs(v) do table.insert(out, pandoc.utils.stringify(x)) end
        else
          for x in pandoc.utils.stringify(v):gmatch("[^%s,]+") do table.insert(out, x) end
        end
        return out
      end
      local function inl(k)
        local v = m[k]
        if not v then return nil end
        local t = pandoc.utils.type(v)
        if t == "Inlines" then return v end
        if t == "Blocks" then return pandoc.utils.blocks_to_inlines(v) end
        return pandoc.Inlines({ pandoc.Str(pandoc.utils.stringify(v)) })
      end
      table.insert(steps, { edges = ids("edge", "edges"), nodes = ids("node", "nodes"),
                            title = inl("title"), text = inl("text"), figure = inl("figure") })
    end
  end
  return steps, mode
end

local function inl_html(inlines)
  if not inlines then return "" end
  return (pandoc.write(pandoc.Pandoc({ pandoc.Plain(inlines) }), "html"):gsub("%s+$", ""))
end

local function steps_html(steps)
  local out = { "<ol class=\"wt-steps\">" }
  for _, s in ipairs(steps) do
    table.insert(out, "<li class=\"wt-step\" data-edges=\"" .. esc(table.concat(s.edges, " ")) .. "\" data-nodes=\"" .. esc(table.concat(s.nodes, " ")) .. "\">")
    if s.title then table.insert(out, "<div class=\"wt-title\">" .. inl_html(s.title) .. "</div>") end
    if s.text then table.insert(out, "<div class=\"wt-text\">" .. inl_html(s.text) .. "</div>") end
    if s.figure then table.insert(out, "<div class=\"wt-figure\">" .. inl_html(s.figure) .. "</div>") end
    table.insert(out, "</li>")
  end
  table.insert(out, "</ol>")
  return table.concat(out)
end

local function controls_html()
  return "<div class=\"wt-controls\" hidden>"
      .. "<button type=\"button\" class=\"wt-btn wt-prev\">Back</button>"
      .. "<button type=\"button\" class=\"wt-btn wt-replay\" title=\"Play this step again\">Replay</button>"
      .. "<button type=\"button\" class=\"wt-btn wt-play\" title=\"Play every step in sequence\">Play all</button>"
      .. "<button type=\"button\" class=\"wt-btn primary wt-next\">Next</button>"
      .. "</div>"
end

local function steps_docx(steps)
  local items = {}
  for _, s in ipairs(steps) do
    local line = pandoc.Inlines({})
    if s.title then line:insert(pandoc.Strong(s.title)) end
    if s.text then
      if #line > 0 then line:insert(pandoc.Str(" — ")) end
      line:extend(s.text)
    end
    if s.figure then
      line:insert(pandoc.Space()); line:insert(pandoc.Emph(pandoc.Inlines({ pandoc.Str("(") }) .. s.figure .. pandoc.Inlines({ pandoc.Str(")") })))
    end
    table.insert(items, { pandoc.Plain(line) })
  end
  return pandoc.OrderedList(items)
end

function Meta(m)
  if m["mermaid-out"] then out_dir = pandoc.utils.stringify(m["mermaid-out"]) end
  if m["mermaid-visio"] then visio = pandoc.utils.stringify(m["mermaid-visio"]) == "true" end
  if m["mermaid-walkthrough"] then
    local v = pandoc.utils.stringify(m["mermaid-walkthrough"])
    if v == "autoplay" or v == "manual" then walk_mode = v end
  end
end

-- a ```walkthrough fence that directly follows a ```mermaid fence is folded into that block as an attribute
function Blocks(blocks)
  local out = pandoc.List()
  local i = 1
  while i <= #blocks do
    local b, nxt = blocks[i], blocks[i + 1]
    if b.t == "CodeBlock" and b.classes:includes("mermaid") and nxt and nxt.t == "CodeBlock" and nxt.classes:includes("walkthrough") then
      b.attributes["walkthrough"] = nxt.text
      if nxt.classes:includes("autoplay") then b.attributes["walkthrough-mode"] = "autoplay"
      elseif nxt.classes:includes("manual") then b.attributes["walkthrough-mode"] = "manual" end
      out:insert(b); i = i + 2
    else
      out:insert(b); i = i + 1
    end
  end
  return out
end

function CodeBlock(el)
  if not el.classes:includes("mermaid") then return nil end
  local h = hash(el.text)
  local steps, yaml_mode = nil, nil
  if el.attributes["walkthrough"] then steps, yaml_mode = parse_steps(el.attributes["walkthrough"]) end
  if steps and #steps == 0 then steps = nil end
  if FORMAT:match("docx") or FORMAT:match("odt") then
    local img = pandoc.Para({ pandoc.Image({}, out_dir .. "/" .. h .. ".png", "", { class = "mermaid" }) })
    if steps then return { img, steps_docx(steps) } end
    return img
  end
  if FORMAT:match("html") then
    local img = "<img class=\"mermaid-static\" src=\"" .. out_dir .. "/" .. h .. ".svg\" alt=\"diagram\">"
    local link = ""
    if visio then
      link = "<a class=\"mermaid-visio\" href=\"" .. out_dir .. "/" .. h .. ".vsdx\" download=\"diagram-" .. h .. ".vsdx\" title=\"Editable copy of this diagram for Microsoft Visio\">Open in Visio</a>"
    end
    if not steps then
      return pandoc.RawBlock("html", "<figure class=\"mermaid-figure\" data-mermaid=\"" .. h .. "\">" .. img .. link .. "</figure>")
    end
    local mode = el.attributes["walkthrough-mode"] or walk_mode
    if yaml_mode == "autoplay" or yaml_mode == "manual" then mode = yaml_mode end
    local html = "<figure class=\"mermaid-figure walkthrough\" data-mermaid=\"" .. h .. "\" data-walkthrough=\"" .. mode .. "\">"
        .. "<div class=\"wt-stage\">" .. img .. "</div>"
        .. "<div class=\"wt-panel\"><div class=\"wt-head\"><span class=\"wt-kicker\">Walkthrough</span><span class=\"wt-counter\"></span></div>"
        .. steps_html(steps) .. controls_html() .. "</div>" .. link .. "</figure>"
    if not script_emitted then
      script_emitted = true
      html = html .. "\n<script src=\"" .. out_dir .. "/../walkthrough.js\" defer></script>"
    end
    return pandoc.RawBlock("html", html)
  end
  return nil
end

return { { Meta = Meta }, { Blocks = Blocks }, { CodeBlock = CodeBlock } }
