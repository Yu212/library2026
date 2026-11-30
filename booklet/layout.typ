// Page dimensions above this template are supplied by the booklet configuration.
#let mono = "Source Code Pro"
#let gothic = "Harano Aji Gothic"
#let mincho = "Harano Aji Mincho"
#let gutter = 0.996pt
#let basic-size = 7.970pt
#let code-step = 8.518pt
#let chapter-gap = 2mm
#let body-top = calc.max(top-margin - 13.9pt, 0pt)
#let body-bottom = calc.max(bottom-margin + 22.1pt, 0pt)
#let column-top = body-top + 0.73pt
#let header-rule-y = body-top - 1.54pt
#let header-stroke = 0.398pt
// 段頭では above が消えるので、ヘッダー罫線の下に既にある余白をその分に充てる。
#let header-clearance = column-top - (header-rule-y + header-stroke / 2)
#let chapter-inset = chapter-gap - header-clearance
#set text(font: (mono, gothic), size: basic-size, lang: "ja",
          ligatures: false, kerning: false, hyphenate: false, cjk-latin-spacing: none)
#set par(leading: 1.4pt, spacing: 0pt, justify: false)
#set block(spacing: 0pt)
#set columns(gutter: gutter)
#set page(paper: "a4", columns: 2,
  margin: (left: left-margin, right: right-margin, top: column-top, bottom: body-bottom + 4pt),
  foreground: context {
    place(top + left, dx: left-margin, dy: body-top - 11.90pt,
      block(width: 210mm - left-margin - right-margin)[
        #set text(size: 9.664pt, top-edge: "cap-height", bottom-edge: "baseline")
        #header-text #h(1fr) #text(size: 9.963pt, counter(page).display())
      ])
    place(top + left, dx: left-margin, dy: header-rule-y,
      line(length: 210mm - left-margin - right-margin, stroke: header-stroke))
  })
#set heading(numbering: none)
#show heading: it => block(sticky: true, above: if it.level == 1 {header-clearance} else {2.95pt},
  inset: (top: if it.level == 1 {chapter-inset} else {0pt}), below: 2.9pt)[
  #set text(size: if it.level == 1 {11.955pt} else {9.963pt}, weight: "bold")
  #set text(top-edge: "bounds") if it.level == 1
  #it.body
]
#set table(inset: (x: 5.97pt, y: 1.1pt), stroke: 0.35pt)
#set list(spacing: 0pt, indent: 8pt, body-indent: 3pt)
#set enum(spacing: 0pt, indent: 8pt, body-indent: 3pt)
#show math.equation.where(block: true): set block(above: 2pt, below: 2pt)
#let rule(sticky: false) = block(height: 0.4pt, width: 100%, fill: luma(80%), spacing: 0pt, sticky: sticky)
#let chapter-toc(number, name, target) = context block(above: header-clearance, inset: (top: chapter-inset), below: 2.13pt)[
  #set text(weight: "bold", top-edge: "bounds", bottom-edge: -1.15pt)
  #grid(columns: (15pt, auto, 1fr, auto), align: horizon,
    number, name, repeat(gap: 4.45pt)[.], str(counter(page).at(target).first()))
]
#let toc-item(name, target) = context box[#name\(#counter(page).at(target).first()\)]
#let entry-list(body) = block(inset: (left: 9.963pt))[
  #set text(font: (mono, mincho), top-edge: 6.2pt, bottom-edge: "bounds")
  #set par(leading: 2.11pt, linebreaks: "optimized")
  #body
]
#let code-row(hash, offset, continued, wraps, body) = block(
  width: 100%, height: code-step + (if continued {1.68pt} else {0pt}), spacing: 0pt,
)[
  #set text(size: basic-size, weight: "bold", top-edge: "cap-height", bottom-edge: "baseline")
  #box(width: offset)[#text(size: 6.077pt, if continued {text(font: "New Computer Modern Math")[↪︎]} else {hash})]#box(body)
  #if wraps {place(right + top, text(size: 5.2pt, fill: luma(55%))[⌋])}
]
#let ink(color, body) = text(fill: rgb(color), body)
#let jp(body) = text(font: gothic, size: 7.372pt, weight: "medium", body)
#let prose(body) = {
  set text(font: (mono, gothic), size: 9.963pt, weight: "bold", top-edge: 7.5pt, bottom-edge: -2.5pt)
  set par(leading: 1.8pt, spacing: 1.5pt)
  set list(spacing: 1.85pt, indent: 4.5pt, body-indent: 4.8pt)
  show list: set block(above: 2pt, below: 4.5pt)
  set table(inset: (x: 5.97pt, y: 1.1pt))
  body
}
