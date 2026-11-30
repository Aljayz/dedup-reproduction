== Architectural Overview <5.1>

#par(first-line-indent: 3em)[The framework is one pipeline with two data paths. The *centralized* design gives a single orchestrator rank the dataset: it reads, distributes raw chunks to the workers, collects their digests, and partitions the global index back to the ranks that own it. The *decentralized* design reverses the arrangement. The dataset is pre-partitioned into one stream per node before the run, each rank reads only its own stream from local storage, and the collective that follows carries digests, not data. Both designs share the chunker, the SHA-256 hash, the thread-pool structure and the reconciliation interface, so the architectural difference is confined to how data reaches the compute ranks and, consequently, what has to cross the network.]

#par(first-line-indent: 3em)[Each design appears at both levels. @5.2 covers the centralized design at cluster level, including an analytic comparison of the alternatives to `MPI_Scatter` and why none of them removes the underlying constraint (@5.2.1). @5.3 turns to the centralized worker node, a passive receiver whose only control over its work is the size of the buffer it is handed. @5.4 covers the decentralized design at cluster level, where every rank is a peer and the partition function replaces the orchestrator. @5.5 then describes the decentralized node: a thread pool over a locally read partition, with private digest sets, a thread join and one lock-free merge. @5.6 and @5.7 formalise the data flow of each design, and the chapter closes with the storage abstraction both share (@5.7.4).]

#par(first-line-indent: 3em)[@tbl-engine-taxonomy sets the designs against the baselines they are measured against. Its quantities are design properties, not measurements: communication volume is what each design must move for a 5 GB dataset, counted where it crosses the network. The centralized scatter moves 5,120 MB in total, of which three quarters leaves rank 0 at four nodes. The measured shares appear in @6.4 and @6.5.]

#figure(
  block[
  #set text(size: 8.5pt)
  #set par(justify: false, leading: 0.65em, spacing: 0pt)
  #table(
    columns: (1.35fr, 1.5fr, 1.25fr, 1.3fr, 1fr),
    align: (left, left, left, left, left),
    stroke: 0.5pt,
    inset: 4pt,
    table.header([*Design*], [*How data reaches a rank*], [*What crosses the network*], [*Reconciliation*], [*Dataset*]),
    [Centralized], [Rank 0 reads the file and scatters slices], [Raw chunk data, 3,840 MB], [`MPI_Scatter` out, `MPI_Gather` in, `MPI_Scatterv` for index partitions], [5 GB],
    [Decentralized], [Each rank opens its own pre-partitioned stream], [Digests only, 6.9--12.8 MB], [`MPI_Gatherv` in, `MPI_Reduce` for counts], [5 GB],
    [Sequential baseline (both)], [One process reads the whole file], [Nothing], [None], [5 GB],
    [MPI-only baseline (both)], [Distribution pattern of the parent engine], [Per the parent engine], [Per the parent engine], [5 GB],
  )
  ],
  caption: [Engine taxonomy and design-level communication volumes at 5 GB],
) <tbl-engine-taxonomy>

#par(first-line-indent: 3em)[Across @5.2 to @5.7 the chunk size, hash, index container, thread-pool structure, the share of runtime spent hashing at a given thread count, and the reconciliation semantics stay fixed, and one property changes: whether a rank receives its bytes over the network or reads them from its own disk. @6.6 reports the consequence, a throughput ratio of 47× to 140× at four nodes depending on thread count. That ratio cannot be attributed to the parallel programming model, since the model is identical in both cases.]
