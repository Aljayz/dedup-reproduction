= APPENDIX A: DEFINITION OF TERMS <appendix-a>

=== A.1 Abbreviations
#v(0.6em)

#block[
  #set par(leading: 0.65em, spacing: 0pt)
  #table(
    columns: (auto, 1fr),
    inset: (x: 0.55em, y: 0.3em),
    stroke: none,
    align: (left, left),
    [API], [Application programming interface],
    [CPU], [Central processing unit],
    [CV], [Coefficient of variation],
    [DHT], [Distributed hash table],
    [HPC], [High-performance computing],
    [HTTP], [Hypertext Transfer Protocol],
    [IOPS], [Input/output operations per second],
    [L3], [Level-3 cache, the last-level cache on the testbed's processors],
    [Mbps], [Megabits per second],
    [NVMe], [Non-Volatile Memory Express],
    [S3], [Amazon Simple Storage Service, whose API defines the interface used here],
    [SD], [Standard deviation],
    [SHA-256], [Secure Hash Algorithm with a 256-bit digest],
    [SSD], [Solid-state drive],
    [TCP], [Transmission Control Protocol],
    [Wi-Fi], [Wireless local-area network, IEEE 802.11],
  )
]

=== A.2 Defined Terms
#par(first-line-indent: 3em)[_*Data Deduplication*_. A data-reduction technique for redundant copies of recurring data. A stream is segmented into chunks, each chunk is fingerprinted, and only the first occurrence of every distinct fingerprint is stored; later occurrences become references @zhu2008 @feng2022.]

#par(first-line-indent: 3em)[_*Hybrid Parallel Computing*_. A programming model combining two or more levels of parallelism to match the levels of a hardware hierarchy. In this study it refers specifically to the combination of shared-memory threading (Pthreads) within a node and distributed-memory message passing (MPI) between nodes @grama2003 @bhowmik2024.]

#par(first-line-indent: 3em)[_*Node*_. One complete computer in the cluster: a processor with its cores and cache, its own main memory, its own local storage device, and one network interface. In this study every node has four physical cores, eight logical threads, sixteen gigabytes of memory, fifteen of them visible to the operating system, and one NVMe device, and each node hosts exactly one MPI process.]

#par(first-line-indent: 3em)[_*Rank*_. The identifier MPI assigns to a process within a communicator. Because one process is launched per node, "rank" and "node" are used interchangeably in this thesis except where the distinction matters (the orchestrator rank in the centralized design, for example, which hashes its own slice as well).]

#par(first-line-indent: 3em)[_*Thread*_. An execution context sharing its process's address space. Threads are created with POSIX Threads and are the unit of intra-node parallelism in this study; $K$ denotes their number per rank.]

#par(first-line-indent: 3em)[_*Pthreads (POSIX Threads)*_. The standardized interface for creating threads in a shared-memory process and synchronising them. It is used here for the hashing stage and for the merge that follows it @butenhof1997.]

#par(first-line-indent: 3em)[_*MPI (Message Passing Interface)*_. The standardized interface for communication between processes that do not share memory, used here for partitioning, digest exchange, and the reductions that produce global counts @gropp2014.]

#par(first-line-indent: 3em)[_*Cloud Storage System*_. A storage service exposing data over a network namespace and distributing it across many servers, typically an S3-compatible object store such as MinIO, Ceph, or Amazon S3. Such a store stripes each object across nodes at write time, which is the property the testbed reproduces by pre-partitioning datasets @minio @mell2009.]

#par(first-line-indent: 3em)[_*Object Store*_. A storage service that manages opaque objects addressed by key, not blocks addressed by location, placing each object's extents across a set of storage nodes and protecting them with replication or erasure coding @ghemawat2003 @parast2025.]

#par(first-line-indent: 3em)[_*Striping*_. The placement of consecutive extents of one object on different storage nodes so that reads and writes proceed in parallel. In this study, pre-partitioning a dataset into one stream per node reproduces the ingest-time striping an object store performs @minio.]

