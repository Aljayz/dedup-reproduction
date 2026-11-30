#import "../../config/common.typ": datatable
== Sequential Baseline <6.2>
#par(first-line-indent: 3em)[@tab-6-2 reports the sequential implementations: one process, one thread, the whole dataset read from local storage and hashed without parallel coordination. Each row carries elapsed time, throughput, and the dispersion of three replicates as a standard deviation and a coefficient of variation; the engine's own sequential mean is the denominator of every speedup in this chapter.]

#figure(
  datatable("sequential-baseline.csv", 8),
  caption: [Sequential baseline throughput by dataset size, duplication level, and engine],
) <tab-6-2>

#par(first-line-indent: 3em)[The two binaries are not equally fast on identical bytes. At 100 MB through 3 GB they differ by up to 11%, the decentralized build ahead in every cell. At 5 GB the gap widens to 39–45%, 376.4 against 269.9 MB/s at 30% duplication and 392.6 against 271.3 at 70%, and the centralized build's dispersion grows large (standard deviations of 59.8 and 79.6 MB/s). The deduplication algorithm is shared, so the difference belongs to the read path: the centralized binary reads through the orchestrator's step buffer, the decentralized binary reads its partition directly. Speedup must be normalised per engine, because a shared denominator would credit one engine with a 39% advantage it did not obtain from parallelism (@3.3.2).]

#par(first-line-indent: 3em)[Throughput is nearly flat above 500 MB: #box[331–347 MB/s] from 100 MB to 3 GB for the centralized build, apart from the 500 MB, 30% cell at 363.7, and 364–386 for the decentralized one. Flat throughput means fixed costs are negligible against the work, which makes the sequential baseline a stable reference across four of the five sizes. The 5 GB centralized figure is the exception, and its dispersion is why @6.1 flags it.]

#par(first-line-indent: 3em)[Duplication level moves throughput as @5.7.3 predicts. At 5 GB the decentralized build runs 4.3% faster at 70% duplication than at 30% (392.6 against 376.4 MB/s); the centralized build runs 0.5% faster. The effect is real and small, one to two orders of magnitude below the architectural effects in @6.6, and it is why every comparison here holds duplication fixed.]

#par(first-line-indent: 3em)[These figures give the first quantitative statement of the study's central problem. Roughly 380 MB/s per core is the ceiling one thread reaches on this hardware, and hardware implementations of the same algorithm reach one to two orders of magnitude more @li2024sha @suhaili2022. The digest function cannot be made materially cheaper without changing what deduplication guarantees, so ingesting gigabytes per second requires spreading the hashing across cores or across nodes.]
