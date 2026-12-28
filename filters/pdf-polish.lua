-- Pandoc Lua filter to polish PDF typography in LaTeX output:
-- 1. Escape and insert \protect\allowbreak{} after _, /, :, ., ,, ( inside
--    inline monospace `Code` so long symbols/paths wrap inside narrow table cells.
-- 2. Render `.chapter-meta` divs as styled `chaptermetabox` environments.

if not FORMAT:match("latex") then
  return {}
end

local function escape_and_break_code(s)
  local out = {}
  local prev = ""
  for i = 1, #s do
    local ch = s:sub(i, i)
    -- Allow clean line breaks at CamelCase boundaries inside narrow table cells
    if prev:match("%l") and ch:match("%u") then
      out[#out + 1] = "\\protect\\allowbreak{}"
    end
    if ch == "\\" then
      out[#out + 1] = "\\textbackslash{}"
    elseif ch == "{" then
      out[#out + 1] = "\\{"
    elseif ch == "}" then
      out[#out + 1] = "\\}"
    elseif ch == "#" then
      out[#out + 1] = "\\#"
    elseif ch == "$" then
      out[#out + 1] = "\\$"
    elseif ch == "%" then
      out[#out + 1] = "\\%"
    elseif ch == "&" then
      out[#out + 1] = "\\&"
    elseif ch == "~" then
      out[#out + 1] = "\\textasciitilde{}"
    elseif ch == "^" then
      out[#out + 1] = "\\textasciicircum{}"
    elseif ch == "_" then
      out[#out + 1] = "\\_\\protect\\allowbreak{}"
    elseif ch == "<" then
      out[#out + 1] = "\\textless{}"
    elseif ch == ">" then
      out[#out + 1] = "\\textgreater{}"
    elseif ch == "/" or ch == ":" or ch == "." or ch == "," or ch == "(" then
      out[#out + 1] = ch .. "\\protect\\allowbreak{}"
    else
      out[#out + 1] = ch
    end
    prev = ch
  end
  return "\\texttt{" .. table.concat(out) .. "}"
end

function Code(el)
  return pandoc.RawInline("latex", escape_and_break_code(el.text))
end

function Div(el)
  if el.classes:includes("chapter-meta") then
    local blocks = { pandoc.RawBlock("latex", "\\begin{chaptermetabox}") }
    for _, b in ipairs(el.content) do
      blocks[#blocks + 1] = b
    end
    blocks[#blocks + 1] = pandoc.RawBlock("latex", "\\end{chaptermetabox}")
    return blocks
  end
  return nil
end
