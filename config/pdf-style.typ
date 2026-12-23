#let fsk-parts(it) = {
  let whole = (number: none, title: it.body)
  if not document-format.enabled("headings") { return whole }
  let sources = query(heading.where(outlined: false).before(it.location()))
  if sources.len() == 0 { return whole }
  let src = sources.last()
  let info = document-format.heading-info(src, selector: heading.where(outlined: false))
  if info == none or info.label == "" { return whole }
  let p = info.titlePattern
  let number = none
  let rest = none
  if p.starts-with("{h1} {label}") {
    number = info.labels.first() + " " + info.label
    rest = p.slice(12)
  } else if p.starts-with("{label}") {
    number = info.label
    rest = p.slice(7)
  } else { return whole }
  if rest == "" { (number: number, title: none) }
  else if rest == " {title}" {
    (number: number, title: document-format.without-prefix(src.body, info.prefix))
  } else { whole }
}

// The heading of `level` starting on this page, else the last before it.
#let fsk-current(level) = {
  let page = here().page()
  let all = query(heading.where(level: level, outlined: true))
  let on = all.filter(h => h.location().page() == page)
  if on.len() > 0 { return on.first() }
  let before = all.filter(h => h.location().page() < page)
  if before.len() > 0 { before.last() } else { none }
}

#let fsk-starts-here(level) = {
  let page = here().page()
  query(heading.where(level: level, outlined: true)).any(h => h.location().page() == page)
}

#let fsk-join(parts, gap: 0.5em) = {
  if parts.number == none { parts.title }
  else if parts.title == none { parts.number }
  else { [#parts.number#h(gap)#parts.title] }
}

#let fsk-page-of(loc) = numbering("1", ..counter(page).at(loc))

#let fsk-font = ("Pretendard",)
#let fsk-head-font = ("Pretendard",)
#let fsk-word-space = 120%
#let fsk-ink = rgb("#1b2230")
#let fsk-row-line = 0.35pt + rgb("#dfe4ea")
#let fsk-column-line = 0.35pt + rgb("#e6eaef")
#let fsk-tracking = 0em
#let fsk-cap = 0.707         // Pretendard cap height / em
#let fsk-head-cap = 0.707

// pitch: baseline to baseline; fsk-gap(k) puts the next baseline 1 + k pitches below.
#let fsk-leading(size, pitch) = pitch - fsk-cap * size
#let fsk-gap(size, pitch, k) = fsk-leading(size, pitch) + k * pitch
// Puts a heading-font number of size `num` on the first line of `size` body text.
#let fsk-num-dy(size, num) = fsk-cap * size - fsk-head-cap * num

#let fsk-plain(c) = {
  if c == none { "" }
  else if type(c) == str { c }
  else if c.has("text") { if type(c.text) == str { c.text } else { fsk-plain(c.text) } }
  else if c.has("children") { c.children.map(fsk-plain).sum(default: "") }
  else if c.has("body") { fsk-plain(c.body) }
  else if c.has("child") { fsk-plain(c.child) }
  else if c.func() == [ ].func() { " " }
  else { "" }
}

