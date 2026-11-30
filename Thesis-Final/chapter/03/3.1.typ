== Theoretical Framework <3.1>

#par(first-line-indent: 3em)[The study rests on the integration of parallel computing models and storage-efficiency principles. Four pillars carry the framework: the deduplication pipeline and its cost structure, which defines what is to be accelerated; parallel computing models, which supply the formal mechanisms for distributing that work; content-addressable storage, which justifies location-independent processing; and a two-tier hybrid strategy that combines the first three into one design @hevner2004 @feng2022. @fig-theoretical-framework shows how the pillars feed that design, how the design reduces to the metrics that measure it, and how those metrics serve the hypotheses the evaluation tests.]

#figure(
  image("figures/theoretical-framework.svg", width: 90%),
  caption: [Theoretical framework of the study: pillars, metrics, and hypotheses],
) <fig-theoretical-framework>

=== Data Deduplication Techniques and Taxonomy <3.1.1>

#par(first-line-indent: 3em)[The study adopts *chunk-level, hash-based deduplication*, the approach used by production block-level systems and by the majority of distributed deduplication research @meyer2012 @feng2022. Let $D$ denote the raw input of size $|D|$ bytes. The pipeline proceeds in four stages:]

+ *Partitioning:* $D$ is divided into $N$ contiguous subsets ${ D_1, D_2, dots, D_N$, each of size $|D| / N$, one per compute node;

+ *Chunking:* each $D_i$ is segmented into fixed-size chunks of $S = 8192$ bytes, giving chunk set ${ c_1, c_2, dots, c_k$ with $k = |D_i| / S$;

+ *Hashing:* a cryptographic hash $H: { 0,1 }^* -> { 0,1 }^(256)$ (SHA-256) maps each chunk to a 32-byte digest $h_i = H(c_i)$; and

+ *Duplicate checking:* $h_i$ is probed against an index $I$; if $h_i in I$ the chunk is recorded as a reference, otherwise $h_i$ is inserted and the chunk is committed.

#par(first-line-indent: 3em)[The stages are unevenly expensive, and that unevenness is what makes the pipeline a candidate for parallelisation. Partitioning and chunking are linear scans. Hashing is compute-bound and uniform: SHA-256 sustains hundreds of megabytes per second per general-purpose core, against tens of gigabytes per second for pipelined hardware implementations of the same algorithm @li2024sha @suhaili2022. Index probing is memory-bound and irregular. Each probe is an independent random access into a structure that grows with the number of distinct chunks, and concurrent probing needs locking, sharding or lock-free insertion @castro2025. Measurement of production systems confirms the consequence: once the index outgrows the memory available to hold it, lookup and update dominate execution time, and the deduplication ratio turns into a throughput trade-off instead of a free gain @zhu2008 @elshimi2012.]

#par(first-line-indent: 3em)[The deduplication ratio $R$ (@eq-dedup-ratio) measures storage efficiency, with $T_c$ the total number of chunks processed and $T_u$ the number of distinct chunks retained. $R = 1$ indicates no redundancy; $R > 1$ indicates that duplicate chunks were eliminated. Two properties of $R$ matter for the design. It is a property of the data and the chunking scheme rather than of the parallel architecture, so it must be identical across engines at a given configuration or the comparison is invalid. And it rises with node count when each node draws duplicates from a shared pool, because cross-node collisions add redundancy that a single stream does not show. @6.1 and @6.9 verify both properties.]

=== Parallel Computing Models <3.1.2>

#par(first-line-indent: 3em)[The architecture is hybrid, assigning each level of the hardware hierarchy to the model that fits it. The LogP model characterises the communication properties of the distributed level @culler1993, parameterising a message-passing system by four quantities:]

#list(indent: 3em)[*$L$ (latency):* the upper bound on message delivery delay, set by propagation and switching.]

#list(indent: 3em)[*$o$ (overhead):* the processor time consumed by sending or receiving, including protocol and library processing.]

#list(indent: 3em)[*$g$ (gap):* the minimum interval between consecutive injections, which is the reciprocal of per-process bandwidth.]

#list(indent: 3em)[*$P$ (processors):* the number of participating processes, one per node in the hybrid design.]

#par(first-line-indent: 3em)[A root-based distribution of $|D|$ bytes to $P$ processes costs approximately $T_"dist" approx o(P) + L + g dot |D|$ under LogP, because the root injects every byte onto its own link before any other process can begin. Cost is proportional to the total payload and, in its bandwidth term, independent of $P$: more nodes do not shorten the serial transfer, they only add processes waiting behind it. A digest-only exchange transfers $32$ bytes per chunk instead of $S = 8192$ bytes, a reduction of $S / 32 = 256$ in volume, and its bandwidth term becomes negligible beside hashing.]

#par(first-line-indent: 3em)[That difference in transferred volume is what separates the two designs. In the centralized design data distribution precedes all computation, so the serial fraction is the transfer of the entire dataset through one rank; at $N >= 2$ the term dominates and the measured communication share reaches 94.4–98.7% of runtime (@6.4). In the decentralized design partitioning is decided before the run and each rank reads only its own bytes, so the collective carries digests, not data. There the measured share falls to 12.9–22.7% at four nodes and one thread per node. Once four threads per node speed hashing enough for the digest exchange to become the larger term it crosses 40% at four nodes, and at eight threads it reaches 42.2–55.3% (@6.5).]

#par(first-line-indent: 3em)[At the shared-memory level each MPI process spawns $K$ threads. Thread $t$ processes chunks $[t dot m, (t+1) dot m)$ with $m = k / K$, keeps a private digest set so hashing takes no contention, and contributes to a rank-local set at a single merge point. Pthreads is chosen over OpenMP deliberately. The framework needs explicit control over when the merge happens and over the granularity of the lock protecting it, and it is meant to admit an asynchronous producer-consumer pipeline later, which directive-based parallelism constrains @butenhof1997 @bhowmik2024.]

=== Scalable Content-Addressable Storage Architecture <3.1.3>

#par(first-line-indent: 3em)[The framework takes content-addressable storage from Venti, which referenced archival data by $H(c)$, not by physical location @quinlan2002. That yields the property the decentralized design depends on, *location independence*. A chunk's identity is fixed by its content, so any rank can hash its own partition and decide uniqueness without asking another rank where the chunk belongs. Content addressing also makes the index the natural locus of state, a bottleneck the Data Domain study isolated early. At scale, deduplication therefore reduces largely to the design of index placement @zhu2008 @dong2023.]

#par(first-line-indent: 3em)[The index is two-tier, aligned with the two levels of parallelism. Inside a node each worker thread accumulates digests privately and the rank merges them once, so the hashing path takes no lock. Between nodes a collective exchanges rank-local digests, which allows a global uniqueness decision. That is a deliberate simplification of a fully distributed hash table. It avoids cross-node chunk placement and consistent-hash routing, so the measured cost of coordination belongs to one instrumented collective, not to a routing layer that would need characterisation of its own @feng2022 @su2023.]

#par(first-line-indent: 3em)[Horizontal scalability comes from adding nodes, each contributing hashing capacity and an independent share of the index working set. The bound remains Amdahl's law, $S_"max" = 1 / (1 - p)$, with $p$ the parallel fraction @amdahl1967. This chapter's contribution is to identify which term of the pipeline sets $1 - p$ in each design; @6.0 measures it.]

=== Hybrid Parallelisation Strategy for Deduplication Pipelines <3.1.4>

#par(first-line-indent: 3em)[The two-tier strategy gives inter-node coordination to MPI and intra-node acceleration to Pthreads, for a parallelism of $N times K$: every rank hashes its share and also takes part in the coordination. In the centralized design rank 0 carries the extra work of reading the dataset and scattering the slices, and hashes its own slice between steps. No rank is reserved as a pure orchestrator, so the worker parallelism is $N times K$ in both designs.]

#par(first-line-indent: 3em)[The theoretical speedup composes two Amdahl terms, $S_(N,K) = S_"inter"(N) times S_"intra"(K)$, with $S_"intra"(K) = 1 / ((1 - p_t) + p_t / K)$ and $S_"inter"(N) = 1 / ((1 - p_n) + p_n / N)$ @amdahl1967 @grama2003. The composition is optimistic: it assumes the levels are independent, while in practice a faster intra-node stage raises the pressure on the inter-node collective. Measurement shows the interaction. In the decentralized design, raising $K$ from 1 to 4 at four nodes lifts throughput from 1,292 to 3,260 MB/s and lifts the communication share from 12.9% to 42.1% at the same time, so the collective bounds the marginal gain from threading (@6.5).]

#par(first-line-indent: 3em)[The communication overhead ratio $C = t_"comm" / t_"total"$ (@eq-comm-overhead) is therefore the diagnostic variable of the study. At $C < 0.5$ computation dominates and more nodes can still add throughput; at $C > 0.5$ coordination dominates and more nodes add waiting, not work. The centralized design crosses that threshold between one and two nodes. The decentralized design crosses it only once threading has pushed the compute stage close to the collective's cost, the ceiling the campaign observed (@6.5).]

#par(first-line-indent: 3em)[For weak scaling, where the dataset grows with $N$, Gustafson's reformulation supplies the bound, $S_"weak"(N) = N - alpha (N - 1)$, with $alpha$ the serial fraction @gustafson1988. The campaign is complete in weak scaling only to four nodes at 1 GB and to one or two nodes at the larger sizes (@6.1), so no asymptotic model is fitted. The Universal Scalability Law appears in @3.3.6 for completeness and is not applied: four node counts cannot identify its two parameters with any confidence @gunther2007.]
