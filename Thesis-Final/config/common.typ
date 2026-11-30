// The thesis title is written once here; the title page and the PDF metadata
// both read it, so an edit cannot leave one of them stale. The printed title
// breaks after "Optimizing", the boundary between the framework and the
// application it is built for.
#let thesis-title = "A Hybrid Pthreads-MPI Framework for Optimizing Data Deduplication in a Cloud Storage System"
#let thesis-title-display = thesis-title.replace(" Data Deduplication", "\nData Deduplication")

// The chapter.section.index number of a numbered figure, resolved at a given
// location.  counter(heading) is read at that location, never where the number is
// printed, because a reference or a list entry set in a later chapter must still
// show the target's chapter and section (Typst's own figure reference evaluates
// the numbering where the reference is written: an equation of 3.3 cited from
// 3.1 prints as 3.1.n).  This is the only place the "1.1.1" pattern is written, so
// the caption, the tag beside an equation, a @reference and a List of
// Tables/Figures/Equations entry are formatted by one piece of code and cannot
// drift apart.
#let figure-number(index, loc) = context {
  let h = counter(heading).at(loc)
  numbering("1.1.1", h.at(0, default: 0), h.at(1, default: 0), index)
}

// The figure numbering function itself, which runs at the figure's own location.
#let hierarchical-numbering(..num) = figure-number(num.pos().first(), here())

#let eq(body, caption: []) = {
  figure(
    grid(
      columns: (1fr, auto),
      body,
      context {
        // The section counter restarts at every level-2 heading (config/format.typ),
        // so this is chapter.section.index; figure-number keeps the tag, the
        // reference and the List of Equations on the same formula.
        let index = counter(figure.where(kind: "equation")).at(here()).first()
        [(eq. #figure-number(index, here()))]
      },
    ),
    kind: "equation",
    supplement: [Eq.],
    caption: caption,
  )
}

// Table from a CSV in thesis-data/tables/.  The base directory is written here,
// next to this file, because Typst resolves relative paths against the file that
// contains the call: this keeps every chapter compilable whatever --root is set to.
// The argument may be a bare file name ("coverage.csv") or a longer path such as
// "/thesis-data/tables/coverage.csv"; only the base name is used, so an editor
// holding an older copy of one call site cannot break the build.
#let datatable(file, n, size: 8pt, inset: 3.5pt) = {
  let path = "../thesis-data/tables/" + file.split("/").last()
  // Table cells must not inherit the body's double spacing: a header cell that
  // wraps to two lines would otherwise open a full blank line between them.
  set par(leading: 0.65em, spacing: 0pt)
  // Column widths follow the longest entry in each column, so a wide header is
  // not forced into the same slot as a two-character node count. Equal columns
  // at 8 pt break units such as "MB/s" across lines in the eight-column tables.
  let rows = csv(path)
  let head = rows.first()
  let body = rows.slice(1)
  let weights = range(n).map(c => {
    let cells = (head.at(c),) + body.map(r => r.at(c))
    // A header may carry an explicit line break; size the column to its longest
    // line rather than to the whole label.
    calc.max(4, cells.fold(0, (acc, v) => calc.max(acc,
      v.split("\\n").fold(0, (m, line) => calc.max(m, line.len())))))
  })
  text(size: size, table(
    columns: weights.map(w => w * 1fr),
    stroke: 0.4pt,
    inset: inset,
    align: center,
    table.header(..csv(path).first().map(strong)),
    ..csv(path).slice(1).flatten(),
  ))
}

// Two-panel table for the dataset-size sensitivity: the upper panel prints both
// engines over the same K = 1, 4, 8 grid, and the lower panel prints the
// sequential denominator, the per-engine speedup, the matched-K8 ratio and the
// row CV.  Every ratio in the lower panel can therefore be recomputed from the
// cells printed above it or beside it; no engine is compressed to one cell while
// the other is expanded.
#let sizetable(file, size: 7.6pt, inset: 2.4pt) = {
  let path = "../thesis-data/tables/" + file.split("/").last()
  let rows = csv(path)
  let head = rows.first()
  let body = rows.slice(1)
  let panel(cols) = {
    let weights = cols.map(c => {
      let cells = (head.at(c),) + body.map(r => r.at(c))
      calc.max(4, cells.fold(0, (acc, v) => calc.max(acc,
        v.split("\\n").fold(0, (m, line) => calc.max(m, line.len())))))
    })
    table(
      columns: weights.map(w => w * 1fr),
      stroke: 0.4pt,
      inset: inset,
      align: center,
      table.header(..cols.map(c => strong(head.at(c)))),
      ..body.map(r => cols.map(c => r.at(c))).flatten(),
    )
  }
  set par(leading: 0.65em, spacing: 0pt)
  block(breakable: false, text(size: size, [
    #text(size: 8.2pt, weight: "bold")[Throughput at four nodes (MB/s)]
    #v(2pt)
    #panel(range(0, 8))
    #v(7pt)
    #text(size: 8.2pt, weight: "bold")[Derived quantities]
    #v(2pt)
    #panel((0, 1, 8, 9, 10, 11))
  ]))
}
