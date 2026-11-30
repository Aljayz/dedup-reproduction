#import "../../config/common.typ": datatable
== Deduplication Ratio and Index Working Set <6.9>
#par(first-line-indent: 3em)[The ratio a framework achieves and the memory its index occupies are not performance metrics in the sense of @3.3, but they explain two features of the results above: why the engines agree so closely on work done while differing so much on time, and why per-node throughput improves when nodes are added. @tab-6-9 reports the measured ratio by dataset size, duplication level and node count. The ratio is a property of the input and the chunk size, not of the run, identical in all three replicates and both engines, so no standard deviation or coefficient of variation attaches to it.]

#figure(
  datatable("dedup-ratio.csv", 6),
  caption: [Deduplication ratio by dataset size, duplication level, and node count],
) <tab-6-9>

#par(first-line-indent: 3em)[The ratio is invariant across dataset sizes at a given duplication level and node count: 1.356 at one node for every size from 100 MB to 5 GB, 2.581 at 70% duplication. It is a property of the generator and the chunk size, not of the amount of data, which is the behaviour a popularity-pool model should exhibit and the reason the five sizes are comparable. The ratio rises with node count, from 1.356 to 1.559 at 30% duplication and from 2.581 to 2.888 at 70%, because each node draws its duplicates from the same pool, so cross-node collisions create redundancy a single stream does not contain. The rise is an artefact of the workload model, not an effect of the architecture, and it is why the paired design compares engines only at equal node counts: the same engine at different $N$ is not doing the same amount of deduplication.]

#par(first-line-indent: 3em)[That the ratio is identical between engines at every cell is the campaign's principal validity check (@6.1). The two designs reach the same unique count by different routes: one builds its index from a partition received from an orchestrator, the other from digests it computed itself. They produce the same answer to three decimal places, which is what a correct implementation of the same rule on the same bytes must do.]

#par(first-line-indent: 3em)[The ratio also explains a second-order effect in the timings. More duplication means a larger share of probes that hit, and a hit costs less than an insertion @castro2025. At 5 GB and one node the decentralized engine runs 4.3% faster at 70% duplication than at 30% (@6.2), and the effect is visible in the communication share as well, because a higher ratio means fewer unique digests to exchange: 12.9% against 22.7% at four nodes and one thread (@6.5).]

#par(first-line-indent: 3em)[@tab-6-9b gives the index working set that the explanation requires: for each dataset size, duplication level, and node count, the unique digests a rank holds, their payload in megabytes, that payload as a share of the 8 MB L3 cache, and whether the payload alone would fit. The digest count follows from the input, so it carries no replicate dispersion; "cache-resident" refers to the payload alone, and the container's resident footprint is 1.75–2 times larger, as the arithmetic below sets out.]

#figure(
  datatable("working-set.csv", 7),
  caption: [Index working set per rank and its share of L3 cache],
) <tab-6-9b>

#par(first-line-indent: 3em)[At 5 GB and 30% duplication a rank's digest payload is 184% of the 8 MB L3 cache at one node and 40% at four nodes. The payload understates the footprint, and the factor follows from the container rather than from a measurement. The index is a `std::unordered_set` keyed on a fixed 32-byte digest, so a node-based container stores each element in its own allocation: the key inline, an 8-byte link to the next node, and a copy of the hash code, 48 bytes, because `DigestHash` is not declared `noexcept` and libstdc++ caches the hash in that case. The bucket array adds one 8-byte pointer per element at the default load factor of one, and the allocator adds an 8-byte header to each node, so the container accounts for 56 bytes per element and the heap for 64: 1.75–2 times the payload. The four-node working set is therefore 5.6–6.4 MB against the 8 MB cache, inside it at both ends, while the one-node working set is 26–30 MB, three to four times the cache. The multi-node index fits in the cache and the single-node index does not, which is the contrast the timing explanation requires. The reduction has two sources: partitioning the data divides the digest count by $N$, and the cross-node duplication described above divides it again, by a factor that grows from 1.00 at one node to 1.15 at four.]

#par(first-line-indent: 3em)[@fig-6-9 shows the grid those figures belong to: throughput at 5 GB and 70% duplication for the decentralized engine, with node count against thread count and each cell annotated in MB/s. It is the surface from which the strong-scaling numbers in @tab-6-5 are drawn, and read as a surface it shows the plateau of @6.5: the highest cells form a band along three and four nodes at four and eight threads rather than a single peak.]

#figure(
  image("figures/heatmap-5gb.png", width: 75%),
  caption: [Throughput surface at 5 GB and 70% duplication: nodes by threads],
) <fig-6-9>

#par(first-line-indent: 3em)[The cache explanation is therefore real but partial. At four nodes and one thread, 77–88% of runtime is the local phase — batched read, hashing, insertion into the private set and the serial merge — and the remaining 12–23% is serialization and the digest exchange. The ledger keeps one timer for that phase, so it cannot price insertion separately from hashing; the nearest bound is the duplication contrast, which turns many insertions into hits and shortens the merge, and moves sequential throughput at one node by 4.3% (@6.2). A working set that fits in cache can therefore improve only a share of that order, not the 12–23% that lies outside the local phase. That is consistent with the node efficiency of 83% at one thread (@6.3): the loss to the digest exchange accounts for the gap. The working set does fit at four nodes, so the residency @3.3.3 asks for is there; what is missing is a runtime in which the index sets the rate, and efficiency stays below 100% in every configuration the campaign ran.]
