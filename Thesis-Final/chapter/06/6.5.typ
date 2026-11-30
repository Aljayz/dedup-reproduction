#import "../../config/common.typ": datatable
== Decentralized Architecture: Strong Scaling <6.5>
#par(first-line-indent: 3em)[@tab-6-5 reports the decentralized engine over the same grid, with the same conventions: mean and standard deviation over three replicates in each cell, the largest coefficient of variation of the row in the final column, and speedups taken against this engine's own sequential mean (@tab-6-2). Its two regimes mirror the centralized engine's: intra-node scaling is weak at one node and strong once nodes are added.]

#figure(
  datatable("decentralized-strong-5gb.csv", 7, size: 8pt, inset: 2pt),
  caption: [Decentralized engine at 5 GB: throughput by node and thread count],
) <tab-6-5>

#par(first-line-indent: 3em)[On one node throughput rises from 386.8 ± 5.0 MB/s at one thread to 463.5 ± 7.3 at two and 448.1 ± 0.6 at four at 70% duplication, a speedup of only 1.14 against its sequential mean, and falls slightly at eight. The thread pool is identical to the one that produced 2.81× in the centralized engine at the same node count (@6.4), so the difference must lie in what the rank does while it hashes. The decentralized rank reads its partition and hashes it in the same loop; the centralized rank has its data delivered into a buffer before the hashing loop begins. One device's read stream therefore bounds the decentralized single-node pipeline at roughly 450 MB/s, and the thread pool cannot exceed it. The cross-design comparison tests this directly: at $N = 1$ the engines differ only in where the bytes come from, and that difference produces a factor of 2.2 in threaded throughput at $K = 4$ (977.9 against 448.1 MB/s, same thread count).]

#par(first-line-indent: 3em)[@fig-6-5 presents the same grid as a line chart, throughput against node count at each thread count, and it shows the mirror image of @fig-6-4: the series start close together at one node, where the read stream binds, and fan apart as nodes are added, because each added node brings its own device and with it the capacity threading then exploits.]

#figure(
  image("figures/strong-decentralized.png", width: 75%),
  caption: [Decentralized throughput at 5 GB and 70% duplication by node count],
) <fig-6-5>

#par(first-line-indent: 3em)[Adding nodes removes that bound, because each rank reads its own device. Throughput rises to 716.9 ± 6.7 MB/s at two nodes, 1,022.5 ± 7.9 at three, and 1,291.5 ± 26.7 at four at one thread per node, and threading compounds the gain once the read path is no longer binding: at four nodes, $K = 4$ reaches 3,259.6 ± 270.9 MB/s and $K = 8$ reaches 3,638.3 ± 164.0, which are speedups of 8.30 and 9.27 against the sequential mean of 392.6 MB/s. In efficiency terms, 8.30 on 16 threads is 52% and 9.27 on 32 threads is 29%. The second figure is the oversubscription penalty again, and the plateau between $K = 4$ and $K = 8$ at four nodes (3,259.6 to 3,638.3, a gain of 12%) shows it.]

#par(first-line-indent: 3em)[The three-node results are indistinguishable from the four-node results at four and eight threads: 3,240.4 against 3,259.6 MB/s at four threads, 3,356.3 against 3,638.3 at eight. A fourth node adds 0.6–8.4% at four and eight threads, against 26% at one thread. The communication share explains why: it rises from 23.4% at three nodes to 42.1% at four for four threads (70% duplication), and from 38.3% to 51.3% at 30% duplication. Once threading has reduced the compute stage, the digest exchange becomes the larger term, and the fourth node's marginal contribution is bounded by it. This is the ceiling the architecture reaches on this testbed, a measured node count, not a modelled asymptote: no scalability model is fitted to these four points (@3.3.6).]

#par(first-line-indent: 3em)[Dispersion here is concentrated where runs are shortest: median 1.1%, maximum 8.3% at four nodes and four threads with 70% duplication, a run of about 1.6 s, so an 8% spread is a tenth of a second. Nothing above rests on percentages that size: at four nodes and 30% duplication, four threads reach 2,729.4 MB/s against 1,145.9 at one, a factor of 2.4 that no replicate spread in the table approaches. @tbl-b-cv-decentralized gives the per-cell coefficient of variation behind those figures, at the same node and thread resolution as @tab-6-5.]
