== Summary of Findings <7.1>
#par(first-line-indent: 3em)[The hybrid Pthreads-MPI design works, and its limit is coordination, not computation. Both engines hash in parallel within a node and coordinate across nodes, and both use the same Pthreads stage and the same SHA-256 digest. The centralized engine reaches 977.9 MB/s at a single node and four threads at 70% duplication, a speedup of 3.60 against its own sequential mean, which establishes that the intra-node tier delivers what the theory predicts (@6.4). The decentralized engine reaches 3,638.3 MB/s at four nodes and eight threads at the same duplication level, 9.27 against its own sequential mean, which establishes that the two tiers compose when the coordination they require is small (@6.5).]

#par(first-line-indent: 3em)[The data-distribution pattern dominates node count. At 5 GB and 70% duplication the centralized engine's throughput falls from 977.9 MB/s at one node and four threads to 34.3 at two nodes and one thread, and stays between 19.9 and 40.4 for every configuration with two or more nodes, with 94.4–98.7% of runtime inside collectives (@6.4). The decentralized engine's throughput rises monotonically with node count and reaches 83% node efficiency at one thread per node at 70% duplication (@6.3). The difference between the designs at 5 GB is a ratio of 46.7 to 57.0 at four nodes with one thread and up to 139.7 with eight threads, and it holds at every dataset size and duplication level wherever two or more nodes take part (@6.6, @6.7).]

#par(first-line-indent: 3em)[The mechanism is communication volume, and the measurement confirms the analysis. A design that distributes raw chunks moves 5,120 MB through its collectives—three quarters of the dataset across the orchestrator's interface at four nodes—while a design that partitions before the run and exchanges digests moves a global index of 6.9–12.8 MB, a factor of 400 to 740 (@5.4, @4.2.2.1). The centralized engine's throughput is the interconnect's payload rate—20–36 MB/s at 5 GB and three or four nodes against the link's measured 25 MB/s—which is what that analysis predicts and is not what a compute-bound pipeline looks like (@6.4, @6.7). The alternatives to `MPI_Scatter` analysed in @5.2.1 do not escape the constraint, because each either keeps the payload on one interface or removes the need for a distributing rank altogether.]

#par(first-line-indent: 3em)[Threading is second-order, and its value depends on the design. Raising the thread count from one to four multiplies throughput by 2.81 in the centralized engine at one node and by 2.52 in the decentralized engine at four nodes, but by only 1.16 in the decentralized engine at one node, where a single rank's read stream bounds the pipeline (@6.5). Threading beyond the physical core count does not pay: eight threads on four cores add 12% at four nodes and reduce throughput at one node (@6.4).]

#par(first-line-indent: 3em)[The ceiling on this testbed is the digest exchange. At four nodes and four threads the communication share is 42.1–51.3% and a fourth node adds 0.6–6.4% over the third at four threads (@6.5). This is the same term that would bind a deployment using hardware SHA-256: the next bottleneck @6.10 identifies and the next target @7.2 names.]

#par(first-line-indent: 3em)[A single node reverses the ordering. At one node the centralized engine is up to 2.4× faster than the decentralized engine at four threads, because it decouples the dataset read from the hashing loop and the decentralized engine does not (@6.6).]

#par(first-line-indent: 3em)[Each hypothesis stated in @3.5 is answered by that evidence. *H1* (intra-node threading) is supported in both engines: at a fixed node count, throughput rises with the thread count by far more than the between-replicate dispersion—2.81 at one node in the centralized engine, 2.52 at four nodes in the decentralized engine—and then yields almost nothing once threads exceed the four physical cores, where eight threads add 12% at four nodes and reduce throughput at one node (@6.4, @6.5). *H2* (inter-node scaling) is supported for the decentralized engine and rejected for the centralized one: decentralized throughput rises with node count at every size from 500 MB upward, by 2.7–3.3 times from one to four nodes at one thread per node, and at 100 MB it rises to three nodes before falling at four, where a run of a fraction of a second cannot amortise the collective's fixed cost (@6.7); the communication share is 12.9–22.7% at four nodes and one thread per node at 5 GB, whereas the centralized share stays between 94.4% and 98.7% from the second node onward and its throughput falls to the interconnect's payload rate (@6.4, @6.5). *H3* (architecture dominates thread count) is supported at every node count above one: at equal $N$ and $K$ the decentralized engine is 20.9–21.9 times faster at two nodes and 46.7–57.0 times faster at four with one thread, reaching 139.7 with eight, an order of magnitude more than the thread count delivers within either engine (@6.6). The single-node case, in which the centralized engine leads by 2.4×, bounds H3 instead of refuting it: it is the one configuration in which the distribution pattern moves no data between nodes.]

