// Response to the panel comments, with the place in the revised manuscript
// where each one is answered.
//
// One row per panel comment (18: Sir Lucman 5, Ma'am Johaira 13).
// Page numbers are the folios printed on the manuscript pages (the abstract is
// p. v, the body runs to p. 129), so they match its table of contents and its
// page footers rather than the PDF viewer's page indices.
//
// Source of the comments: transcribed/pane_comments.typ (panel members only;
// the adviser's section is excluded, as in that document).
//
// Build:  typst compile compliance_matrix.typ compliance_matrix.pdf

#set document(
  title: "Response to the Panel Comments",
  author: "Albert Jay B. Rosique",
)

#set page(
  paper: "a4",
  flipped: true,
  margin: (x: 1.7cm, y: 1.6cm),
  numbering: "1",
)

#set text(
  font: "Liberation Serif",
  size: 9pt,
  lang: "en",
  region: "ph",
)

#set par(justify: true, leading: 0.85em, spacing: 0.9em)

#let cell(body) = text(size: 8.5pt, body)

#let panel-heading(name, count) = block(above: 1.4em, below: 0.7em)[
  #text(size: 10.5pt, weight: "bold")[#name]
  #text(size: 9pt)[ (#count comments)]
  #v(-0.5em)
  #line(length: 100%, stroke: 0.4pt + luma(130))
]

// Three-column panel table: Comment | Where addressed | Status.
#let panel-table(rows) = table(
  columns: (1fr, 1.45fr, 0.95fr),
  inset: (x: 5pt, y: 4pt),
  stroke: 0.4pt + luma(140),
  align: (left + top, left + top, left + top),
  table.header(repeat: true)[*Comment*][*Where I addressed it (section, page)*][*Status*],
  ..rows.flatten(),
)

#align(center)[
  #text(size: 14pt, weight: "bold")[Response to the Panel Comments]

  #v(0.45em)

  #text(size: 10pt)[_A Hybrid Pthreads-MPI Framework for Optimizing Data Deduplication in a Cloud Storage System_]

  #v(0.25em)

  #text(size: 9pt)[Albert Jay B. Rosique]
]

#v(0.8em)

#par(justify: true)[
  This is the list of comments from the defense, with the section and page where I answered each one. The page numbers are the folios printed on the manuscript pages, so they match its table of contents and its page footers: the abstract is p. v and the body ends at p. 129. Where a comment is not fully closed, the status column says what is still missing.
]

#panel-heading[Sir Lucman][5]

#panel-table((
  // 1
  (cell[Do not use AI-generated architectural diagrams; draw a clean, accurate diagram of the actual system flow.],
   cell[I redrew all of them as Graphviz diagrams: Figures 3.1.1 (p. 27), 4.1.1 (p. 43), 5.2.1 (p. 65), 5.3.1 (p. 69), 5.4.1 (p. 72), 5.5.1 (p. 74), 5.6.1 to 5.6.3 (pp. 78–83) and 5.7.1 to 5.7.3 (pp. 85–88). The source files are kept beside the chapters, and Sec. 4.1.5 (p. 48) states that every figure is rebuilt from a source file kept with the manuscript.],
   cell[Done.]),
  // 2
  (cell[Add literature and citations on SHA-256 hashing overhead in Chapter 2 so the cost is properly grounded.],
   cell[Sec. 2.1.2 (p. 12) now explains the cost of hashing and cites the recent work on it. I also compare it with hardware SHA-256 in Sec. 6.10 (pp. 115–116).],
   cell[Done.]),
  // 3
  (cell[Define “node” precisely in the Definition of Terms.],
   cell[Appendix A (p. 142) now defines it as one complete computer in the cluster, with its cores, memory and storage stated.],
   cell[Done.]),
  // 4
  (cell[Compare existing systems on performance metrics rather than on general features.],
   cell[Table 2.3.1 in Sec. 2.3 (p. 24) compares the existing systems and explains why I did not put their throughput numbers side by side: they were measured on different hardware, at different chunk sizes and duplication levels. Sec. 6.10 (pp. 115–116) compares the parts that can be compared, which are how the systems scale, where the bottleneck sits, and how much coordination costs.],
   cell[Partly done. The blocks of raw numbers are still not there, and Sec. 2.3 says why.]),
  // 5
  (cell[In the recommendations, add a decentralized approach with load balancing for fault tolerance, and cover fault tolerance and load balancing for the centralized setup too.],
   cell[Sec. 7.2.1 (p. 126) covers the centralized side, where I recommend a recoverable orchestrator with checkpointing. Sec. 7.2.2 (p. 126) covers the decentralized side, with the partitioned index, the tree exchange and load balancing when the digest distribution is uneven. Sec. 7.2.3 (p. 127) is general.],
   cell[Done.]),
))

#panel-heading[Ma’am Johaira][13]

