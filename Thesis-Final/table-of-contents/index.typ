#set page(numbering: "i")
= TABLE OF CONTENTS
#v(1em)
#outline(title: none)

#pagebreak()
#import ("../config/figure-format.typ"):figure-format
#show: figure-format

= LIST OF TABLES
#v(1em)
#{
  // The list ends within a page or two of the break, so an entry that wraps to
  // two lines would otherwise print its caption on one page and its folio on
  // the next.  Keeping each entry whole costs no page: the list still sets in
  // two pages.
  show outline.entry: it => block(breakable: false, it)
  outline(title: none, target: figure.where(kind: table).or(figure.where(kind: "appendix-table")))
}
#pagebreak()
= LIST OF FIGURES
#v(1em)
#outline(title: none, target: figure.where(kind: image).or(figure.where(kind: "appendix-image")))

#pagebreak()
= LIST OF EQUATIONS
#v(1em)
#outline(title: none, target: figure.where(kind: "equation"))
