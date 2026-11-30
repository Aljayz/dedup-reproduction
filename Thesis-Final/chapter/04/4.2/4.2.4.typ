#pagebreak()
#set heading(depth: 3)

=== MPI and Threading Configuration <4.2.4>

#par(first-line-indent: 3em)[Runtime configuration stayed constant across engines and families:]
#list(indent: 3em)[*Process mapping:* one MPI rank per node, so the rank count equals $N$. No rank is reserved as a dedicated orchestrator in the decentralized engine; in the centralized engine rank 0 performs both orchestration and its share of work.]
#list(indent: 3em)[*Thread count:* $K in { 1, 2, 4, 8 }$ threads per rank. $K = 1$ runs the pipeline single-threaded inside each rank, which is the configuration that isolates the MPI tier; $K = 4$ equals the physical core count; $K = 8$ oversubscribes the cores through simultaneous multithreading @utrera2026.]
#list(indent: 3em)[*Pinning:* ranks were bound to their node's socket so that no migration occurred mid-run, and threads were left to the operating system scheduler so that the measured thread scaling reflects the platform's default behaviour, not a hand-tuned affinity map @mohamed2023.]
#list(indent: 3em)[*Collectives:* the centralized engine uses `MPI_Scatterv` for data distribution, `MPI_Gather` for step-level digest collection, `MPI_Scatterv` again for index partition distribution, and `MPI_Reduce` for the unique count. The decentralized engine uses `MPI_Barrier` at start, `MPI_Gatherv` for digest exchange, and `MPI_Reduce` for the global count @gropp2014.]
#list(indent: 3em)[*Chunk size:* 8,192 bytes, fixed, in every configuration @zhu2008.]
#list(indent: 3em)[*Replicates:* three per cell, executed as separate process launches, not as repeated loops inside one launch, so that process start-up, file cache state, and page-cache warming are re-established for each replicate.]

#par(first-line-indent: 3em)[In the centralized engine, communication time accumulates `MPI_Wtime` intervals placed immediately before and after each collective, plus the time spent packing digests into contiguous transmission buffers. The decentralized engine reaches the same quantity by subtraction: its hashing timer closes with the merge, and everything from that point to the completion of the final gather is charged to communication, which covers its two reductions, its count gather and its variable-length gather. Including pack time is conservative, since it charges serialisation to communication, not computation. The effect is slight for the centralized engine, where packing is trivial, and larger for the decentralized engine, where packing is the dominant part of the exchange. At $N = 1$ the share stays below 1.3% in the decentralized engine and between 2% and 7% in the centralized one, because the self-collective moves nothing over the network and only the buffer copy and the orchestrator's own copy remain (@6.4).]
