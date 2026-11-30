#pagebreak()
== Centralized Node Sub-Architecture <5.3>
#par(first-line-indent: 3em)[A centralized worker is passive with respect to data: it does not know which bytes it will process until rank 0 hands them over, so what bounds it is the link rather than its thread count. @fig-centralized-sub-arch shows the pipeline inside one worker rank.]

#figure(
  image("figures/centralized-sub-arch.svg", width: 90%),
  caption: [Centralized node sub-architecture and the sequence of its stages],
) <fig-centralized-sub-arch>

=== MPI Data Reception and Work Distribution <5.3.1>
#par(first-line-indent: 3em)[Every iteration of the processing loop opens with the rank blocked in `MPI_Scatter`. Rank 0 sends each worker a fixed block of chunks—512 of them, 4 MB at the 8 KB chunk size, a constant fixed when the binary is compiled—and the worker receives it into a pre-allocated buffer. Blocking and synchronous, the collective makes the worker's idle time equal the orchestrator's read time plus its transmission time for the whole step, not just the worker's own share. At three and four nodes that idle time dominates: the measured communication share is 94.4–98.7% of wall clock (@6.4).]

=== Thread-Pool Hashing <5.3.2>
#par(first-line-indent: 3em)[With the buffer populated, the rank spawns $K$ threads over $K$ equal chunk ranges. Each thread walks its range, extracts 8 KB chunks, calls OpenSSL's SHA-256, and writes the digest into a pre-allocated slot of a `std::vector`. The ranges are disjoint, so no two threads write the same slot and hashing takes no lock @butenhof1997. The design is deliberately simpler than the decentralized node's. A centralized worker needs no per-thread digest *set*, since it performs no deduplication lookups during the parallel stage; it only computes digests, and the uniqueness decision comes later, on a partition rank 0 assembles.]

=== Post-Hash Digest Return <5.3.3>
#par(first-line-indent: 3em)[The rank joins its threads to close the phase, then calls `MPI_Gather` to return its step digests to rank 0, completing one iteration. The loop repeats scatter, hash and gather for each step, and each rank's block is a fixed 512 chunks. At four ranks a step is therefore 2,048 chunks (16 MB), so a 5 GB dataset needs 320 iterations and the fixed cost of the scatter-gather pair is paid 320 times. That cost is small against the payload, which explains why the measured throughput at three and four nodes is governed by the link's payload rate and not by per-iteration overhead (@4.2.2.1).]

=== Index Partition Reception and Local Build <5.3.4>
#par(first-line-indent: 3em)[When the loop ends rank 0 holds every digest from every rank. `dht_owner()` assigns each to an owner by reading the first eight bytes as an unsigned integer modulo the number of ranks. The orchestrator then broadcasts the per-rank counts with `MPI_Bcast`, scatters the partitions with `MPI_Scatterv`, and reduces the unique counts with `MPI_Reduce`. Each worker receives a contiguous array of 32-byte digests and builds a `std::unordered_set` from it, and that set is the rank's authoritative index for the global dataset.]

#par(first-line-indent: 3em)[Per-rank index size is identical across designs at a given node count, since the data fixes it and the distribution pattern does not: the chunk count matches by construction, and the deduplication ratio that @6.9 finds identical between engines at every cell puts the distinct digests at the same figure too. @tab-6-9b gives that digest count and its payload at each node count. What differs is the route by which a rank obtains its digests, computed locally from bytes it read or received from an orchestrator that read them on its behalf.]

=== Comparison with the Decentralized Node <5.3.5>
#par(first-line-indent: 3em)[Four things separate the centralized node from the decentralized one. Data arrives over the network instead of from local storage, so the worker cannot control when it starts. Hashing writes into a shared vector with disjoint ranges, not per-thread sets, because there is no lookup to perform. The index is built from a partition computed elsewhere, not from the rank's own digests. And the pipeline is iterative, so the collective is paid once per step instead of once per run. @6.6 reports what the first difference alone costs: at four nodes and one thread per node the centralized design sustains 27.7 MB/s against 1,291.5 MB/s, a ratio of nearly 47; at four threads per node the ratio is 116. The other three differences follow from the first; they are not independent causes.]