#par(first-line-indent: 3em)[_*Throughput*_. The volume of data deduplicated per unit of wall-clock time, reported in megabytes per second and computed per replicate before averaging (@eq-throughput).]

#par(first-line-indent: 3em)[_*Scalability*_. How far throughput is preserved, or improved, as nodes or threads are added. Strong scaling holds the dataset fixed; weak scaling grows the dataset with the node count @gustafson1988.]

#par(first-line-indent: 3em)[_*Content-Addressable Storage (CAS)*_. A storage model in which data is located by a digest of its content, not by an address or path, which makes a chunk's identity independent of where it is stored @quinlan2002.]

#par(first-line-indent: 3em)[_*Chunking*_. The division of a stream into the units that are fingerprinted. Fixed-size chunking is used throughout the study; content-defined chunking, which selects boundaries by content, is discussed in @2.2.5 and excluded in @1.5 @xia2016.]

#par(first-line-indent: 3em)[_*Chunk Size*_. The number of bytes per chunk, fixed at 8,192 in every configuration, which sets both the granularity of redundancy detection and the number of index entries per gigabyte @zhu2008.]

#par(first-line-indent: 3em)[_*Cryptographic Hashing*_. A one-way function mapping a chunk to a fixed-length digest. SHA-256 is used throughout, and a match between digests is treated as a match between chunks @li2024sha.]

#par(first-line-indent: 3em)[_*Fingerprint Index*_. The structure recording which digests have been seen. Each rank maintains its own index as a hash set of 32-byte digests, and global uniqueness is decided by exchanging those sets @lillibridge2009 @castro2025.]

#par(first-line-indent: 3em)[_*Global Index*_. The union of the per-rank indices after reconciliation, which determines the number of distinct chunks in the dataset and therefore the deduplication ratio @dong2023.]

#par(first-line-indent: 3em)[_*Deduplication Ratio*_. The number of chunks processed divided by the number of distinct chunks retained (@eq-dedup-ratio). A ratio of one indicates no redundancy @zhu2008.]

#par(first-line-indent: 3em)[_*Speedup*_. The throughput of a parallel configuration divided by the throughput of the same engine's sequential implementation on the same data (@eq-speedup). Speedup is normalised per engine because the two sequential binaries differ measurably (@6.2).]

#par(first-line-indent: 3em)[_*Parallel Efficiency*_. Speedup divided by the number of processing units, expressed as a percentage (@eq-efficiency).]

#par(first-line-indent: 3em)[_*Communication Overhead Ratio*_. The fraction of wall-clock time spent inside MPI collectives and in packing their buffers (@eq-comm-overhead). Above one half, coordination limits the configuration rather than computation @culler1993.]

#par(first-line-indent: 3em)[_*Replicate*_. One execution of a configuration. Three replicates were run per cell, and their dispersion is reported as a coefficient of variation rather than discarded @leboudec2022.]

#par(first-line-indent: 3em)[_*Run Ledger*_. The per-run record of configuration and timings from which every table and figure in @6.0 is recomputed. It accompanies the manuscript so that the campaign can be re-derived without being repeated @pritchard2025.]

#par(first-line-indent: 3em)[_*Node Failure*_. Loss of a participating node during a run. The prototype does not tolerate it: the process stops, surviving ranks remain blocked in the pending collective, and no recovery path exists. This is stated as a limitation in @1.5 and addressed as a recommendation in @7.2.]

== A.3 Notation
#v(0.6em)

#par(first-line-indent: 3em)[Every symbol that appears in the eleven numbered equations of @3.3 and @3.4 is defined here, with the unit in which its value is reported. Where one symbol carries more than one meaning, each use is listed with the equation that defines it.]

