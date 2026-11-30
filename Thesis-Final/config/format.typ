#import "common.typ": figure-number, hierarchical-numbering, thesis-title-display

// Chapter names are used by the Table of Contents rows and by the running head,
// so they are defined once here rather than repeated in each.
#let chapter-names = (
  "INTRODUCTION",
  "REVIEW OF RELATED LITERATURE",
  "THEORETICAL FRAMEWORK",
  "METHODOLOGY",
  "ARCHITECTURAL DESIGN",
  "RESULTS AND DISCUSSION",
  "SUMMARY, CONCLUSIONS AND RECOMMENDATIONS",
)

// Heading bodies arrive as plain text ("CHAPTER 5") or as a sequence of text,
// colon and space nodes ("APPENDIX A: DEFINITION OF TERMS"), so the running head
// flattens either shape before it names the page.
#let heading-text(body) = {
  if body.has("text") { body.text }
  else if body.has("children") { body.children.map(heading-text).join("") }
  else if body.func() == text { body.text }
  else { "" }
}

// Running head: the chapter or appendix the current page belongs to, read from
// the level-1 headings themselves rather than kept in a hand-made list. A page
// that opens a chapter or an appendix carries no head, since its own title is
// already at the top of it. Front matter sets no header at all.
#let running-head() = context {
  let page-now = counter(page).at(here()).first()
  let heads = query(heading.where(level: 1))
  let page-of(h) = counter(page).at(h.location()).first()
  if heads.any(h => page-of(h) == page-now) { return }
  let prior = heads.filter(h => page-of(h) < page-now)
  if prior.len() > 0 {
    let title = heading-text(prior.last().body)
    let name = if title.starts-with("CHAPTER") {
      chapter-names.at(int(title.split(" ").last()) - 1)
    } else if title.contains(":") {
      title.split(":").first()
    } else {
      title
    }
  }
}

#let format(doc) = {

  // Table styling: center, caption at top, left-aligned caption, breakable
  show figure.where(kind: table): it => {
    set figure.caption(position: top)
    set align(center)
    set block(breakable: true)
    show figure.caption: set align(left)
    show figure.caption: set block(sticky: true)
    it
  }

  // Appendix table styling (excluded from List of Tables)
  show figure.where(kind: "appendix-table"): it => {
    set figure.caption(position: top)
    set align(center)
    set block(breakable: true)
    show figure.caption: set align(left)
    show figure.caption: set block(sticky: true)
    it
  }

  // Appendix image styling (numbered E.3.x, listed in the List of Figures)
  show figure.where(kind: "appendix-image"): it => {
    it
  }

  // Hierarchical numbering for figures, tables, and equations (Chapter.Section.Index)
  set figure(numbering: hierarchical-numbering)

  // Captions are set in a smaller size than the body; inheriting the body's double
  // spacing would open a blank line between the lines of a wrapped caption and make
  // it read as two paragraphs.
  show figure.caption: set par(leading: 0.65em, spacing: 0pt)

  // A reference to a numbered figure prints the number the figure itself carries,
  // computed at the figure's location (figure-number).  Without this rule Typst
  // evaluates the numbering where the reference is written: an equation of 3.3
  // cited from 3.1 would print as 3.1.n.  Appendix tables and images keep their
  // own lettered numbering (B.1, E.2), which is the element's numbering function.
  show ref: it => {
    let el = it.element
    if el == none or el.func() != figure {
      it
    } else if el.kind == "appendix-table" or el.kind == "appendix-image" {
      context {
        let values = counter(figure.where(kind: el.kind)).at(el.location())
        link(el.location(), [#el.supplement #numbering(el.numbering, ..values)])
      }
    } else {
      context {
        let index = counter(figure.where(kind: el.kind)).at(el.location()).first()
        link(el.location(), [#el.supplement #figure-number(index, el.location())])
      }
    }
  }

  // Appendix figures use B.1, B.2 sequential numbering (not chapter-based)
  show figure.where(kind: "appendix-table"): set figure(numbering: "B.1")
  show figure.where(kind: "appendix-image"): set figure(numbering: "B.1")

  // Equation figures carry the same chapter.section.index numbering as tables and
  // figures; the tag printed beside the body is built by the eq() helper in
  // config/common.typ and the outline entry uses this numbering function.
  show figure.where(kind: "equation"): it => {
    show figure.caption: []
    it
  }

  // Initialize chapter counter
  let chapterCount = counter("chapter")
  chapterCount.update(1)
  
  let titlePage = thesis-title-display

  let chapterNames = chapter-names

  // Table of Contents formatting
  show outline.entry.where(level: 1): it => {   
    if it.body() == [TITLE PAGE] {
      link(
        it.element.location(),
        it.indented("", strong("TITLE PAGE") + box(width: 1fr, repeat[ . ]) + "i"), 
      )
    } else {
      if it.body() == [CHAPTER 1] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(0)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 2] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(1)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 3] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(2)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 4] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(3)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 5] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(4)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 6] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(5)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else if it.body() == [CHAPTER 7] {
        link(
        it.element.location(),
        it.indented("", strong(it.body() + ": " + chapterNames.at(6)) + box(width: 1fr, repeat[ . ]) + it.page()), 
      )
      } else {
        link(
          it.element.location(),
          it.indented("", strong(it.body()) + box(width: 1fr, repeat[ . ]) + it.page()), 
        )
      }
    }
  }
  // Section and subsection headings get a trailing line break so the following
  // paragraph starts a fresh block and its `first-line-indent` applies. The
  // space before the heading comes from `block(above:)`; a leading line break is
  // deliberately avoided because the layout engine places it on the previous
  // page when the heading falls at a page top, which makes the outline report
  // that previous page for the heading. Reset figure/table counters here.
  show heading.where(level: 2): it => {
    // Every figure counter restarts with the section, which is what makes the
    // index in chapter.section.index mean "within this section".
    for kind in (table, image, "appendix-table", "appendix-image", "equation") {
      counter(figure.where(kind: kind)).update(0)
    }
    if it.body == [Summary of Findings] { set par(spacing: 0pt) }
    it + linebreak()
  }
  show heading.where(level: 2): set block(above: 2.5em, below: 0.85em)
  show heading.where(level: 3): it => {
    if it.body == [Quanti] { set par(spacing: 0pt) }
    it + linebreak()
  }
  show heading.where(level: 3): set block(above: 1.8em, below: 0.6em)
  show heading.where(level: 4): it => {
    linebreak() + it + linebreak()
  }

  // Header level 1 centered (but exclude TOC and References)
  show heading.where(level: 1): it => {
    set par(spacing: 0em)
    align(center, block(
      if it.body == [TITLE PAGE] {
        titlePage
      }else if it.body == [CHAPTER 1] {
        it.body + "\n" + chapterNames.at(0)
      } else if it.body == [CHAPTER 2] {
        it.body + "\n" + chapterNames.at(1)
      } else if it.body == [CHAPTER 3] {
        it.body + "\n" + chapterNames.at(2)
      } else if it.body == [CHAPTER 4] {
        it.body + "\n" + chapterNames.at(3)
      } else if it.body == [CHAPTER 5] {
        it.body + "\n" + chapterNames.at(4)
      } else if it.body == [CHAPTER 6] {
        it.body + "\n" + chapterNames.at(5)
      } else if it.body == [CHAPTER 7] {
        it.body + "\n" + chapterNames.at(6)
      } else {
        it.body
      }
    ))
  }
  doc
}
