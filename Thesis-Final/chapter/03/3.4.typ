#import "../../config/common.typ": eq
#pagebreak()
== Experimental Variables and Design Logic <3.4>

#par(first-line-indent: 3em)[A small set of independent variables varies while the data, the hardware and the hash stay constant, so any difference in the dependent metrics belongs to the architecture under test or to the scale of the configuration.]

=== Independent Variables <3.4.1>

#par(first-line-indent: 3em)[Four independent variables are manipulated:]
#list(indent: 3em)[*Number of nodes ($N$):* $N in { 1, 2, 3, 4 }$. Increasing $N$ measures inter-node scalability and the cost of the collective that coordinates the global index.]
#list(indent: 3em)[*Threads per node ($K$):* $K in { 1, 2, 4, 8 }$. Increasing $K$ measures intra-node scalability of the hashing stage. $K = 8$ deliberately exceeds the four physical cores of each node, which tests the cost and the benefit of oversubscription instead of assuming either.]
#list(indent: 3em)[*Duplication level:* ${ 30%, 70% }$, fixed by the generator's popularity-pool model. More duplication means fewer novel chunks and therefore fewer index insertions, which tests whether scaling depends on the ratio achieved.]
#list(indent: 3em)[*Engine:* two engines that share the hashing stage, the chunk size, the digest function, and the generator, and differ only in data distribution—the centralized design, in which an orchestrator distributes raw chunks with `MPI_Scatterv`, and the decentralized design, in which each rank reads a pre-partitioned stream and digests are exchanged with `MPI_Gatherv`. The engine is the primary categorical variable of the study.]

=== Dependent Variables <3.4.2>

#par(first-line-indent: 3em)[Five quantities are derived for every run: throughput in MB/s (@eq-throughput), speedup relative to that engine's sequential mean (@eq-speedup), parallel efficiency (@eq-efficiency), communication overhead ratio (@eq-comm-overhead), and deduplication ratio (@eq-dedup-ratio). Each run writes one record: dataset size, engine, test family, $N$, $K$, duplication level, replicate index, chunk and unique-chunk counts, hashing, index, communication and total times, and the computed throughput. Those records form the run ledger, and every table and figure in @6.0 is recomputed from it @pritchard2025.]

=== Controlled Variables <3.4.3>

#par(first-line-indent: 3em)[Everything else is held constant: chunk size (8 KB, fixed-size), hash function (SHA-256), dataset generator and seed policy (popularity-pool model, identical bytes for both engines at a given size and duplication level), cluster hardware (four identical nodes, four physical cores each, 16 GB of RAM, of which 15 GiB is visible to the operating system, local NVMe storage), MPI implementation (Open MPI over TCP on an isolated subnet), operating system, compiler and optimisation flags, and the measurement harness, which records wall-clock time around the whole pipeline and instrumented timers around each collective. Each configuration runs three times, and configurations are interleaved across engines so that drift in ambient conditions cannot align with the engine variable.]

#pagebreak()
=== Combinatorial Test Matrix <3.4.4>

#par(first-line-indent: 3em)[The matrix is the product of the scale variables with the duplicate configurations, replicated three times, executed for both engines. Let $N_w(s)$ be the number of node counts available in weak scaling at dataset size $s$. The number of runs per engine is:]

#eq($ R = 3 times 2 times sum_(s in S) [ 1 + 3 + 9 + 16 + 4 N_w(s) ] $, caption: [Test-case count per engine]) <eq-test-matrix>

#par(first-line-indent: 3em)[where the terms in brackets are, in order, the sequential configuration ($N = 1$, $K = 1$), the MPI-only family ($N in { 2, 3, 4 }$, $K = 1$), the hybrid family ($N in { 2, 3, 4 }$ and $K in { 2, 4, 8 }$), the strong-scaling grid ($N in { 1, dots, 4 }$ and $K in { 1, 2, 4, 8 }$), and the weak-scaling grid at four thread counts. With $S = { 100, 500, 1024, 3072, 5120 }$ MB and $N_w = { 4, 4, 4, 2, 1 }$, @eq-test-matrix yields 1,230 runs per engine: 30 sequential, 90 MPI-only, 270 hybrid, 480 strong-scaling, and 360 weak-scaling. Across both engines the campaign comes to 2,460 runs forming 1,230 engine pairs, distributed across dataset sizes as 540 runs at each of 100 MB, 500 MB, and 1 GB, 444 runs at 3 GB, and 396 runs at 5 GB. The reduced counts at the two largest sizes follow from the weak-scaling limit described in @1.5 and are excluded by design.]

#par(first-line-indent: 3em)[The matrix carries the validity of @6.0: every configuration in the strong-scaling and hybrid families exists for both engines at the same size, duplication level, $N$ and $K$, so the engine comparison is paired at the cell level, not at the level of size averages, and the sequential family runs per size and per duplication level, so each engine's speedup is normalised to its own serial implementation on the same bytes. That second requirement follows from the measurable difference between the two sequential binaries (@6.2).]
