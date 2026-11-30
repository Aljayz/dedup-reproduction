#import "common.typ": figure-number

#let figure-format(doc) = {
  
  // List of Tables / List of Figures formatting
  show outline.entry.where(level: 1): it => {
    context {
      let el = it.element
      let kind = el.kind
      // Appendix tables and images carry their own lettered numbering
      // (B.4.1, C.2.1), set per figure, rather than the chapter.section.index
      // scheme used in the body.
      let appendix = kind == "appendix-table" or kind == "appendix-image"

      // Equations, tables and figures share chapter.section.index through the one
      // helper the caption and the references also use; only appendix tables and
      // images carry a lettered scheme of their own.
      let num = if appendix {
        numbering(el.numbering, ..counter(figure.where(kind: kind)).at(el.location()))
      } else {
        figure-number(counter(figure.where(kind: kind)).at(el.location()).first(),
          el.location())
      }

      // Determine supplement from element kind
      let supplement = if kind == "appendix-image" {
        "Figure"
      } else if kind == table or appendix {
        "Table"
      } else if kind == "equation" {
        "Equation"
      } else {
        "Figure"
      }

      // Render: "Table 6.9.1  Caption Text ...... 42", wrapped in a link to the
      // entry's target so a click anywhere on the line jumps to the table or
      // figure, as the table of contents' entries already do.
      link(
        el.location(),
        strong(supplement + " " + num + "  ") + it.body()
          + box(width: 1fr, repeat[ . ])
          + it.page(),
      ) + "\n"
    }
  }
  
  doc
}
