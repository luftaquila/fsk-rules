-- \ref and \newpage, which Pandoc's Typst writer drops; uncaptioned tables stay plain.

local reported = {}
local function report(what)
  if not reported[what] then
    reported[what] = true
    io.stderr:write('WARNING: ' .. what .. ' is not supported and was left out\n')
  end
end

local function is_tex(el) return el.format == 'tex' or el.format == 'latex' end
local function newpage(tex) return tex:match('^%s*\\newpage%s*$') or tex:match('^%s*\\newpage{}%s*$') end

local function convert(tex)
  local id = tex:match('^\\ref{([^}]*)}$')
  if id then return '#ref(<' .. id .. '>, supplement: none)' end
  if newpage(tex) then return '#pagebreak(weak: true)' end
  report(tex)
  return ''
end

local latex = {
  -- Returning nothing when unchanged spares Pandoc converting back.
  Inlines = function(inlines)
    local changed = false
    for i, el in ipairs(inlines) do
      if el.t == 'RawInline' and is_tex(el) then
        local out = convert(el.text)
        -- An embedded call followed by . ( [ would continue the expression.
        local nxt = inlines[i + 1]
        if out:match('[%])]$') and nxt and nxt.t == 'Str' and nxt.text:match('^[%.%(%[]') then
          out = out .. ';'
        end
        inlines[i] = pandoc.RawInline('typst', out)
        changed = true
      end
    end
    if changed then return inlines end
  end,
  RawBlock = function(el)
    if not is_tex(el) then return nil end
    if newpage(el.text) then return pandoc.RawBlock('typst', '#pagebreak(weak: true)') end
    report(el.text)
    return {}
  end,
}

-- Script=Hangul, the \p{Hangul} of the rule in pdf-style.typ that boxes each word with Hangul in it.
local HANGUL = {
  { 0x1100, 0x11FF }, { 0x302E, 0x302F }, { 0x3131, 0x318E }, { 0x3200, 0x321E }, { 0x3260, 0x327E },
  { 0xA960, 0xA97C }, { 0xAC00, 0xD7A3 }, { 0xD7B0, 0xD7C6 }, { 0xD7CB, 0xD7FB }, { 0xFFA0, 0xFFBE },
  { 0xFFC2, 0xFFC7 }, { 0xFFCA, 0xFFCF }, { 0xFFD2, 0xFFD7 }, { 0xFFDA, 0xFFDC },
}

local function hangul(s)
  for _, c in utf8.codes(s) do
    for _, r in ipairs(HANGUL) do
      if c >= r[1] and c <= r[2] then return true end
    end
  end
  return false
end

local spaces = { Space = true, SoftBreak = true, LineBreak = true }

-- Typst may break where an element meets a word with Hangul in it, as in 그림 3과, T 11.8.2.c에 or 요건(그림 3)을;
-- a word joiner holds them. Runs before the tables below, which write uncaptioned tables out.
local words = {
  Inlines = function(inlines)
    local out, changed = {}, false
    for i, el in ipairs(inlines) do
      local prev = inlines[i - 1]
      if prev and not spaces[prev.t] and not spaces[el.t] and (prev.t ~= 'Str' or el.t ~= 'Str')
        and ((el.t == 'Str' and hangul(el.text)) or (prev.t == 'Str' and hangul(prev.text))) then
        out[#out + 1] = pandoc.RawInline('typst', '#sym.wj;')
        changed = true
      end
      out[#out + 1] = el
    end
    if changed then return out end
  end,
}

-- Typst makes a list or a heading of a cell that starts with 2011., -, +, = or / and a space.
-- Pandoc escapes these in paragraphs but not in cells.
local cells = {
  Plain = function(el)
    local first, second = el.content[1], el.content[2]
    if first and first.t == 'Str' and second and spaces[second.t]
      and (first.text:match('^%d+%.$') or first.text:match('^[-+/]$') or first.text:match('^=+$')) then
      el.content[1] = pandoc.RawInline('typst', '\\' .. first.text)
      return el
    end
  end,
}

-- Runs after the LaTeX above, which a table's cells may hold.
local tables = {
  Table = function(tbl)
    tbl = tbl:walk(cells)
    if #tbl.caption.long == 0 then
      local written = pandoc.write(pandoc.Pandoc({ tbl }), 'typst', { wrap_text = 'wrap-none' })
      local plain = written:match('align%(center%)%[(#table%(.*%))%]')
      if plain then return pandoc.RawBlock('typst', plain) end
      return { pandoc.RawBlock('typst', '#[#set figure(numbering: none)'), tbl, pandoc.RawBlock('typst', ']') }
    end
  end,
}

return { latex, words, tables }
