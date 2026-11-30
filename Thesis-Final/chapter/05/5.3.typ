== Decentralized Data-Parallel Architecture <5.4>
#par(first-line-indent: 3em)[The decentralized design has no orchestrator and puts no dataset on the network: before the run the dataset is pre-partitioned into $N$ stream files, one per rank, and each file is placed on its node's local NVMe, so at run time every rank opens its own stream and reads it with local I/O, no rank holds the dataset and none distributes it. @fig-v41-decentralized shows the structure that results: symmetric peers that compute independently and coordinate once, at the end, over digests.]

#figure(
  image("figures/decentralized.svg", width: 30%),
  caption: [Decentralized engine architecture: symmetric peers reading local partitions],
) <fig-v41-decentralized>

#par(first-line-indent: 3em)[Digest count, not dataset size, fixes the communication volume. At 5 GB the global unique set holds about 420,000 digests at 30% duplication and about 227,000 at 70%, which at 32 bytes each is 12.8 MB and 6.9 MB. Against the 5,120 MB the centralized design moves through its collectives, that is a reduction of roughly 400× and 740×. It is not the 256× implied by the ratio of chunk size to digest size, because only unique chunks produce digests while every byte must be transmitted. Coordination occupies a single stage after local processing: one `MPI_Gatherv` for the serialised digest sets, one `MPI_Reduce` for the counters. Rank 0 aggregates and computes the global ratio without touching raw data.]

#par(first-line-indent: 3em)[Discussions of data-parallel deduplication often conflate two properties. *Symmetry* means all ranks perform the same work, so no rank's idleness throttles the others. *Volume* means only the digest set crosses the network. Symmetry would not help if the exchange were large, and low volume would not help if one rank still gathered and redistributed. The gain in @6.6 reflects both, and @5.2.1 shows that either alone is insufficient.]

#par(first-line-indent: 3em)[The design's cost falls on the input, not the runtime. Data must be partitioned before the run, so the partitioning decision must be expressible without reading the data. Fixed-size chunking makes it expressible: partition $i$ is the byte range $[i|D|/N, (i+1)|D|/N)$ rounded to a chunk boundary. Content-defined chunking would not, since boundaries would have to be found by scanning (@2.2.5). That is how the decentralized design is coupled to the chunking choice, and why adaptive chunking appears in @7.2 as an open problem rather than an implemented feature.]