// The table is kept whole: its header must not stand alone at the foot of the
// page, and at 9 pt the heading, the header row and all rows set on one page.
#block(breakable: false)[
  #set text(size: 9pt)
  #set par(leading: 0.65em, spacing: 0pt)
  #table(
    columns: (auto, 1fr),
    inset: (x: 0.55em, y: 0.28em),
    stroke: none,
    align: (left, left),
    [*Symbol*], [*Quantity and unit*],
    [$T$], [Throughput, the volume of data deduplicated per unit of wall-clock time, in MB/s (@eq-throughput).],
    [$D$], [Volume of the dataset processed in a run, in MB.],
    [$t$], [Wall-clock execution time of a run, in seconds.],
    [$t_"total"$], [Total wall-clock time of a run, in seconds.],
    [$t_"comm"$], [Time spent inside the instrumented MPI collectives and in packing their buffers, in seconds.],
    [$t_"proc"$], [Time spent in hashing and merge work, $t_"total" - t_"comm"$, in seconds (@eq-processing-time).],
    [$N$], [Number of MPI ranks, one per node; also the node count.],
    [$K$], [Number of Pthreads per rank.],
    [$S_(N,K)$], [Speedup at $N$ ranks and $K$ threads relative to the same engine's sequential mean, dimensionless (@eq-speedup).],
    [$T_"seq"$], [Mean throughput of that engine's own sequential binary on the same bytes and duplication level, in MB/s.],
    [$T_(N,K)$], [Mean throughput at $N$ ranks and $K$ threads, in MB/s.],
    [$E_(N,K)$], [Parallel efficiency, $S_(N,K) \/ (N times K)$, dimensionless and reported as a percentage (@eq-efficiency).],
    [$C$], [Communication overhead ratio, $t_"comm" \/ t_"total"$, dimensionless (@eq-comm-overhead).],
    [$R$], [Deduplication ratio, $T_"chunks" \/ T_"unique"$, dimensionless (@eq-dedup-ratio).],
    [$T_"chunks"$], [Total number of 8 KB chunks processed in a run.],
    [$T_"unique"$], [Number of distinct SHA-256 digests in the global index after the run.],
    [$p$], [Parallel fraction of the workload in Amdahl's law, dimensionless (@eq-strong-scaling).],
    [$S_"strong"$], [Speedup bound at $N$ nodes under Amdahl's law, dimensionless (@eq-strong-scaling).],
    [$S_"weak"$], [Speedup at $N$ nodes under Gustafson's law, dimensionless (@eq-weak-scaling).],
    [$alpha$], [Serial fraction of the workload in Gustafson's law, dimensionless (@eq-weak-scaling).],
    [$sigma$], [Contention parameter of the Universal Scalability Law, dimensionless and not fitted (@eq-usl-framework).],
    [$kappa$], [Coherency parameter of the Universal Scalability Law, dimensionless and not fitted (@eq-usl-framework).],
    [$S (N)$], [Capacity at $N$ nodes predicted by the Universal Scalability Law, dimensionless (@eq-usl-framework).],
    [$T_"max"$], [Throughput ceiling imposed by the device request rate, in MB/s (@eq-iops).],
    [$"IOPS"$], [Input/output operations per second sustained by one NVMe device (see A.1).],
    [$S$], [Block size in bytes in the IOPS bound (@eq-iops); the set of dataset sizes ${100, 500, 1024, 3072, 5120}$ MB in the test-matrix count (@eq-test-matrix).],
    [$s$], [One dataset size in the weak-scaling sum, in MB (@eq-test-matrix).],
    [$N_w (s)$], [Number of node counts available in weak scaling at dataset size $s$, dimensionless: ${4, 4, 4, 2, 1}$ for the five sizes (@eq-test-matrix).],
    [$R$], [Number of runs per engine in the test-matrix count (@eq-test-matrix), distinct from the deduplication ratio above; the factor $3$ in that equation is the replicate count and $2$ the engine count.],
  )
]
