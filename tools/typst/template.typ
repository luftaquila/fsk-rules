#import "/.engine/document-format.typ" as document-format

#let horizontalrule = line(start: (25%,0%), end: (75%,0%))

#set table(inset: 6pt, stroke: none)

$typst-template.typ()$

#set page(numbering: "1")

#show figure.where(kind: image): set figure(supplement: [그림])
#show figure.where(kind: table): set figure(supplement: [표])
#show figure: set figure.caption(position: bottom)

$typst-show.typ()$

#show: document-format.apply
$body$