// Not Pandoc's equal widths: the longest text fills; quantities right, short values centred.
#let fsk-table(it) = {
  let cols = it.columns
  if type(cols) != array or cols.len() < 2 or not cols.all(c => type(c) in (ratio, relative)) { return it }
  let n = cols.len()
  let fields = it.fields()
  let children = fields.remove("children")
  // Without a header row: equal columns, the first row like the others.
  if not children.any(c => c.func() == table.header) {
    fields.insert("columns", (1fr,) * n)
    fields.insert("align", left + horizon)
    fields.insert("fill", none)
    fields.insert("stroke", (x, y) => (top: fsk-row-line, bottom: fsk-row-line, left: if x > 0 { fsk-column-line }))
    return {
      show table.cell.where(y: 0): set text(weight: "regular", fill: fsk-ink)
      table(..fields, ..children)
    }
  }
  let body = children.filter(c => c.func() not in (table.header, table.hline, table.vline, table.footer))
  let texts = range(n).map(x => body.enumerate().filter(((i, _)) => calc.rem(i, n) == x).map(((_, c)) => fsk-plain(c).trim()))
  // (A doubled dollar sign is a literal one in a Pandoc template partial.)
  let quantity = regex("^[-+±]?[0-9][0-9.,]*\\s*[^\\s0-9]{0,4}$$")
  let aligns = texts.map(col => {
    if col.len() > 0 and col.all(t => t.match(quantity) != none) { right }
    else if col.len() > 0 and col.all(t => t.clusters().len() <= 16 and (t.match(regex("[0-9]")) != none or t.clusters().len() <= 3)) and col.any(t => t.match(regex("[0-9]")) != none) { center }
    else { left }
  })
  let longest = texts.map(col => col.map(t => t.clusters().len()).fold(0, calc.max))
  let wide = longest.position(l => l == calc.max(..longest))
  fields.insert("columns", range(n).map(x => if x == wide { 1fr } else { auto }))
  fields.insert("align", (x, y) => aligns.at(x) + horizon)
  table(..fields, ..children)
}

#let fsk-chips = json("/.engine/chips.json")
#let fsk-quote-chip(it) = {
  let end = fsk-plain(it.body).trim().match(regex("\\[([^\\]\\n]+)\\]$$"))
  if end != none { fsk-chips.at(end.captures.first(), default: none) }
}
#let fsk-tint(colour) = color.mix((rgb(colour), 55%), (white, 45%), space: rgb)
// A block right under a clause heading takes no space above, staying on the number's line.
#let fsk-after-clause() = {
  let h = query(heading.where(level: 4, outlined: true).before(here()))
  if h.len() == 0 { return true }
  let (a, b) = (h.last().location().position(), here().position())
  a.page == b.page and calc.abs((b.y - a.y).pt()) < 1
}

// "표 2:" / "그림 6:" labels written in the text.
#let fsk-caption-label(it) = text(font: fsk-head-font, weight: "bold", it)

// The table of contents leaves chips out, with the space beside them.
#let fsk-toc-labels = regex("\\[[^\\]\\n]+\\] ?| \\[[^\\]\\n]+\\]")

// The contents title: a level-1 bookmark only, unoutlined and before the numbering.
// Labelled as the running heads' link target.
#let fsk-toc-heading(name, look) = {
  show heading: _ => look
  [#heading(level: 1, outlined: false, bookmarked: true, name)<fsk-toc>]
}

#let fsk-bookmark-title(title) = {
  let plain(c) = {
    if type(c) == str { c }
    else if c.func() == smartquote { if c.at("double", default: true) { "\"" } else { "'" } }
    else if c.has("text") { if type(c.text) == str { c.text } else { plain(c.text) } }
    else if c.has("children") { c.children.map(plain).sum(default: "") }
    else if c.has("body") { plain(c.body) }
    else if c.has("child") { plain(c.child) }
    else if c.func() == [ ].func() { " " }
    else { "" }
  }
  plain(title).replace(fsk-toc-labels, "").trim()
}

// Fewest lines of about equal length: the narrowest width needing no more lines.
#let fsk-balanced(body) = layout(size => {
  let w = measure(body).width
  if w <= size.width { return body }
  let target = measure(block(width: size.width, body)).height
  let width = w / calc.ceil(w / size.width)
  while width < size.width and measure(block(width: width, body)).height > target {
    width += size.width * 0.02
  }
  block(width: calc.min(width, size.width), body)
})

