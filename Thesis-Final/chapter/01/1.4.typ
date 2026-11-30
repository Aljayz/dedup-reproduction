== Specific Objectives <1.4>
#par(first-line-indent: 2em)[In line with the general objective, six specific objectives guide the implementation and evaluation of the hybrid framework:]
#list(indent: 3em, marker: [a.])[
To identify from the literature the computational and communication bottlenecks of hash-based deduplication, and the parallelisation strategies proposed against them.]
#list(indent: 3em, marker: [b.])[
To design a two-tier hybrid architecture that assigns shared-memory parallelism to hashing within a node and distributed-memory coordination to the exchange between nodes, in a centralized and a decentralized variant.]
#list(indent: 3em, marker: [c.])[
To implement the framework together with sequential and MPI-only baselines, instrumenting each run so that hashing, index and communication time are recorded separately.]
#list(indent: 3em, marker: [d.])[
To evaluate both variants on synthetically generated datasets of five sizes and two duplication levels, with three replicates per configuration, under a design in which every engine-to-engine comparison uses identical input bytes.]
#list(indent: 3em, marker: [e.])[
To quantify throughput, speedup, parallel efficiency, communication share and deduplication ratio, reporting each as a mean with its standard deviation across replicates.]
#list(indent: 3em, marker: [f.])[
To set the measured performance against published deduplication systems and to derive design recommendations.]
