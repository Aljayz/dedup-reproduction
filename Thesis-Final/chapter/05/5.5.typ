== Centralized Data Flow and Synchronisation Protocol <5.6>
#par(first-line-indent: 3em)[The centralized protocol has two phases, and almost all of its volume is in the first: the iterative scatter-hash-gather loop carries every byte of the dataset through rank 0's interface, while the post-loop phase that partitions and distributes the index carries a few megabytes. What follows traces a chunk through both.]

=== Chunk Lifecycle <5.6.1>
#par(first-line-indent: 3em)[@fig-centralized-chunk-lifecycle shows seven stages. In stage 1 rank 0 reads a step of 2,048 chunks (16 MB at four ranks) from disk. In stage 2 it packs the step into per-rank blocks of 512 chunks and enters `MPI_Scatter`. In stage 3 each worker receives its slice. In stage 4 the worker's threads hash the slice and write digests into disjoint slots. In stage 5 the worker returns the digests with `MPI_Gather` and the loop continues until the dataset is exhausted. In stage 6 rank 0 assigns each digest to an owner, broadcasts counts, scatters partitions, and each rank builds its set. In stage 7 rank 0 reduces the unique counts and computes the ratio. Stages 1–5 repeat once per step; stages 6–7 execute once.]

#figure(
  image("figures/centralized-chunk-lifecycle.svg", width: 45%),
  caption: [Lifecycle of a chunk in the centralized architecture],
) <fig-centralized-chunk-lifecycle>

#pagebreak()
=== Inter-Node Communication Protocol <5.6.2>
#par(first-line-indent: 3em)[@fig-inter-node-comm-centralized shows the five collectives and the volumes they carry, and @tbl-comm-centralized accounts for every byte the protocol moves. Two phases again: the iterative scatter-hash-gather loop, then the post-loop index partition and distribution. The accounting is explicit because it settles the question the architecture raises: the centralized design is slow because its payload is large, not because its protocol is complicated.]

#figure(
  image("figures/inter-node-comm-centralized.svg", width: 80%),
  caption: [Communication protocol between nodes in the centralized architecture],
) <fig-inter-node-comm-centralized>

#figure(
  text(size: 8pt, table(
    columns: (1.55fr, 0.95fr, 1.5fr, 0.55fr, 1fr),
    align: (left, left, left, center, right),
    stroke: 0.4pt,
    inset: 4pt,
    table.header([*Collective*], [*Direction*], [*Payload per call*], [*Calls*], [*Total*]),
    table.hline(stroke: 0.8pt),
    [`MPI_Bcast` (dataset size)], [root → all], [8 B], [1], [8 B],
    [`MPI_Scatter` (step data)], [root → all], [16 MB, 4 MB per rank], [320], [5,120 MB],
    [`MPI_Gather` (step digests)], [all → root], [64 KB, 16 KB per rank], [320], [20 MB],
    [`MPI_Bcast` (partition counts)], [root → all], [4·$N$ bytes], [1], [16 B],
    [`MPI_Scatterv` (index partitions)], [root → all], [6.9 MB, 1.7 MB per rank], [1], [6.9 MB],
    [`MPI_Reduce` (unique count)], [all → root], [8 B per rank], [1], [32 B],
    [`MPI_Reduce` (thread-time max/sum)], [all → root], [8 B per rank], [2], [64 B],
  )),
  caption: [Collectives in the centralized protocol at 5 GB with 70% duplication on four ranks. Payload per call and total are collective payloads; of the scatter's 5,120 MB, 3,840 MB crosses rank 0's interface at four ranks],
) <tbl-comm-centralized>

#par(first-line-indent: 3em)[In phase 1 the loop runs on 8,192-byte chunks with a fixed block of 512 chunks per rank per step, so at four ranks a step is $S = 2,048$ chunks (16 MB) and a 5 GB dataset of $|D| = 655,360$ chunks takes $m = |D|#"/"S = 320$ steps. The block size is set at compile time, so the step count follows from the configuration rather than from anything the run ledger records; the totals below do not depend on it, because rank 0 carries the dataset once whatever the block size. Each iteration scatters one step, so rank 0's single interface carries the dataset once over the run: 5,120 MB, against 20 MB returning as digests. The inbound figure follows from the chunk count, not from the duplication rate, because every chunk returns its 32-byte digest whether or not it proved unique; the reduction is therefore fixed at roughly 250× by the ratio of chunk size to digest size. Holding duplication constant in the comparison changes which digests are duplicates, not how many come back.]

#par(first-line-indent: 3em)[Phase 2 distributes the index. `MPI_Bcast` distributes per-rank counts, `MPI_Scatterv` distributes the index partitions, and `MPI_Reduce` aggregates unique counts. The scatter carries the unique digests, not every digest, so its volume is 6.9–12.8 MB at 5 GB depending on duplication (@5.4), between a third and two-thirds of what the gather returned, the difference being the duplicates the run discarded. The whole phase is under 0.2% of phase 1's bytes. The phase's cost lies in serial work rather than traffic: rank 0 must assign each digest it received to an owner and hand every rank a set it can build, work at the root that no collective parallelises. It is also the part of the design that the measured shares cannot see, because it happens after the clock's dominant term has already been spent.]