#let fsk-style(
  title: none,
  year: none,
  subtitle: none,
  label: none,
  logo: none,
  date: none,
  lang: "ko",
  toc: false,
  toc-title: none,
  toc-depth: 3,
  doc,
) = {
  let size = 9.5pt
  let pitch = size * 1.7
  let gap(k) = fsk-gap(size, pitch, k)
  let ink = fsk-ink
  let muted = rgb("#687184")
  let accent = rgb("#1d4e89")
  let soft = rgb("#eaf0f7")
  let hair = rgb("#d5dbe3")
  let gutter = 22mm
  let side = 20mm
  let small = size * 0.8
  let num = size * 0.88               // clause numbers
  let head(..args) = text(font: fsk-head-font, number-width: "tabular", ..args)
  let full-title = if title == none or year == none { title } else [#year #title]
  set document(title: full-title) if title != none
  set text(lang: lang, font: fsk-font, size: size, fill: ink, spacing: fsk-word-space, tracking: fsk-tracking)
  // Equation Hangul in Pretendard Regular, not an installed fallback font or the math font's weight (Book 450).
  // Glyph bounds, as math sizes its text: the boxes around Hangul words would otherwise cut the parentheses.
  show math.equation: set text(font: ("New Computer Modern Math", ..fsk-font), weight: 400,
    top-edge: "bounds", bottom-edge: "bounds")
  set par(justify: true, leading: fsk-leading(size, pitch), spacing: gap(0.3))
  set block(spacing: gap(0.3))
  set page(
    paper: "a4",
    margin: (left: side + gutter, right: side, top: 25mm, bottom: 22mm),
    header-ascent: 9mm,
    header: context {
      if here().page() == 1 or fsk-starts-here(1) { return }
      let part = fsk-current(1)
      let chapter = fsk-current(2)
      // The part head links to the table of contents, the chapter head to its part's opener page.
      // One box: one link per head, not one per Hangul word box.
      let toc = query(<fsk-toc>)
      let to(target, body) = if target == none { body } else { link(target, box(body)) }
      // Numbers in the accent, as the page number below and the headings' numbers.
      let running(h) = {
        let p = fsk-parts(h)
        fsk-join((number: if p.number != none { text(weight: "medium", fill: accent, p.number) }, title: p.title))
      }
      pad(left: -gutter, head(size: small, fill: muted, grid(columns: (1fr, 1fr),
        align(left, if part != none { to(if toc.len() > 0 { toc.first().location() }, running(part)) }),
        align(right, if chapter != none { to(if part != none { part.location() }, running(chapter)) }),
      )))
    },
    footer-descent: 8mm,
    footer: context {
      if here().page() == 1 { return }
      pad(left: -gutter, head(size: small, fill: muted, grid(columns: (1fr, auto),
        align(left + horizon, [#full-title#if subtitle != none [ · #subtitle]]),
        align(right + horizon, text(size: size * 0.92, weight: "bold", fill: accent, counter(page).display())),
      )))
    },
  )

  set heading(numbering: none)
  show heading: set text(font: fsk-head-font, weight: "bold", fill: ink, tracking: 0em, number-width: "tabular")
  show heading: set par(justify: false)
  show heading.where(level: 1): it => {
    pagebreak(weak: true)
    context {
      let p = fsk-parts(it)
      let chapters = query(heading.where(level: 2, outlined: true).after(it.location())).filter(c =>
        query(heading.where(level: 1, outlined: true).before(c.location())).last().location() == it.location())
      pad(left: -gutter, {
        v(36mm)
        if p.number != none and p.title != none {
          text(size: size * 5.6, fill: accent, p.number)
          v(gap(0.4))
        }
        text(size: size * 2.4, if p.title != none { p.title } else { p.number })
        v(12mm)
        line(length: 100%, stroke: 0.6pt + hair)
        v(gap(0.4))
        for c in chapters {
          let cp = fsk-parts(c)
          block(above: gap(0.45), below: gap(0.45), link(c.location(), text(size: size * 1.05, grid(columns: (gutter, 1fr, auto),
            text(weight: "medium", fill: accent, cp.number), text(weight: "medium", fill: ink, cp.title),
            text(weight: "regular", fill: muted, fsk-page-of(c.location()))))))
        }
      })
    }
    // The opener page is the part's link and bookmark target; the text starts on the next page.
    pagebreak()
  }
  show heading.where(level: 2): it => block(above: gap(1.9), below: gap(0.75), sticky: true, pad(left: -gutter, {
    line(length: 100%, stroke: 1pt + accent)
    v(gap(0.15))
    context {
      let p = fsk-parts(it)
      grid(columns: (gutter, 1fr), text(size: size * 1.4, fill: accent, p.number), text(size: size * 1.4, p.title))
    }
  }))
  show heading.where(level: 3): it => block(above: gap(1.15), below: gap(0.4), sticky: true, pad(left: -gutter, context {
    let p = fsk-parts(it)
    grid(columns: (gutter, 1fr), text(size: size * 1.05, fill: accent, p.number), text(size: size * 1.05, p.title))
  }))
  // Clause: a zero-height block, so the text after it starts on the number's line.
  show heading.where(level: 4): it => block(above: gap(0.55), below: 0pt, sticky: true, height: 0pt, width: 100%,
    place(top + left, dx: -gutter, dy: fsk-num-dy(size, num),
      text(size: num, weight: "medium", fill: muted, context fsk-parts(it).number)))

  set list(indent: 0.1em, body-indent: 0.6em, spacing: gap(0.1),
    marker: (text(fill: accent)[•], text(fill: muted)[–], text(fill: muted)[·]))
  set enum(indent: 0.1em, body-indent: 0.6em, spacing: gap(0.1))
  // No link colour: it would override the reference colour (refs are links).
  show ref: set text(fill: rgb("#1f5fc4"), weight: "medium")
  show regex("(표|그림) [0-9]+:"): fsk-caption-label

  show table.hline: none
  set table(inset: (x: 0.75em, y: 0.8em), fill: (_, y) => if y == 0 { soft },
    stroke: (x, y) => (
      top: if y == 1 { 0.6pt + accent.lighten(55%) } else if y > 1 { fsk-row-line },
      left: if x > 0 { fsk-column-line },
    ))
  show table: set text(size: size * 0.9, number-width: "tabular")
  show table: set par(justify: false, leading: fsk-leading(size * 0.9, size * 0.9 * 1.45))
  show table.cell.where(y: 0): set text(font: fsk-head-font, weight: "bold", fill: accent)
  show table: fsk-table
  // Every table here fits on a page: keep each whole, with the heading before it.
  show table: it => block(breakable: false, it)
  // Quote panels: outset vertical padding keeps the first line on the clause number's.
  let panel(it, pad, above, below) = {
    let chip = fsk-quote-chip(it)
    block(width: 100%, above: above, below: below,
      fill: if chip != none { fsk-tint(chip.background) } else { luma(248) },
      stroke: (left: 1.2pt + if chip != none { fsk-tint(chip.color) } else { luma(150) }),
      outset: (y: pad), inset: (left: 4mm, right: 3mm), {
        // A quote widens the spacing of the blocks inside it; restore the text's.
        set block(spacing: gap(0.3))
        set table(fill: white)
        it.body
      })
  }
  show quote.where(block: true): it => context {
    let pad = 0.6em
    panel(it, pad, if fsk-after-clause() { 0pt } else { gap(0.3) + pad }, gap(0.3) + pad)
  }
  // Inside a list item ("- > …") the panel keeps close to the items around it.
  show list: it => {
    show quote.where(block: true): q => panel(q, 0.3em, 0pt, 0pt)
    it
  }

  if title != none {
    page(header: none, footer: none, margin: (left: side, right: side, top: 30mm, bottom: if logo == none { 28.5mm } else { 21mm }), {
      if label != none {
        box(fill: accent, inset: (x: 5mm, y: 2.4mm),
          head(size: size * 1.05, weight: "medium", fill: white, top-edge: "cap-height", bottom-edge: "baseline", label))
      } else {
        box(width: 24mm, height: 3pt, fill: accent)
      }
      v(1fr)
      if year != none {
        head(size: size * 5.6, weight: "bold", fill: accent, year)
        v(gap(0.4))
      }
      block({
        set par(justify: false, leading: 0.4em)
        // A run of Latin words (Formula Student Korea) stays on one line. A lone word is left to the rule
        // that keeps words with Hangul whole, so e-모빌리티 is not split after its e.
        show regex("[A-Za-z]+( [A-Za-z]+)+"): box
        fsk-balanced(head(size: size * 3.4, weight: "bold", fill: ink, title))
      })
      // The logo below stands for the subtitle.
      if subtitle != none and logo == none {
        v(6mm)
        head(size: size * 1.5, weight: "medium", fill: muted, subtitle)
      }
      if date != none {
        v(if logo == none { 2mm } else { 6mm })
        head(size: size * if logo == none { 1.1 } else { 1.25 }, fill: muted, number-width: "proportional", spacing: 100%, date)
      }
      v(if logo == none { 32mm } else { 24mm })
      line(length: 100%, stroke: 0.6pt + hair)
      if logo != none {
        v(6mm)
        align(right, image("/" + logo, height: 10mm, alt: fsk-plain(if subtitle != none { subtitle } else { title })))
      }
    })
  }
  document-format.copy-title.update(_ => fsk-bookmark-title)
  if toc {
    pad(left: -gutter, {
      set text(font: fsk-head-font, tracking: 0em, number-width: "tabular")
      show fsk-toc-labels: none
      let toc-name = if toc-title != none { toc-title } else [목차]
      fsk-toc-heading(toc-name, block(below: 8mm, text(size: size * 2.2, weight: "bold", toc-name)))
      show outline.entry: it => context {
        let p = fsk-parts(it.element)
        let pg = fsk-page-of(it.element.location())
        let target = it.element.location()
        if it.level == 1 {
          block(above: gap(1), below: gap(0.35), sticky: true, link(target, grid(columns: (11mm, 1fr, auto), align: bottom,
            text(size: size * 1.4, weight: "bold", fill: accent, p.number),
            text(size: size * 1.08, weight: "bold", fill: ink, if p.title != none { p.title }),
            text(size: size * 0.92, weight: "bold", fill: accent, pg))))
        } else if it.level == 2 {
          block(above: gap(0.25), below: gap(0.1), sticky: true, link(target, grid(columns: (11mm, 1fr, auto), align: (left, left, right + bottom),
            text(size: size * 0.88, weight: "medium", fill: accent, p.number),
            text(size: size * 0.88, weight: "medium", fill: ink, p.title), text(size: size * 0.88, fill: muted, pg))))
        } else {
          block(above: gap(0.02), below: gap(0.02), link(target, pad(left: 11mm, grid(columns: (12mm, 1fr, auto), align: (left, left, right + bottom),
            text(size: size * 0.8, fill: muted, p.number), text(size: size * 0.8, fill: ink.lighten(15%), p.title),
            text(size: size * 0.8, fill: muted, pg)))))
        }
      }
      columns(2, gutter: 9mm, outline(title: none, depth: toc-depth))
    })
  }
  doc
}

// Centred on the Hangul around it (0.355em in Pretendard); the outset keeps the line height.
#let fsk-chip(label) = {
  let chip = fsk-chips.at(label, default: none)
  if chip == none { panic("chips.json에 없는 칩: [" + label + "]") }
  let size = 0.78em
  box(fill: rgb(chip.background), radius: 0.3em, baseline: -0.0793em,
    inset: (x: 0.36em), outset: (y: 0.27em),
    move(dx: chip.shift * size, dy: chip.rise * size,
      text(font: "Pretendard", size: size, weight: 500, fill: rgb(chip.color), tracking: 0em,
        number-width: "proportional", top-edge: "cap-height", bottom-edge: "baseline", label)))
}

// Typst breaks Hangul between syllables: box each word with Hangul in it, as keep-all does on the web.
// Left out: chip brackets, quotes Typst makes smart, and the Lua filter's word joiner, which glues a reference on.
// A closing . , : ; stays out too, to hang into the margin; no line starts with one.
#show regex("[^\\s\\[\\]\"'\u{2060}]*\\p{Hangul}(?:[^\\s\\[\\]\"'\u{2060}]*[^\\s\\[\\]\"'\u{2060}.,:;])?"): box
#show regex("\\[[^\\]\\n]+\\]"): it => fsk-chip(it.text.slice(1, -1))
