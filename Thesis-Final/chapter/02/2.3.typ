== Performance of Existing Deduplication Systems <2.3>

#par(first-line-indent: 3em)[@tab-2-3 sets the systems discussed above side by side. Its final column is deliberately qualitative, because the figures in these works are not commensurable: different hardware, different chunk sizes, different workloads and different duplication levels, and several report reduction ratios with no throughput at all. A single ranked table of megabytes per second would manufacture a precision the underlying studies do not support @leboudec2022 @zhai2023.]

#figure(
  {
    // Cells are short; justifying them opens rivers between the words.
    set par(justify: false)
    text(size: 8pt, hyphenate: false, table(
    columns: (1.35fr, 1.05fr, 1.05fr, 1.15fr, 1.5fr),
    align: (left, left, left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header(
      [*Study*], [*System class*], [*Dedup layer*], [*Parallelism evaluated*], [*Principal reported contribution*],
    ),
    [Quinlan and Dorward (2002) @quinlan2002], [Archival block store], [Whole-store, content-addressed], [None (single server)], [Established hash-addressed storage as a primitive; no ingest parallelism],
    [Zhu, Li and Patterson (2008) @zhu2008], [Inline backup appliance], [Stream-informed inline], [None (per appliance)], [Segment layout and locality that keep the index on disk],
    [Lillibridge et al. (2009) @lillibridge2009], [Cluster file system], [Inline, chunk-sampled], [Multiple nodes], [Sampling plus a backing store to avoid a full in-RAM index],
    [Debnath et al. (2010) @debnath2011], [Inline appliance], [Stream-informed, flash-resident index], [None (single node)], [Flash-resident chunk index with one read per lookup, 7–60× a disk-based index],
    [Meyer and Bolosky (2012) @meyer2012], [Enterprise primary storage], [Block-level, inline], [Per desktop pool], [Live storage reduced to about one third at deployment scale],
    [Xia et al. (2016) @xia2016], [Chunking algorithm], [Pre-dedup stage], [None (single thread)], [Normalised chunking that raises throughput and tightens size distribution],
    [Wan et al. (2022); Zhou et al. (2022) @wan2022 @zhou2022], [Chunking algorithms], [Pre-dedup stage], [None (single thread)], [Stable chunk boundaries under adversarial or shifted content],
    [Su et al. (2023) @su2023], [Distributed dedup cluster], [Routed, application-aware], [Multiple nodes], [Greedy routing that preserves fingerprint locality],
    [Jamil et al. (2025) @jamil2025], [Key-value store], [Fine-grained, per pair], [Single node, multi-threaded], [Space efficiency recovered inside a KV store],
    [Parast et al. (2025); Astsatryan et al. (2026) @parast2025 @astsatryan2026], [Object store (Ceph, Lustre)], [Storage layer only], [Cluster], [Storage-layer performance; ingest deduplication not parallelised],
    ))
  },
  caption: [Systems reviewed, by system layer and evaluated parallelism],
) <tab-2-3>

#par(first-line-indent: 3em)[Three patterns stand out. The strongest reduction results come from single-node or per-appliance designs evaluated without parallel ingest, so their ratios say nothing about scalability @zhu2008 @meyer2012. The works that do distribute deduplication across nodes put the coordination burden in a routing or placement layer, not a general-purpose message-passing layer; where the cost is reported, it is routing @su2023. The storage-layer work, object stores and parallel file systems, parallelises data placement thoroughly and leaves deduplication as a per-node component @parast2025 @astsatryan2026 @latham2024. None of them reports the communication share of runtime for a hybrid Pthreads-MPI deduplication pipeline on identical data across several dataset sizes, which is the comparison undertaken here.]