#par(first-line-indent: 3em)[Each collective was chosen for a property of its call site, not by default. The data scatter is fixed-length (`MPI_Scatter`) because every rank receives the same fixed number of chunks, and the final partial step is zero-padded to that length; the index scatter of phase 2 is variable-length (`MPI_Scatterv`) because the partitions are sized by each owner's unique count, which no rank can know before the loop finishes. The gather is fixed-length (`MPI_Gather`) because every rank returns one digest per chunk it was handed, a count both sides read off the step size. The variable-length variant would add a byte count and a displacement per rank and save nothing. The broadcast of counts precedes the index scatter for the same reason the scatter is variable-length: `MPI_Scatterv` needs a receive count and a displacement on every rank, not only at the root. The reductions carry one 64-bit counter each, the unique count plus a maximum and a sum of per-thread times behind the load-imbalance factor; all three are associative and need no ordering.]

#par(first-line-indent: 3em)[All five collectives are blocking, and the loop is synchronous by construction: rank $i$ cannot begin hashing step $j+1$ until it has received slice $j+1$, and rank 0 cannot pack step $j+1$ until gather $j$ has returned every rank's digests. A run therefore contains $m = 320$ serialisation points at which the whole job waits for its slowest participant, and 64 KB of digests crosses the network at each of them. The thread count cannot change that, because while a rank is inside a blocking collective its worker threads are parked. Raising $K$ from 1 to 8 moves throughput by less than 20% at three and four nodes (@6.4), and the threads spend the difference waiting rather than hashing.]

#par(first-line-indent: 3em)[The payload yields a closed-form lower bound on runtime. Rank 0 keeps its own slice, so $(N-1)/N$ of the dataset leaves through its own interface, and the transfer cannot finish before $|D| times (N-1) #"/" (N r)$ seconds, where $r$ is the link's payload rate. At four ranks and the measured 25 MB/s (@4.2.2.1) that bound is 154 s for 3,840 MB, and at three ranks 137 s for 3,413 MB; at the 512-chunk block rank 0 sends 12 MB out and takes 64 KB back per step, about 0.5 s at that rate, and 320 such steps exhaust it; another block size changes the step count and the per-step split, not the bound. The bound depends on $N$ only through that fraction, which approaches one as ranks are added. Measured communication times sit above it, 171–265 s at four ranks and 138–219 s at three (@6.4), implying effective rates of 15–25 MB/s against the 25 MB/s recorded per node pair, the difference being channel occupancy and the identity of the slowest participant. That correspondence, rather than the absolute rate, is the evidence that the centralized design is saturated on the interconnect.]

#par(first-line-indent: 3em)[Three hundred and twenty synchronisation points at four ranks, and 640 at two, also make every replicate wait on its slowest participant at each step, and the effect is visible in the replicate dispersion. The centralized family's median coefficient of variation is 1.5% and its maximum 9.6%, the latter at two nodes and eight threads (@6.4), where a run lasts about two minutes and a step about 0.2 s. A step that completes 10% late is therefore 0.02 s, far short of the 11.5 s that a 9.6% spread on a two-minute run represents, so the dispersion reflects the run as a whole, the link and which participant is slowest, rather than the accumulated tail of individual steps; it is not evidence of instability in the hashing stage.]

#par(first-line-indent: 3em)[The distinction between the two architectures is therefore a ratio of payloads, not a difference in protocol complexity. Both designs perform a scatter-shaped and a gather-shaped exchange; in the centralized design the scatter carries raw bytes once per step, and in the decentralized design it carries digests once per run. At 5 GB that is 5,120 MB against 6.9–12.8 MB, roughly 400–740× (@5.4), and the measured shares differ in the same direction at the same thread count: at one thread and $N >= 2$ the centralized share is 94.4–97.8% against 4.9–22.7% for the decentralized engine (@6.4, @6.5). The shares are not in the same ratio as the volumes. The decentralized exchange is a fraction of a second inside a run that lasts a few seconds, whereas the centralized transfer is the run.]

=== Duplicate Resolution Logic <5.6.3>
#par(first-line-indent: 3em)[Duplicate resolution applies the same rule in both designs: for each chunk, look up its digest; if absent, insert and count the chunk as unique; if present, count a duplicate and record a reference. In the centralized design the lookup happens in stage 6, after rank 0 has assigned digests to owners, so the lookup runs against a set the rank received, not a set it built from its own bytes. The centralized design's deduplication ratio is computed from the same global digest set as the decentralized design's, so the two engines agree to the digit at every configuration for a structural reason rather than a coincidental one (@6.1).]

=== Global Recipe Assembly <5.6.4>
#par(first-line-indent: 3em)[In a production store, resolution would emit a recipe mapping logical offsets to physical chunk locations. The prototype abstracts that recipe as counters, total chunks, unique chunks, duplicates and the ratio, and rank 0 assembles them from the reduction, computes $R$ (@eq-dedup-ratio) and records them with the timings (@fig-centralized-global-assembly). The abstraction is shared with the decentralized design so that the two produce comparable records, and it is why the study measures compute and communication without the confound of write latency @zhu2008.]

#figure(
  image("figures/centralized-global-assembly.svg"),
  caption: [Assembly of the global recipe in the centralized architecture],
) <fig-centralized-global-assembly>
