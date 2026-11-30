#import "../../config/common.typ": eq

== Performance Metrics Formalization <3.3>

#par(first-line-indent: 3em)[Five metrics are defined below, each with the operational rule that computes it from the run ledger. Every metric is a mean across three replicates with its standard deviation, and the coefficient of variation appears wherever dispersion is discussed @leboudec2022 @zhai2023.]

=== Throughput <3.3.1>

#par(first-line-indent: 3em)[Throughput $T$ is the volume of data deduplicated per unit time, in megabytes per second. For a dataset of $D$ megabytes processed in $t$ seconds of wall-clock time:]

#eq($ T = D / t $, caption: [Throughput formula]) <eq-throughput>

#par(first-line-indent: 3em)[Wall-clock time is used, not accumulated CPU time, because the quantity of interest is the rate at which a client could ingest data. Throughput is computed per replicate and then averaged. It is never computed from averaged times, so the reported mean is an average of measurements and not a ratio of averages.]

=== Speedup <3.3.2>

#par(first-line-indent: 3em)[Speedup $S_(N,K)$ expresses the improvement of a parallel configuration over the sequential execution *of the same engine* @amdahl1967 @grama2003:]

#eq($ S_(N,K) = T_"seq" / T_(N,K) $, caption: [Speedup formula]) <eq-speedup>

#par(first-line-indent: 3em)[where $T_"seq"$ is the mean throughput of that engine's own sequential binary on the same dataset and duplication level, and $T_(N,K)$ is the mean throughput at $N$ nodes and $K$ threads. The per-engine normalisation changes the numbers materially. On identical input the two sequential binaries differ measurably, 376.4 MB/s against 269.9 MB/s at 5 GB and 30% duplication (@6.2), so a shared denominator would charge a difference in single-threaded efficiency to parallelism and inflate one engine's speedup by roughly 40%. With per-engine baselines, a speedup of 1.0 means that nodes and threads produced no gain over that engine's own serial execution, which is the quantity the theory makes claims about.]

#par(first-line-indent: 3em)[The linear reference is $S_(N,K) = N times K$ threads, and $S < 1$ means that parallel execution is slower than the corresponding sequential run.]

=== Parallel Efficiency <3.3.3>

#par(first-line-indent: 3em)[Parallel efficiency $E_(N,K)$ measures how much of the nominal parallelism is converted into throughput @grama2003:]

#eq($ E_(N,K) = S_(N,K) / (N times K) $, caption: [Parallel efficiency formula]) <eq-efficiency>

#par(first-line-indent: 3em)[Efficiency of 1.0 is perfect conversion. Values below 1.0 reflect communication, synchronisation and load imbalance. Values above 1.0 would mean super-linear behaviour. A per-node index working set that becomes cache-resident as nodes are added can produce it without an implementation fault, but only where index probing takes a large enough share of the runtime, since the gain cannot exceed that share. No configuration in this campaign produces one (@6.9). For the thread dimension alone the denominator is $K$ at fixed $N$; for the node dimension alone it is $N$ at fixed $K$. The denominator is stated wherever the figure appears.]

=== Communication Overhead Ratio <3.3.4>

#par(first-line-indent: 3em)[The communication overhead ratio $C$ isolates the share of wall-clock time spent inside MPI operations @culler1993:]

#eq($ C = t_"comm" / t_"total" $, caption: [Communication overhead ratio formula]) <eq-comm-overhead>

#par(first-line-indent: 3em)[where $t_"comm"$ accumulates every instrumented collective—`MPI_Scatterv`, `MPI_Gatherv`, `MPI_Barrier`, and the reductions used for global counts—together with the time spent serialising message buffers. Processing time is the complement, stated once at @eq-processing-time and reported for every run:]

#eq($ t_"proc" = t_"total" - t_"comm" $, caption: [Processing time formula]) <eq-processing-time>

#par(first-line-indent: 3em)[$C$ is the primary diagnostic because it separates the two ways a parallel design fails. One does too little work in parallel: $C$ is high and speedup falls below 1. The other coordinates too expensively: $C$ rises with $N$ or $K$. The threshold $C = 0.5$ is a descriptive marker, not a test; above it, coordination accounts for more runtime than computation.]

=== Deduplication Ratio <3.3.5>

#par(first-line-indent: 3em)[The deduplication ratio $R$ quantifies storage savings, following the definition used in block-level deduplication systems @zhu2008:]

#eq($ R = T_"chunks" / T_"unique" $, caption: [Deduplication ratio formula]) <eq-dedup-ratio>

#par(first-line-indent: 3em)[where $T_"chunks"$ is the total number of 8 KB chunks and $T_"unique"$ the number of distinct SHA-256 digests in the global index after the run. $R = 1$ indicates no redundancy; $R = 1.25$ that one chunk in five was a duplicate. Since $R$ is fixed by the data and the chunk size, it serves here as a *validity check* and not as a dependent variable. A difference in $R$ between the engines at the same configuration would mean the pairing had failed (@6.1).]

=== Strong and Weak Scaling <3.3.6>

#par(first-line-indent: 3em)[*Strong scaling* holds the dataset fixed and adds resources, asking how much faster a fixed problem completes. Amdahl's law bounds it, as @eq-strong-scaling states:]

#eq($ S_"strong" = 1 / ((1 - p) + p / N) $, caption: [Strong scaling (Amdahl's law)]) <eq-strong-scaling>

#par(first-line-indent: 3em)[with $p$ the parallel fraction @amdahl1967. *Weak scaling* grows the dataset with the resources, asking whether per-node throughput survives that growth. Gustafson's law bounds it, as @eq-weak-scaling states:]

#eq($ S_"weak" = N - alpha (N - 1) $, caption: [Weak scaling (Gustafson's law)]) <eq-weak-scaling>

#par(first-line-indent: 3em)[with $alpha$ the serial fraction @gustafson1988. Gunther's Universal Scalability Law, the capacity-planning extension of Amdahl's law, adds a contention term $sigma$ and a coherency term $kappa$ @gunther2007; @eq-usl-framework states it:]

#eq($ S(N) = N / (1 + sigma (N - 1) + kappa N (N - 1)) $, caption: [Universal Scalability Law]) <eq-usl-framework>

#par(first-line-indent: 3em)[The USL appears here for completeness and is *not fitted*. Four node counts are available, and a two-parameter model fitted to four points, with the replicate dispersion reported in @6.4, would describe the sample, not the system. Where this thesis names a scalability ceiling it means the highest node count actually measured, not a modelled asymptote @zhai2023.]

=== I/O Operations Per Second <3.3.7>

#par(first-line-indent: 3em)[For a workload of fixed block size $S$, the request rate a storage device can sustain bounds the achievable throughput (@eq-iops):]

#eq($ T_"max" = "IOPS" times S $, caption: [IOPS throughput bound]) <eq-iops>

#par(first-line-indent: 3em)[IOPS is not a dependent variable here. The prototype performs no persistent writes (@5.7) and reads each partition once per run, so request rate never binds. IOPS serves only as an explanatory bound in @6.9, where whether index traffic stays in cache is shown to depend on the per-node working set and the number of distinct chunks, not on device request rates.]
