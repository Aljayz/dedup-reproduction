// Panel comments from the thesis defense, as a standalone Typst document.
//
// Source: transcribed/polished_comments.md
// Scope:  every comment recorded after the defense — the five of Sir Lucman,
//         the thirteen of Ma'am Johaira, and the four of the adviser,
//         Sir Jojo.
//
// Build:  typst compile pane_comments.typ pane_comments.pdf

#set document(
  title: "Panel Comments",
  author: "Albert Jay B. Rosique",
)

#set page(
  paper: "a4",
  margin: (x: 2.54cm, y: 2.54cm),
  numbering: "1",
)

#set text(
  font: "Liberation Serif",
  size: 11pt,
  lang: "en",
  region: "ph",
)

#set par(
  justify: true,
  leading: 1em,
  spacing: 1.1em,
)

#set enum(
  numbering: "1.",
  indent: 1.2em,
  body-indent: 0.8em,
  spacing: 0.9em,
)

#show heading.where(level: 1): it => block(
  above: 2.2em,
  below: 1em,
)[
  #text(size: 12.5pt, weight: "bold")[#it.body]
  #v(-0.35em)
  #line(length: 100%, stroke: 0.4pt + luma(150))
]

#align(center)[
  #text(size: 15pt, weight: "bold")[Panel Comments]

  #v(0.9em)

  #text(size: 11pt)[_A Hybrid Pthreads-MPI Framework for Optimizing Data Deduplication in a Cloud Storage System_]

  #v(0.5em)

  #text(size: 11pt)[Albert Jay B. Rosique]
]

= Sir Lucman

+ *Architectural Diagram:* Do not use AI-generated architectural diagrams. Create a clean, accurate diagram yourself that reflects the actual system flow.
+ *SHA-256 Overhead:* Add literature and citations on SHA-256 hashing overhead in Chapter 2 so the computational cost is properly grounded.
+ *Definition of "Node":* Define what a "node" means in the Definition of Terms. Be specific about what a node represents in this architecture rather than leaving it ambiguous.
+ *Performance Comparison:* Compare the performance of existing systems directly—focus on performance metrics rather than general feature comparisons.
+ *Recommendations (Fault Tolerance & Load Balancing):* In the recommendations, include a decentralized approach with load balancing for fault tolerance, and address fault tolerance / load balancing for the centralized setup as well.

= Ma'am Johaira

+ *Abstract (Less Mathematical / More Readable):* The abstract is too mathematical and bogged down by notation and parameter variables (such as $N >= 2$, $N = 1, 2, 3, 4$, $K = 1$, $K = 8$, exact seek counts like 655,360, and dense strings of speedup/throughput numbers). Avoid writing the abstract like a formula sheet—keep it clear, high-level, and accessible to readers while saving the granular metrics and notation for Chapter 4.
+ *Fair Dataset Sizes:* The dataset sizes between centralized (5 GB) and decentralized (10 GB) are not fair for a comparison. Use the *same dataset size (5 GB)* for both architectures so the comparison is valid.
+ *Alternative to `MPI_Scatterv`:* Look into whether there is a better alternative to `MPI_Scatterv` for the centralized architecture to optimize it and make centralized execution more effective.
+ *Recent References:* Most of the references are outdated. For publication, keep references as recent as possible—ideally within the last 5 years—so we do not run into issues during review.
+ *Updated Literature:* Gather up-to-date literature on _data deduplication_, _MPI_, _Pthreads_, and _hybrid Pthreads–MPI_.
+ *Test Cases & Formula:* Explain how the number of test cases was determined. Present the full *test cases matrix*, and include the formula used to derive the test cases if applicable.
+ *Statistical Wording:* Do not use "statistically significant" when there is no inferential statistical test (such as ANOVA) and you only have means or averages. Use neutral, accurate phrasing instead, such as _"measured,"_ _"observed,"_ or _"recorded."_
+ *Descriptive Statistics:* Include proper descriptive statistics—such as mean/average and standard deviation—in the results.
+ *Cloud Storage Justification & MinIO:* Given the title's reference to a cloud storage system, clarify what cloud storage is used. Use *MinIO* in the simulation/setup and document it properly in the manuscript—not just in the recommendations—including in the data diagrams, since MinIO supports the _"in a Cloud Storage System"_ claim.
+ *Setup Documentation:* Take photos of the actual hardware/cluster setup to include in the appendices.
+ *Baseline & Existing Framework Comparison:* Compare and evaluate the performance of the proposed hybrid framework against baseline implementations and existing deduplication frameworks.
+ *Node Failure Limitation:* State clearly in the Scope and Limitations that when a node goes down, the process stops.
+ *Figures:* Replace any AI-generated figures with your own manually created figures.

= Sir Jojo (Adviser)

+ *Fair Comparison:* Do not compare results using uneven datasets. Re-run the experiment with a fair dataset (5 GB across the comparison).
+ *Scope vs. Recommendations:* Move out-of-scope items into the Recommendations section instead of keeping them as unaddressed gaps.
+ *Scope and Limitations:* Document hardware limitations, setup limitations, and network limitations clearly under Scope and Limitations.
+ *Dynamic Fault Tolerance:* Add a recommendation for *dynamic fault tolerance*—specifically, if a node goes down mid-process, workloads should dynamically load-balance across the remaining healthy nodes.
