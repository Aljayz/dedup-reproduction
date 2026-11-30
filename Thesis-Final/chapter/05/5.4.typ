#pagebreak()
== Decentralized Node Sub-Architecture <5.5>
#par(first-line-indent: 3em)[The node keeps its parallel stage free of shared mutable state, so thread scaling is bounded by the machine rather than by the framework. @fig-decentralized-sub-arch follows a partition through one peer node: local read, thread-pool hashing into private digest sets, thread join, merge, serialisation, exchange.]

#figure(
  image("figures/decentralized-sub-arch.svg", width: 100%),
  caption: [Decentralized node sub-architecture and the sequence of its stages],
) <fig-decentralized-sub-arch>

=== Thread-Pool Architecture <5.5.1>
#par(first-line-indent: 3em)[Each rank runs a pool of $K$ threads over $K$ contiguous chunk ranges of its own partition. The partition is read in 1 MB blocks, 128 chunks per read, into a per-thread buffer from which individual 8 KB chunks are extracted for hashing. Block reads matter for two reasons. One logical read yields 128 chunk submissions, and the syscall count stays proportional to bytes, not to chunks, which is what makes local I/O cheaper than a network transfer of the same bytes @haas2023.]

#par(first-line-indent: 3em)[Thread scaling is not uniform across node counts. At one node, raising $K$ from 1 to 4 moves throughput only from 386.8 to 448 MB/s at 5 GB and 70% duplication, a factor of 1.16. At four nodes the same change moves it from 1,291.5 to 3,259.6 MB/s, a factor of 2.52. The thread pool is identical in both cases, so what bounds the node at one node must lie elsewhere. The most economical explanation is the read path: a single rank reads the whole 5 GB from one device while hashing, and that device's sequential read rate binds before the thread pool saturates. At four nodes each rank reads 1.25 GB from its own device, and the read path stops binding. The explanation is an inference, not a measurement: the ledger does not separate read time from hashing time in these runs.]

=== Chunking and Hashing <5.5.2>
#par(first-line-indent: 3em)[Both engines use fixed-size chunking at 8,192 bytes. Three reasons favoured it over content-defined chunking: no per-byte rolling-hash cost, a deterministic chunk distribution for reproducible benchmarking, and a partition describable by an offset and a length, which the decentralized design requires (@5.4). Each chunk goes to OpenSSL's SHA-256, which returns a 32-byte digest. At this chunk size SHA-256 dominates the compute stage, and its software throughput per core is the ceiling $K$ threads try to multiply.]

=== Concurrency and Synchronisation <5.5.3>
#par(first-line-indent: 3em)[Three stages make up the concurrency model, and none of them takes a lock.]

#list(indent: 3em)[*Stage 1 — hashing, no synchronisation.* Each thread owns a private `std::unordered_set` of digests and inserts into it as it hashes. No other thread reads or writes that set, so no lock is needed and no cache line is shared. This is the stage where the parallel work is done.]

#list(indent: 3em)[*Stage 2 — thread join.* The workers are `std::thread` objects, and the rank waits on `join`. The join guarantees that every private set is complete before any merge begins; it is the only synchronisation point in the run.]

#list(indent: 3em)[*Stage 3 — serial merge, lock-free.* The merging thread runs alone once the workers have joined, so it takes no lock: it walks the $K$ private sets and inserts each digest into the rank-level set. There is no concurrent access to defend against and no critical section. A shared index with per-insert locking during hashing was considered and rejected: at 655,360 chunks per 5 GB dataset the lock traffic alone would exceed the hashing work at $K > 2$, which is the contention effect documented for concurrent hash maps @castro2025 @denis2025.]
#pagebreak()
#par(first-line-indent: 3em)[The thread curves in @6.5 show the consequence. At four nodes throughput rises 2.52× from $K = 1$ to $K = 4$ and only 1.12× further from $K = 4$ to $K = 8$, the second step being where two logical threads share one physical core's execution units @utrera2026.]

=== Per-Rank Index Structure <5.5.4>
#par(first-line-indent: 3em)[The rank-level set does two jobs. It answers membership queries during hashing, turning the per-thread decision into a rank-level one at merge time, and it is the object serialised for the exchange. At 5 GB and 30% duplication each rank holds about 483,000 digests at one node, 227,000 at two, 146,000 at three and 105,000 at four; at 70% duplication the counts are about 254,000, 121,000, 78,000, and 57,000. In digest payload that is 14.8, 6.9, 4.5 and 3.2 MB at 30%, and 7.8, 3.7, 2.4 and 1.7 MB at 70%.]

#par(first-line-indent: 3em)[The footprint exceeds the payload: a node-based hash container allocates a bucket array plus one node per element, 1.75–2 times the raw digest volume here (@6.9). The working set is therefore reported as a share of the 8 MB L3 cache, not as a digest count, since the footprint decides whether index probes are cache hits (@6.9). At four nodes and 5 GB the payload is 1.8–3.2 MB, which puts the container's footprint at roughly 3–6 MB, inside the 8 MB cache. The cache argument therefore explains part of the multi-node gain but not all of it, and @6.9 states which part the data support.]