// The page column is read from the page counter at each evidence label, so a
// later re-pagination of Chapter 6 updates it instead of leaving it stale.
#let folio(label) = context counter(page).at(label).first()

#par(first-line-indent: 3em)[@tab-7-1 collects the three verdicts with the evidence that settles each.]

#figure(
  text(size: 8pt, {
    // Same cell paragraph setting as datatable(): the body's double spacing
    // inside a cell would open a blank line between every wrapped row line.
    set par(leading: 0.65em, spacing: 0pt)
    table(
      columns: (1.15fr, 1.3fr, 1.9fr, 0.6fr, 0.65fr, 0.5fr),
      stroke: 0.4pt,
      inset: (x: 3pt, y: 2pt),
      align: (left, left, left, left, left, center),
      table.header(
        [*Hypothesis*], [*Verdict*], [*Evidence*], [*Section*], [*Table*], [*Page*],
      ),
      [H1 intra-node threading],
      [Supported, both engines],
      [Rises with threads to the core count, above replicate dispersion, then flattens],
      [#link(<6.4>)[6.4], #link(<6.5>)[6.5]], [6.4.1, 6.5.1],
      [#folio(<tab-6-4>), #folio(<tab-6-5>)],
      [H2 inter-node scaling],
      [Supported decentralized, rejected centralized],
      [Rises with nodes; the centralized engine collapses at the second one],
      [#link(<6.4>)[6.4], #link(<6.5>)[6.5], #link(<6.7>)[6.7]],
      [6.4.1, 6.5.1, 6.7.1],
      [#folio(<tab-6-4>), #folio(<tab-6-5>), #folio(<tab-6-7>)],
      [H3 architecture dominates thread count],
      [Supported above one node],
      [Distribution pattern outweighs thread count by an order of magnitude],
      [#link(<6.6>)[6.6]], [6.6.1], [#folio(<tab-6-6>)],
    )
  }),
  caption: [Verdicts on the three hypotheses, with the evidence that settles each],
) <tab-7-1>

#par(first-line-indent: 3em)[Six specific objectives were set in @1.4, and each is answered by evidence in this chapter. (a) The review in @2.1 identifies hashing cost and index access as the computational limits and coordination volume as the communication limit; @6.2 measures the first at roughly 380 MB/s per core and @6.4 the second at 94.4–98.7% of runtime from the second node onward. (b) The two variant designs of @5.0 place Pthreads on the intra-node hashing stage and MPI on the digest exchange, and @6.4–@6.6 measure what each tier contributes. (c) The prototype and its sequential and MPI-only baselines were implemented and instrumented, and every run records hashing, index and communication time separately (@4.1.1, @6.9). (d) The campaign executed the synthetic matrix of five sizes and two duplication levels over one to four nodes and one to eight threads with three replicates per cell, 2,460 runs forming 1,230 pairs (@6.1), on a four-node commodity testbed rather than a simulated cluster; its weak-scaling coverage stops at two nodes at 3 GB and one node at 5 GB (@6.8). (e) Throughput, speedup, parallel efficiency, communication share and deduplication ratio are reported as means with standard deviations and per-cell coefficients of variation (@6.2–@6.9). (f) @6.10 compares the measured behaviour with published systems on the three properties that survive differences in hardware and corpus, and @7.2 derives the design recommendations; the exclusions stated in @1.5 bound both.]

#par(first-line-indent: 3em)[The general objective is met, and the answer to the question of @1.2 holds only where the distribution pattern allows it. The hybrid model does not deliver a gain by itself: the centralized design runs at 0.10× its own sequential rate at four nodes and leads only at a single node (@6.4, @6.6).]
