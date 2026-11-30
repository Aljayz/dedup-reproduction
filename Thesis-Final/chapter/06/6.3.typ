#import "../../config/common.typ": datatable
== MPI-Only Baseline <6.3>
#par(first-line-indent: 3em)[The MPI-only family runs one thread per rank, measuring the distributed tier with the intra-node tier at its minimum. It is the cleanest test of whether adding nodes helps before threading enters. @fig-6-3 plots throughput against node count for both engines, at both duplication levels, on a logarithmic axis. The two designs diverge from the first added node, one falling and one rising across two orders of magnitude.]

#figure(
  image("figures/mpi-only-baseline.png", width: 95%),
  caption: [MPI-only throughput at 5 GB by node count and duplication level],
) <fig-6-3>

#par(first-line-indent: 3em)[The centralized series loses an order of magnitude when the second node joins, then runs flat, its remaining variation coming from channel conditions rather than node count. The decentralized series does the opposite on every added node and approaches linear growth, which locates the difference in what the collective carries: whole partitions in the first case, digests in the second (@5.2). The plateau the centralized series reaches is not an artefact of the logarithmic axis; it is the interconnect's payload rate (@4.2.2.1).]

#par(first-line-indent: 3em)[@tab-6-3 gives the 5 GB values behind the right-hand points: throughput with replicate standard deviation and coefficient of variation, speedup against each engine's own sequential mean at the same duplication level, and the communication share of wall-clock runtime.]

#figure(
  datatable("mpi-only-baseline.csv", 8),
  caption: [MPI-only throughput at 5 GB by node count, engine, and duplication],
) <tab-6-3>

#par(first-line-indent: 3em)[For the centralized engine the family confirms @5.2's prediction. Throughput falls from 348.5 ± 8.5 MB/s at one node to 35.8 ± 1.1 at two, 23.8 ± 0.6 at three, and 27.8 ± 0.1 at four at 70% duplication, while the communication share rises from 3.0% to 92.2–95.7%. Speedup falls to 0.13 at two nodes, 0.09 at three, and 0.10 at four, against the engine's own sequential mean of 271.3 MB/s. A node makes the centralized engine roughly ten times slower than running it on one, and the second node accounts for almost all of the loss.]

#par(first-line-indent: 3em)[For the decentralized engine the same family gives the opposite result, and it gives it without any threading at all: 725.7 ± 1.9 MB/s at two nodes, 1,022.7 ± 7.7 at three, and 1,295.3 ± 36.6 at four at 70% duplication, a speedup of 1.85, 2.60, and 3.30 against its own sequential mean of 392.6 MB/s. Node efficiency is therefore 92%, 87%, and 83%, close to linear, with the loss attributable to the digest exchange, whose share rises from 4.2% at two nodes to 13.0% at four. The finding removes the thread pool as an explanation. The distributed tier of the decentralized design scales on its own, so any further gain from threads in @6.5 is a second, separable effect. At equal node count and equal thread count the comparison is already decisive at one thread: 1,295.3 against 27.7 MB/s at four nodes, a ratio of 47. What remains is whether that ordering survives once each design receives its full thread budget (@6.4, @6.5), and whether dataset size changes it (@6.7).]
