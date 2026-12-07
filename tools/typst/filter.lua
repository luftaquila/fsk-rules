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

-- Runs after the LaTeX above, which a table's cells may hold.
local tables = {
  Table = function(tbl)
    if #tbl.caption.long == 0 then
      local written = pandoc.write(pandoc.Pandoc({ tbl }), 'typst', { wrap_text = 'wrap-none' })
      local plain = written:match('align%(center%)%[(#table%(.*%))%]')
      if plain then return pandoc.RawBlock('typst', plain) end
      return { pandoc.RawBlock('typst', '#[#set figure(numbering: none)'), tbl, pandoc.RawBlock('typst', ']') }
    end
  end,
}

return { latex, tables }
