== Decentralized Data Flow and Synchronisation Protocol <5.7>
#par(first-line-indent: 3em)[The decentralized protocol is single-pass: no byte of the dataset crosses the network, and the only exchange is the digest set each rank has built, so its cost scales with distinct chunks rather than with bytes. What follows traces an 8 KB chunk through it.]

=== Chunk Lifecycle <5.7.1>
#par(first-line-indent: 3em)[Five stages appear in @fig-chunk-lifecycle. In stage 1 a thread reads a 1 MB block containing the chunk from the rank's partition file. In stage 2 it hashes the chunk with SHA-256. In stage 3 it looks the digest up in its private set, inserting it if absent. In stage 4, once the threads have joined, the private sets are merged and the rank-level set serialised, and the rank reduces its counters, gathers its buffer length and enters `MPI_Gatherv`. Stage 5 has rank 0 merge the received sets, compute the global ratio and record the result. Stages 1–3 run in parallel across $K$ threads and $N$ ranks; stage 4 is the only synchronisation; stage 5 is serial but works on digests only.]

#figure(
  image("figures/decentralized-chunk-lifecycle.svg"),
  caption: [Lifecycle of a chunk in the decentralized architecture],
) <fig-chunk-lifecycle>

#list(indent: 3em)[*Stage 1 — local ingestion.* The chunk is read from the rank's own partition with a 1 MB block read (128 chunks per call). No network traffic is involved, which is the architectural difference from the centralized design (@5.3.1).]

#list(indent: 3em)[*Stage 2 — hashing.* OpenSSL computes the 32-byte digest. The engine times its local work with one interval: it opens before the workers start and closes after their private sets are merged, so the reported hashing time covers the batched read, the digest, the insertion and the serial merge, and it excludes serialization and the collectives. That local phase accounts for 77–88% of wall clock at four nodes and one thread.]

#list(indent: 3em)[*Stage 3 — local lookup.* The digest is inserted into the thread's private set. A hit indicates a duplicate within the thread's range; misses are resolved against other threads and ranks at merge time. No lock is taken.]

#list(indent: 3em)[*Stage 4 — merge and exchange.* Once the workers have joined, the rank merges the private sets on a single thread without a lock, serialises the result into a contiguous buffer, reduces its two counters separately, gathers the buffer length each rank will send, and then collects the buffers themselves with `MPI_Gatherv`. At four nodes and 5 GB the gathered sets total at least 6.9–12.8 MB, the size of the merged index, depending on duplication level (@5.4).]

#list(indent: 3em)[*Stage 5 — global resolution and assembly.* Rank 0 merges the received sets, computes $R$, and records counters. No persistent writes occur: the storage layer is an in-memory accounting of unique chunks, identical in both engines, so that the comparison isolates compute and communication from write latency.]

=== Inter-Node Communication Protocol <5.7.2>
#par(first-line-indent: 3em)[@fig-inter-node-comm-decentralized shows the protocol: two reductions, a gather of buffer lengths and a variable-length gather of the buffers, all after the local work is complete.]

#figure(
  image("figures/inter-node-comm-decentralized.svg", width: 100%),
  caption: [Communication protocol between nodes in the decentralized architecture],
) <fig-inter-node-comm-decentralized>

#list(indent: 3em)[*`MPI_Reduce`.* Called twice, each time with a single 64-bit counter: the chunks the rank processed and the distinct digests it found. Rank 0 sums both. The pair costs 16 bytes per rank.]

#list(indent: 3em)[*`MPI_Gather` and `MPI_Gatherv`.* A fixed-length gather first exchanges the byte length of each rank's buffer, which rank 0 uses to compute the displacements of the variable-length gather that follows. Each rank then contributes its serialised digest set, whose size varies with the rank's local uniqueness count, which explains why that second gather is variable-length, not fixed. At four nodes and 5 GB rank 0 receives 6.9–12.8 MB in total, of which its own share is a quarter.]

#par(first-line-indent: 3em)[The contrast with @5.6.2 carries the study's central architectural claim: the centralized design's collectives carry the dataset, the decentralized design's carry the index. Everything else, the blocking semantics, the root, the reduction, is the same. Throughput shows the consequence. At three and four nodes the centralized design runs at the link's payload rate, 20–36 MB/s, while the decentralized design runs at the hashing rate, 1,146–3,638 MB/s at four nodes (@6.4, @6.5, @6.6).]

=== Duplicate Resolution Logic <5.7.3>
#par(first-line-indent: 3em)[Resolution is the same binary decision as in @5.6.3: absent, insert and count unique; present, count duplicate and record a reference. Insertion costs more than a lookup that hits, because an insertion allocates and may trigger a rehash @castro2025, so a high-duplication workload, where a larger share of probes hit, can run faster than a low-duplication workload at the same configuration. @6.2 measures the size of that effect.]

=== Global Recipe Assembly and the Storage Abstraction <5.7.4>
#par(first-line-indent: 3em)[A production store would emit a recipe from duplicate resolution, mapping logical offsets to physical location. The prototype abstracts that recipe as counters, total chunks, unique chunks, duplicates and the ratio, assembled at rank 0 after the merge (@fig-decentralized-global-assembly). The abstraction keeps the study measuring the pipeline, not the storage device, consistent with the framing of @4.2.5: an S3-compatible object store would place the unique chunks those counters describe, striping them across nodes, and would add its own write cost, excluded from every figure here @minio @gan2024.]

#figure(
  image("figures/decentralized-global-assembly.svg"),
  caption: [Assembly of the global recipe in the decentralized architecture],
) <fig-decentralized-global-assembly>
