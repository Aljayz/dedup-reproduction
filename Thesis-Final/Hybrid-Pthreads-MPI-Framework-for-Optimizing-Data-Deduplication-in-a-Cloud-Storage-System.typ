#import ("./config/format.typ"):format, running-head
#import "config/layout.typ":layout

#show: layout
#show: format

#set page(numbering: "i")

#set page(
  paper: "a4",
  margin: (right: 2.54cm, left: 3.81cm, top: 2.54cm, bottom: 2.54cm),
)

#set par(
  justify: true,
  leading: 1em,
  spacing: 1em,
)

#include "Title-to-Abstract/index.typ"
#include "table-of-contents/index.typ"

#set page(numbering: "1")
#counter(page).update(2)

// Running head from the first body page onward; the front matter carries none.
#set page(header: running-head())

#set par(
  justify: true,
  leading: 2em,
  spacing: 2em,
)

#set enum(indent: 3em)

#include "chapter/01/index.typ"
#pagebreak()
#include "chapter/02/index.typ"
#pagebreak()
#include "chapter/03/index.typ"
#pagebreak()
#include "chapter/04/index.typ"
#pagebreak()
#include "chapter/05/index.typ"
#pagebreak()
#include "chapter/06/index.typ"
#pagebreak()
#include "chapter/07/index.typ"
#pagebreak()
// Page numbering continues through the bibliography: the Table of Contents
// cites a page for REFERENCES, so that page must print its number like every
// other page in the body.
// Title rendered here so the heading can be followed by one blank line;
// the bibliography's own title sits flush against reference [1].
#heading(level: 1, outlined: true, bookmarked: true)[REFERENCES]
#v(1em)
// Stock APS plus one clause (config/aps-doi.csl): the DOI, which APS omits.
#bibliography("references.yml", style: "config/aps-doi.csl", title: none)
#pagebreak()
#include "appendices/index.typ"