#panel-table((
  // 1
  (cell[The abstract is too mathematical; remove the notation and dense parameter strings and keep it readable.],
   cell[I rewrote the abstract (p. v). There is no notation left in it, and the numbers are cut down to the headline result; the rest is left to Chapter 6.],
   cell[Done.]),
  // 2
  (cell[The dataset sizes were not fair (5 GB centralized against 10 GB decentralized); use the same size for both architectures.],
   cell[Both engines are measured at 5 GB in Sec. 6.6 (pp. 101–103). Sec. 1.2 (p. 4) states the requirement, Sec. 3.4.4 (p. 40) shows the paired matrix, and Sec. 6.9 (p. 111) shows that the deduplication ratio is identical in every pair.],
   cell[Done.]),
  // 3
  (cell[Look into a better alternative to `MPI_Scatterv` so that the centralized architecture can be optimised.],
   cell[Sec. 5.2.1 (pp. 66–68) examines five alternatives. I compared them on paper rather than re-running, because the limit is the single link out of rank 0 and none of the five removes that cost. The structural remedy is in Sec. 7.2.1 (p. 126).],
   cell[Done.]),
  // 4
  (cell[Most references are outdated; keep them as recent as possible, ideally within five years, for publication.],
   cell[I rebuilt the bibliography (pp. 130–141). Of the 81 entries, 52 are from 2022 to 2026. The older ones stay only where the claim is an old one, and they are identified that way in Sec. 2.1 (p. 10).],
   cell[Done.]),
  // 5
  (cell[Gather up-to-date literature on data deduplication, MPI, Pthreads and hybrid Pthreads–MPI.],
   cell[Sec. 2.1.1 to 2.1.4 (pp. 10–15) now carries the recent work on foundations, bottlenecks, MPI and shared memory, and hybrid models. Sec. 2.2 (pp. 19–23) covers the taxonomy and chunking papers.],
   cell[Done.]),
  // 6
  (cell[Explain how the number of test cases was determined; show the test-case matrix and the formula used.],
   cell[Appendix E.1 (p. 180) gives the formula, $R = 3 times 2 times sum_(s in S) [1 + 3 + 9 + 16 + 4 N_w (s)]$, and Table E.1.1 (p. 180) lists what comes out of it, family by family. The counting is also explained in Sec. 3.4.4 (p. 40).],
   cell[Done.]),
  // 7
  (cell[Do not use “statistically significant” without an inferential test; use neutral wording such as measured, observed or recorded.],
   cell[The phrase is gone from the whole manuscript. Sec. 3.5 (p. 41) explains that no hypothesis is stated in inferential terms, and the only test I report is in Appendix E.2 (p. 181), where it is labelled exploratory.],
   cell[Done.]),
  // 8
  (cell[Include descriptive statistics such as the mean and standard deviation.],
   cell[The throughput tables in Sec. 6.2 to 6.9 (pp. 91–114) now give the mean with its replicate standard deviation, and the scaling tables also give the coefficient of variation. Appendix B (pp. 147–156) has the aggregated versions.],
   cell[Done.]),
  // 9
  (cell[Clarify which cloud storage is used, and document MinIO in the manuscript, including in the data diagrams, to support the title’s claim.],
   cell[MinIO is named in Sec. 1.5 (p. 6), Sec. 2.1.1 (p. 10), Sec. 2.4 (p. 25), Sec. 4.2.5 (pp. 55–57) where the object store and the staging transport are described, Sec. 7.2.3 (p. 127), Appendix A.2 (p. 142) and Figure 1.1.1 (p. 2). Figures 5.2.1 (p. 65) and 5.4.1 (p. 72) now label the S3-compatible object store as the staging transport that feeds each engine's local read, drawn outside the measured path.],
   cell[Done.]),
  // 10
  (cell[Photograph the actual hardware and cluster setup for the appendices.],
   cell[Appendix E.3 (p. 182) documents the testbed instead of photographing it: a system report read from the four nodes, giving processor, memory, storage, wireless adapter and kernel; a layout diagram of the nodes and the access point; and an extract of the campaign console record.],
   cell[Partly done. The hardware is documented by a system report and a layout diagram, but no photographs were taken.]),
  // 11
  (cell[Compare and evaluate the framework against baseline implementations and existing deduplication frameworks.],
   cell[The sequential baseline is in Sec. 6.2 (p. 91) and the MPI-only baseline in Sec. 6.3 (p. 93). The two engines are compared in Sec. 6.6 (pp. 101–103), and the published systems in Sec. 6.10 (pp. 115–116).],
   cell[Done.]),
  // 12
  (cell[State in Scope and Limitations that the process stops when a node goes down.],
   cell[Sec. 1.5 (p. 6) states it as the fifth limitation: when a node goes down, the process stops. The same limitation is behind Sec. 7.2.1 and 7.2.2 (p. 126).],
   cell[Done.]),
  // 13
  (cell[Replace AI-generated figures with your own manually created figures.],
   cell[All of them are redrawn. The diagrams, Figures 3.1.1 to 5.7.3 (pp. 27–88), come from Graphviz source files, and the eight data charts, 6.3.1 to 6.9.1 (pp. 94–114), from a matplotlib script. Sec. 4.1.5 (p. 48) says so in the text.],
   cell[Done.]),
))

#v(1em)

#text(size: 8.5pt)[
  Sixteen of the eighteen comments are done. Two are partly done: the direct comparison of published throughput figures, which Sec. 2.3 explains; and the testbed photographs, which Appendix E.3 answers with a system report and a layout diagram because no photograph was supplied. No item is still pending.
]
