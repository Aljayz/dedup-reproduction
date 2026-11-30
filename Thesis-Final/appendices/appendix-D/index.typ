= APPENDIX D: REPRODUCTION METHOD <appendix-d>
\

#import "../../config/reproduction.typ": repro-url

=== D.1 Scope of the Reproduction

#par(first-line-indent: 3em)[This appendix states what a third party must do to rebuild the conditions of the campaign and, with them, its results. It is a procedure, not a report: the measurements themselves are in @6.0, the matrix that produced them and the testbed they ran on are in #link(<appendix-e>)[Appendix E], and nothing here adds a result or revises one. The unit of reproduction is the campaign rather than a single engine, because the comparison is what the thesis claims and the comparison depends on both engines running on the same bytes, on the same machines, over the same link.]

#par(first-line-indent: 3em)[Five products define a finished reproduction. The first is a four-node commodity cluster on an isolated 802.11ac subnet. The second is two engine binaries, centralized and decentralized, built from one source tree and each usable in a sequential, an MPI-only and a hybrid configuration. The third is the staged per-node layout, one canonical stream split into a partition file per rank and placed on each node's local storage, which stands in for the placement an S3-compatible store would make (@4.2.5). The fourth is the generator's output, byte-reproducible from published seeds, in one canonical layout per dataset size, duplication level and node count. The fifth is the run ledger, from which every table and figure in @6.0 is recomputed by the scripts that accompany the manuscript. Omit any one of the five and the remaining four describe a different experiment.]

#par(first-line-indent: 3em)[The interconnect belongs to the method, not to the incidental conditions. The centralized engine's collapse to the link's payload rate is a finding about distribution over a shared wireless medium (@6.4), so a wired fabric would remove the bottleneck being measured and test a different proposition. A replicator whose hardware differs should record the measured payload rate first and express throughput as a fraction of it, as @6.4 does, rather than compare absolute rates.]

#par(first-line-indent: 3em)[Two scopes are admissible. The full protocol rebuilds all 820 cells and 2,460 runs on four nodes and is the only scope that can match the published numbers within the tolerance of D.8. A reduced two-node variant reproduces the ordering of the two engines and the sign of the size and duplication effects, but not the absolute rates or the point at which the communication share crosses one half, so it is indicative only and must be labelled as such. Any departure from either scope, by a different interconnect, another node count in the full protocol or a different chunk size, is a variant of the experiment and is reported as one.]

=== D.2 Artefact Inventory and Provenance

#par(first-line-indent: 3em)[The published package must let a reader rebuild the campaign without retyping anything from this thesis. It contains the two engine sources and the one Makefile that builds either, the cluster scripts that encode the setup steps, the campaign harness that launched every run, the compose files and configuration for the MinIO service, the generator with its seeds, the run ledger, and the analysis scripts that turn the ledger into the tables and figures of @6.0. It excludes the virtual environment and the installed Node packages, which are rebuilt from their lockfiles, the object payloads under the store's data directory, which are large and reproducible from the seeds, and engine versions earlier than the two measured, which are retained in the repository for provenance but are not needed to reproduce a result. The rule is to publish what cannot be regenerated from something smaller and to exclude what can.]

#par(first-line-indent: 3em)[The stack is pinned rather than described. The record covers the operating-system image and kernel, the MPI implementation and version, OpenSSL, Python and the plotting libraries, Docker, the MinIO image digest where the S3-compatible route is used, and, for each node, the processor model, physical core count, memory capacity and channel population, storage model, wireless adapter and driver. The sources of drift are not equal: an MPI or OpenSSL upgrade moves throughput slightly, while memory topology or a faster link moves it a great deal, and neither can be separated from the result afterwards. Absolute rates in @6.0 are interpretable only against the stack that produced them, which is why the record is published with the ledger and not kept as laboratory notes.]

#par(first-line-indent: 3em)[Each published component carries its provenance: its path in the repository, the stage it serves, whether build, launch, staging or analysis, and the version or commit at which the campaign used it. The deposit's location and contents are stated in #link(<1.6>)[Section 1.6], where the data-availability statement names the archive and its three trees; this section records the provenance of each component instead of restating them, so a reader holding the archive can identify every file the campaign used. #link(<appendix-e>)[Appendix E] records the testbed in the form the deposit carries it.]

=== D.3 Node and Network Rebuild

#par(first-line-indent: 3em)[Four machines of the class described in @4.2.1 are installed with the same operating-system release and given distinct hostnames and static addresses. One user account is created on all four, SSH keys are distributed from one node, and passwordless trust is verified from every node to every other, since an MPI launch that succeeds from one machine and fails from another produces a partial campaign that is hard to diagnose later. Sleep and wireless power saving are disabled on every node, the access point is fixed to one channel, and one MPI process is launched per node. The record that results should have the shape of @tbl-e-3-1.]

#par(first-line-indent: 3em)[The first measurement is not a deduplication run but a network baseline. Throughput between node pairs is recorded with a bandwidth tool before any engine is built, because the campaign's payload rate, about 25 MB/s or 200 Mbps on the reported testbed (@4.2.2), is the quantity the centralized engine's throughput tracks. A rate materially above that band indicates a path other than the intended one, a live wired interface, a newer wireless standard, or competing traffic on the access point, and a campaign run under it would not be comparable with the published one. The baseline is therefore a control on the experiment, not a formality before it.]

#par(first-line-indent: 3em)[Three exit tests close this stage. Passwordless SSH and an MPI launch of a trivial command must succeed from each node across all four, the network baseline must be recorded for every pair, and the clocks must be synchronised, because the ledger's timestamps order the campaign and fix its duration. A difference in kernel patch level between nodes is acceptable and is recorded rather than corrected: the campaign's four nodes differed in exactly that field, as @tbl-e-3-1 shows. What is not acceptable is an unrecorded difference in adapter, driver or link rate, since those are the fields a reader needs in order to know whether the result is comparable.]

=== D.4 Toolchain and Engine Builds

#par(first-line-indent: 3em)[The toolchain is small and its versions are recorded rather than assumed: a C++ compiler fronted by the MPI wrapper, the OpenSSL development headers, and a Python environment rebuilt from its lockfile rather than copied, so that a plotting-library upgrade cannot silently change a table. The MPI implementation decides collective behaviour and the OpenSSL version decides which SHA-256 code path is compiled, and both are recorded per node with the compiler version. Nothing else in the measured path needs a framework installed separately.]

#par(first-line-indent: 3em)[Both engines are built from the one source tree and the one Makefile, which selects the source file with a variable and links OpenSSL: `make SRC=dedup_engine-v2.3.0.cpp` produces the centralized engine and `make SRC=dedup_engine-v4.1.0.cpp` the decentralized one, each compiled with the same optimisation, threading and language flags. The Makefile names its output `dedup_engine` in both cases, so the second build overwrites the first unless each is installed under a distinct name; the harness launches the two from fixed paths and would otherwise run the centralized engine twice. The sequential and MPI-only families are not separate builds: they are the same binaries run with one process and one thread, and with one thread and two or more processes. There are three binaries, not six.]

#par(first-line-indent: 3em)[Three constants govern arithmetic the thesis states in prose, so they are recorded with the build. The centralized engine fixes the number of chunks each rank receives per step, and with it the step count for a given dataset and node count: at four ranks a step is 2,048 chunks, so 5 GB takes 320 steps (@5.6.1). The chunk size fixes the total number of chunks and the volume of digests returned. The decentralized engine fixes the number of chunks per local read. The harness passes the chunk size and the thread count on the command line, so the compiled chunk size applies only when the argument is omitted; the other two cannot be changed without rebuilding. @tbl-d-4-1 lists them with the values in the campaign binaries and the places that depend on them.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8.5pt, table(
    columns: (auto, auto, 1fr),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 4pt,
    table.header([*Constant or flag*], [*Value*], [*Where it governs*]),
    [`CHUNKS_PER_RANK_PER_STEP`], [512 chunks], [Step size and per-step split; centralized build only (@5.3.1, @5.6.1)],
    [`DEFAULT_CHUNK_SIZE`, `CHUNK_SIZE`], [8,192 bytes], [Compiled default chunk size, centralized and decentralized respectively; chunk granularity, chunk totals and digest volume (@5.5.2). The harness passes 8,192 at launch, so this value applies only when the argument is omitted (D.6)],
    [`BATCH`], [128 chunks], [Block read of the decentralized build, 1 MB per call (@5.5.1)],
    [Compiler flags], [`-O3 -pthread -std=c++11`], [Both engines, all five families],
    [Link flags], [`-lssl -lcrypto`], [SHA-256 digests],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.4." + str(n),
  caption: [Compile-time constants and build flags of the two campaign binaries],
) <tbl-d-4-1>

#par(first-line-indent: 3em)[The build exits with a smoke test rather than a successful link: each engine runs a 100 MB dataset on one node and on two, in the sequential, MPI-only and hybrid forms, and the chunk totals, step counts and ratios of those runs are checked against @tbl-d-5-1 and the ratios the generator implies. A build that links but miscomputes the step size fails here, before any campaign time is spent.]

=== D.5 Object Store and Dataset Staging

#par(first-line-indent: 3em)[Datasets are generated from the published seeds rather than shipped. For each size and duplication level the generator emits one canonical stream, which is split into a partition file per rank and copied over SSH to that node's local storage. The split is cached under a key of size, duplication level and node count, because regenerating a 5 GB dataset for each of the 820 cells would dominate the campaign, and each partition file is checksummed so that a corrupted cache entry is detected instead of being measured. That copy is the whole staging step the measurements assume: the campaign placed partitions on local NVMe and no store ran inside a measured run, the delimitation @4.2.5 states and @6.11 repeats as a limit. The harness also carries an S3-compatible route that uploads the streams to a MinIO deployment and pulls them onto each node, for reproducing the deployment rather than the experiment; a run that stages that way puts the store inside the pipeline and must report its cost as part of the result.]

#par(first-line-indent: 3em)[@tbl-d-5-1 gives the payload and chunk total of each size, which are the quantities the staging step must reproduce before a run is admitted.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8.5pt, table(
    columns: (auto, auto, auto, auto),
    align: (center, center, center, center),
    stroke: 0.5pt,
    inset: 4pt,
    table.header([*Dataset (MB)*], [*Payload (bytes)*], [*Chunks at 8,192 B*], [*Weak-scaling node counts*]),
    [100], [104,857,600], [12,800], [4],
    [500], [524,288,000], [64,000], [4],
    [1,024], [1,073,741,824], [131,072], [4],
    [3,072], [3,221,225,472], [393,216], [2],
    [5,120], [5,368,709,120], [655,360], [1],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.5." + str(n),
  caption: [Dataset sizes, payloads and chunk totals, with the node counts available in weak scaling],
) <tbl-d-5-1>

#par(first-line-indent: 3em)[Staging exits on two checks. The chunk total of every generated stream must equal the value in @tbl-d-5-1, which catches a wrong chunk size or a truncated partition before it reaches the campaign. The deduplication ratio at one node must equal the value the ledger records for that size and duplication level, which catches a generator whose seed, pool or injection probability has drifted. Neither check uses the nominal duplication level as its target: the generator reinjects from a pool of unique chunks, so the measured ratio sits near, but not at, the level it is configured to produce, and the ledger value is the only correct comparison.]

=== D.6 Campaign Execution

#par(first-line-indent: 3em)[The campaign is the five families of @3.4.4, sequential, MPI-only, hybrid, strong and weak, executed over both duplication levels, one to four nodes, one to eight threads and three replicates: 820 cells and 2,460 runs, forming 1,230 engine pairs. One MPI process runs per node, with the thread count and chunk size passed at launch (D.4), so a cell is one combination of size, family, engine, node count, thread count and duplication level, measured three times. The runner launches both engines against byte-identical input at every pair, the property @4.2.5 identifies as the basis of the paired design and @6.9 confirms in the ledger, where the ratio is identical between the engines in every cell.]

#par(first-line-indent: 3em)[The campaign is resumable, and it has to be. The published campaign ran for about 41 hours of wall clock, so an interruption is normal rather than exceptional, and the runner records each completed run before launching the next so that a restart continues from the ledger instead of repeating cells. The ledger is therefore both the campaign's memory and the contract a reproduction must satisfy: a run that is absent from it did not happen, and a run that is present but was launched under a different configuration contaminates a cell. @tbl-d-6-1 states the schema, which a reproduction should adopt unchanged so that the analysis scripts run without modification.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (auto, 1fr, auto),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Field*], [*Contents*], [*Unit*]),
    [`dataset_mb`], [Dataset size], [MB],
    [`engine`], [Build: `v2.3.0` centralized, `v4.1.0` decentralized], [label],
    [`test`], [Family: sequential, `mpi_only`, hybrid, strong or weak], [label],
    [`nodes`], [MPI processes launched], [count],
    [`threads`], [Threads per rank], [count],
    [`dup_pct`], [Configured duplication level], [percent],
    [`rep`], [Replicate index], [1--3],
    [`total_chunks`], [Chunks processed], [count],
    [`unique_chunks`], [Distinct chunks in the dataset], [count],
    [`dedup_ratio`], [Chunks divided by distinct chunks], [ratio],
    [`read_seconds`], [Rank 0's file read, summed over steps; empty for every decentralized run (@5.3.1)], [s],
    [`hash_seconds`], [Hashing per step (centralized); batched read, digest, insertion and serial merge on one timer (decentralized) (@5.7.1, @6.9)], [s],
    [`dht_seconds`], [Digest assignment to owner ranks and the unique-count reduction; empty for every decentralized run (@5.6.3)], [s],
    [`comm_seconds`], [Scatter and gather per step (centralized); everything outside the local phase (decentralized)], [s],
    [`total_seconds`], [Wall time inside the engine, start to final report], [s],
    [`throughput_mbps`], [Payload divided by pipeline time], [MB/s],
    [`timestamp`], [When the record was written], [ISO 8601, UTC],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.6." + str(n),
  caption: [Ledger schema: one record per run, the input to every table and figure in the results chapter],
) <tbl-d-6-1>

#par(first-line-indent: 3em)[The two builds do not emit an identical schema, and the ledger records the difference instead of filling it, which matters when the two communication shares are read together. In the decentralized build `hash_seconds` is one timer over the whole local phase, so `comm_seconds` is the remainder of `total_seconds`: serialisation, `MPI_Gatherv` and rank 0's reconciliation (@5.7.1, @6.9). The centralized build times its phases separately, so its `comm_seconds` is the scatter and gather accumulated over steps, and the digest repartitioning it excludes is what `dht_seconds` reports (@5.6.3). A reader comparing the two shares is therefore comparing time outside the local phase with time inside the collectives.]

#par(first-line-indent: 3em)[No figure in @6.0 is transcribed from a console or a spreadsheet. The analysis scripts read the ledger and compute every mean, standard deviation, ratio and share from the replicate records, so a reproduction that adopts @tbl-d-6-1 unchanged can rebuild the tables and charts without touching the engine code. That analysis, and the manuscript build, are outside this appendix, which ends at the ledger; D.7 states the checks that must pass before either starts.]

=== D.7 Ledger Verification Before Analysis

#par(first-line-indent: 3em)[The ledger is verified before anything is computed from it, because a defect that survives into the analysis appears as a result. Five checks are enough, and each costs minutes against the campaign. The first is an identity rather than a comparison: `total_chunks` must equal the dataset size divided by 8,192 bytes for every rank that holds a copy, so a strong, hybrid, MPI-only or sequential record carries the totals of @tbl-d-5-1 and a weak-scaling record carries $N$ times that figure, because weak scaling holds the per-node share constant and grows the dataset with the rank count (@3.4.4, @6.8). The 480 weak-scaling records above one node are the only ones that differ from the table, and they differ by exactly the node count. A record that fails the identity was launched with a different chunk size, and such a record changes the digest volume, the step count in the centralized engine and the ratio at once, so no quantity derived from it is comparable with the rest.]

#par(first-line-indent: 3em)[The second check is that the deduplication ratio agrees between the engines in every cell. The ratio is a property of the input and the chunk size, not of the run (@6.9), so any difference at a fixed size, duplication level and node count means the two engines hashed different bytes: a stale partition in the cache, an injection probability read from a different seed, or a runner that staged one engine's input twice. The third is that `throughput_mbps` equals the payload divided by `total_seconds`, and not by an elapsed time taken outside the engine; the payload is the aggregate the run processed, which is the dataset size except in weak scaling, where it is $N$ times the per-node size. The distinction is not pedantic. The harness timed the pipeline and wrote that value, whereas an external clock adds process launch and partition opening to the denominator, and at 100 MB the decentralized four-node run completes in about 0.2 s, so that overhead is a material share of it (@6.7). A ledger whose throughputs are computed the second way is not wrong about the machine; it is answering a different question from the one @6.4 asks.]

#par(first-line-indent: 3em)[The fourth check is on the shape of the communication share. `comm_seconds` divided by `total_seconds` must lie between 88 and 99% for the centralized engine in every configuration with two or more nodes (@6.4). A centralized share below 85% at two nodes is the most informative single failure available, because it says the transfer is no longer the dominant term, and the account of why that engine collapses would then not apply to the run. For the decentralized engine no single band can serve, because its share follows the thread count rather than the node count: it runs from 0.1% at a single node, where no collective executes, to 89.1% in the 100 MB cell at four nodes and eight threads, where the payload is small enough for the gather to dominate. Over the 5 GB strong-scaling grid it spans 4.3--56.7%, rising from 4.9--7.4% at two nodes and one thread to 42.1--51.3% at four nodes and four as the digest exchange replaces the hashing stage as the largest term (@6.5). A reproduction should check that ordering, not a fixed band.]

#par(first-line-indent: 3em)[The fifth check tests the bound itself. At four nodes and 5 GB, 3,840 MB of the 5,120 leaves through rank 0's interface, and at the recorded 25 MB/s payload rate (@4.2.2) that transfer cannot complete in less than 154 s (@5.6.2). The measured communication time must therefore sit at or above that figure, and in the campaign it sits at 171--265 s. A value below it is not evidence of a faster network: it is a run in which the distribution did not happen the way the design describes, most often because a partition was already resident at the node that was supposed to receive it. The check applies to the centralized engine only, since the decentralized collective carries digests rather than payload, and no comparable floor exists for it.]

#par(first-line-indent: 3em)[The stage closes with a diff against the published ledger for at least one complete cell, both engines and all three replicates, field by field. Timings will differ and are expected to; identifiers, counts and ratios should not. Until that diff is clean, a divergence between the reproduction and the published numbers cannot be attributed to anything, because a fault in the ledger and a difference in the hardware produce the same symptom at this point and are separated only by a record that verifies against the published one. The five checks and the diff are implemented as `Thesis-Final/scripts/verify_ledger.py`, which prints one line per check and exits non-zero on any disagreement; D.10 gives the invocation.]

=== D.8 Acceptance Criteria and Deviations

#par(first-line-indent: 3em)[A reproduction succeeds when it produces 2,460 runs over 820 cells, three replicates in each, and its ledger passes the checks of D.7. Beyond that, the criteria are stated with their tolerance in advance, because a tolerance chosen after the result is not a criterion. The band for every rate, share and ratio below is $plus.minus$20%, and it is hardware-dependent by construction: in the 5 GB four-node grid the criteria are drawn from, the campaign's own replicate dispersion reaches 8.3% (@6.5), and across the whole ledger 84% of cells sit below 5% (@6.11), so a departure of that size points at the testbed rather than at the method. The one quantity whose dispersion approaches the band is the 5 GB sequential baseline at 22.2% and 29.3% (@6.2), and the speedups that rest on it are read as ranges for that reason. The band is applied to each quantity separately and never to a difference of two quantities, since compounding two 20% bands would accept a reproduction that no longer shows the effect.]

#par(first-line-indent: 3em)[The qualitative criteria admit no band, because they are orderings rather than magnitudes. The centralized engine's communication share exceeds 88% at every node count above one, and 90.9% in every run of the strong-scaling family (@6.4), and its throughput tracks the measured payload rate instead of the dataset size, staying flat across a fifty-fold range in size (@6.7). The decentralized engine's speedup rises monotonically from one to four nodes, reaches 3.04--3.29 at four nodes and one thread and 7.4--9.3 at eight threads at 5 GB (@6.5, @6.7), and its communication share stays below the centralized one at equal configuration. The matched engine ratio is 20.9--21.9 at two nodes with one thread, 46.7--57.0 at four with one thread, and 128--140 at four with eight (@6.6). The 154 s bound holds as a lower bound on measured communication time at four nodes and 5 GB (@5.6.2, @6.4).]

#par(first-line-indent: 3em)[@tbl-d-8-1 states each target with the band that admits it and the first explanation to test when it is missed. The rows are ordered so that the cheapest explanation is tried first. The quantities in the upper half are identities and orderings that no hardware can move, so a failure there is a defect in the reproduction and should be found before any time is spent on the rest; those in the lower half are rates and ratios, where a failure is more likely to be the testbed and where the measured link rate settles most cases.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (1fr, auto, auto, 1.15fr),
    align: (left, left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Quantity*], [*Published*], [*Admits*], [*First explanation to test*]),
    [Runs over cells], [2,460 / 820], [exact], [Runner or ledger defect, not hardware],
    [Ratio agreement between engines], [identical in all cells], [exact], [Generator seed, or a stale partition],
    [Throughput denominator], [pipeline time], [exact], [An external clock in the harness],
    [Centralized comm. share, strong, $N >= 2$], [90.9--98.7%], [#box[$>= 90$%]], [Link faster than 25 MB/s; store in the measured path],
    [Centralized throughput, 5 GB, $N = 3$--$4$], [19.9--36.1 MB/s], [$plus.minus$20%], [A different measured payload rate],
    [Comm. time at 4 nodes, 5 GB], [171--265 s], [$>= 154$ s], [Distribution that did not cross the link],
    [Decentralized speedup, 4 nodes, $K = 1$], [3.04--3.29], [$plus.minus$20%], [Core count, storage model, memory topology],
    [Decentralized speedup, 4 nodes, $K = 8$], [7.4--9.3], [$plus.minus$20%], [Oversubscription beyond four cores],
    [Engine ratio, 2 nodes, $K = 1$], [20.9--21.9], [$plus.minus$20%], [A higher payload rate, which lifts the centralized engine],
    [Engine ratio, 4 nodes, $K = 8$], [128--140], [$plus.minus$20%], [Memory topology, then version drift],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.8." + str(n),
  caption: [Acceptance criteria: each published target, the band a reproduction admits, and the likely cause of a miss],
) <tbl-d-8-1>

#par(first-line-indent: 3em)[A deviation is reported in one form, and the form is part of the method. The measured payload rate between node pairs comes first, because it is the quantity to which the centralized results are tied and the one a reader needs in order to place the reproduction anywhere. The configuration that departs from @4.2 follows, from the node count through the memory population to the storage model. The deviation comes last, as a measured value against the published one, with the band it fell outside and the explanation the record supports. A reproduction that reports its numbers without the rate they were obtained at has reported an anecdote; one that reports the rate and the deviation has reported a comparable result, whether or not it lands inside the band.]

=== D.9 Effort, Risks, and Limits

#par(first-line-indent: 3em)[The effort is dominated by the campaign, not by the engineering. Installing the operating system, setting hostnames and addresses, distributing keys and verifying trust, pinning the access point and recording the baseline takes about a day; the toolchain half a day and the store half a day more; the builds and the staging under an hour, with dataset generation the slower half. The campaign itself is forty-one hours of wall clock, resumable at any point, and the analysis is minutes. That is two days of setup around a two-day run, which is why the ledger is published: verifying the analysis against it costs minutes, and only a replicator who doubts the campaign need repeat it.]

#par(first-line-indent: 3em)[Two risks change the result itself rather than its precision: the fabric and the memory topology. A wired fabric removes the bottleneck that produces the central finding, so a wired run is a different experiment and must be reported as one, however well it performs (@6.4, @6.11). Memory topology sets the hashing rate, and with it the compute ceiling against which the communication share is measured, which is why the processor model, core count and channel population belong in the record (@4.2.1). The rest move the numbers within the band of D.8 rather than changing their sign, and each is identified by a field the record already carries; @tbl-d-9-1 lists them with the effect and the record.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (1fr, 1.15fr, 1.15fr),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Risk*], [*Effect on the result*], [*Record that identifies it*]),
    [Wireless adapter or driver], [Absolute rates move; the collapse appears at a different link rate], [Measured payload rate per node pair (D.3)],
    [Wired fabric substituted], [The centralized bottleneck disappears and the result does not reproduce], [The fabric itself, reported as a variant (D.1)],
    [MPI or OpenSSL version drift], [Small throughput shift; the SHA-256 path may differ], [Implementation and version per node (D.4)],
    [Generator or interpreter drift], [Different corpora, unique counts and ratios], [Seeds, interpreter version, partition checksums (D.4, D.5)],
    [Store image drift], [What the S3-compatible staging route measures changes], [MinIO image digest (D.2, D.5)],
    [Different memory topology], [Hashing rate changes, so the compute ceiling moves], [DIMM population and channel count (D.2)],
    [Interrupted campaign], [Partial ledger and incomplete cells], [Restart from the ledger; three replicates per cell (D.6)],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.9." + str(n),
  caption: [Risks that change a reproduction's result, and the record that identifies each],
) <tbl-d-9-1>

#block(breakable: false)[#par(first-line-indent: 3em)[The limits are the campaign's own. Four nodes are a measured ceiling, not an asymptote, so a reproduction on more nodes tests something @6.5 does not claim. No storage product sat in the measured path (@6.11), so nothing here reproduces a store's achieved throughput; inserting one measures a different pipeline. The two-node variant of D.1 is indicative only and cannot reproduce the engine ratios of @6.6. Finally, the method reproduces the experiment that was run, not the ones left unbuilt; the alternatives @6.11 records remain open to a reader who wants them.]]

=== D.10 Commands, Scripts, and Dependencies

#let cmdblock(body) = block(
  width: 100%,
  breakable: false,
  inset: 7pt,
  radius: 2pt,
  stroke: 0.4pt + luma(160),
  fill: luma(247),
)[
  #show raw.where(block: true): set block(fill: none, inset: 0pt)
  #text(size: 6.9pt, body)
]

#par(first-line-indent: 3em)[D.1 to D.9 state each stage in prose. This section reduces the stages to the commands that perform them, names the file each command runs, and lists the packages the run needs. Every path below is inside `Dedup-Thesis/`, which holds the cluster scripts, the two engine sources, the Makefile and the campaign harness. The node names in the blocks are the testbed's four hosts (@tbl-e-3-1); a replicator substitutes their own and keeps the MPI interface on the subnet those nodes share.]

#par(first-line-indent: 3em)[The cluster needs a C++ toolchain, MPI with its development headers, OpenSSL headers, rsync, an SSH server and client, sshpass for the one-time key distribution, iperf3 for the link baseline, tmux for a detached session, and Python 3 with venv for the harness. @tbl-d-10-1 gives each package, what it is for, and the stage that needs it. Nothing outside this list is required to run the campaign or to produce the ledger.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (1.25fr, 1.55fr, 0.95fr),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Package*], [*Purpose*], [*Stage*]),
    [`build-essential`], [C++ compiler and `make` for the engine], [build],
    [`openmpi-bin`], [`mpirun` and the `mpic++` wrapper], [build, launch],
    [`libopenmpi-dev`], [MPI headers and link libraries], [build],
    [`libssl-dev`], [OpenSSL headers for the SHA-256 path], [build],
    [`rsync`], [partition staging to each node], [staging],
    [`openssh-server`, `openssh-client`], [passwordless trust, remote launch], [setup],
    [`sshpass`], [one-time key distribution], [setup],
    [`iperf3`], [link baseline between node pairs], [setup],
    [`tmux`], [detached campaign session], [campaign],
    [`python3`, `python3-venv`], [harness and the ledger writer], [campaign],
    [`prompt_toolkit`], [harness terminal interface], [campaign],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.10." + str(n),
  caption: [Packages the campaign needs, their purpose, and the stage that installs them],
) <tbl-d-10-1>

#par(first-line-indent: 3em)[The versions that matter are pinned in the deposit rather than left to the distribution. The engine is C++11 built with `-O3 -pthread` and linked against OpenSSL; the harness runs on Python 3.12.3 and uses the standard library except for the interactive front end, which a batch reproduction does not need; the campaign ran on OpenMPI 4.1.6, which the deposit's stack record names and which `versions.txt` repeats, since a different 4.x release builds and launches the same code while moving throughput slightly.]

#cmdblock[```text
# on each node, as root; the hostname differs per node
hostnamectl set-hostname server1
apt-get update && apt-get install -y build-essential openmpi-bin \
  libopenmpi-dev libssl-dev rsync openssh-server openssh-client sshpass \
  iperf3 tmux python3 python3-venv
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
```]

#par(first-line-indent: 3em)[The deposit carries one script per step rather than a single driver, so a step that fails can be rerun without repeating the ones before it. @tbl-d-10-2 names them with the stage each serves. The harness is the longest of them: `benchmarks_script/lib/dataset.py` generates the canonical corpora from the published seeds and places one partition per rank, `lib/common.py` builds the `mpirun` line every run is launched with, and `lib/actions.py` holds the plan, the checkpoint, the resume logic and the preflight report.]

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (1.65fr, 0.8fr, 1.75fr),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Script*], [*Stage*], [*What it does*]),
    [`Dedup-Thesis/scripts/copy-sshkey.sh`], [setup], [generates an ed25519 pair and installs it on every node],
    [`Dedup-Thesis/scripts/utils.sh`], [setup], [address lists from `.env`, SSH options, reachability test; sourced by the other scripts],
    [`Dedup-Thesis/scripts/check-cluster-trust.sh`], [setup], [verifies root-to-root SSH from the master to each node],
    [`Dedup-Thesis/scripts/install-cluster-dependencies.sh`], [setup], [installs the build toolchain on the nodes],
    [`Dedup-Thesis/dedup-engine/Makefile`], [build], [builds either engine with `mpic++`],
    [`Dedup-Thesis/benchmarks_script/benchmark`], [campaign], [entry point; creates the venv and dispatches to the CLI or the TUI],
    [`Dedup-Thesis/benchmarks_script/lib/dataset.py`], [staging], [canonical generator, seed 42, partition placement],
    [`Dedup-Thesis/benchmarks_script/lib/common.py`], [campaign], [launch line, logging, result parsing],
    [`Dedup-Thesis/benchmarks_script/lib/actions.py`], [campaign], [plan, checkpoint, resume, status, preflight],
    [`Thesis-Final/scripts/verify_ledger.py`], [verification], [the five checks of D.7 and the published diff],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.10." + str(n),
  caption: [Scripts in the deposit, the stage each serves, and what each does],
) <tbl-d-10-2>

#par(first-line-indent: 3em)[Setup and trust come first, because every later command reaches the other three nodes over SSH. `copy-sshkey.sh` reads its addresses from `Dedup-Thesis/.env`, which holds one `SERVER<n>_IP` line per node and the `MPI_NODES` list, generates the key pair and installs it; the password map at the top of that script is the testbed's, so it is replaced before the first run. `check-cluster-trust.sh` then verifies that the master reaches each node as root without a password, and a trivial MPI launch across all four closes the stage.]

#cmdblock[```text
cd Dedup-Thesis
./scripts/copy-sshkey.sh
./scripts/check-cluster-trust.sh
mpirun --allow-run-as-root --mca btl_tcp_if_include 192.168.0.0/24 \
  --host server1,server3,server4,server6 hostname
```]

#par(first-line-indent: 3em)[The link baseline is measured before either engine is built, and the record of the stack is written at the same time (@tbl-e-3-1). iperf3 runs in daemon mode on three nodes and is measured from the fourth, which is the pair that carries the campaign's aggregations.]

#cmdblock[```text
for host in server3 server4 server6; do ssh "$host" 'iperf3 -s -D'; done
for host in server3 server4 server6; do iperf3 -c "$host" -t 20; done

{
  date -Is
  uname -srm
  mpirun --version | head -1
  openssl version
  python3 --version
  for host in server1 server3 server4 server6; do
    ssh "$host" 'hostname; lscpu | grep -E "Model name|^CPU\(s\)"; free -g | head -2'
  done
} > versions.txt
```]

#par(first-line-indent: 3em)[Both engines build from the one Makefile, and each is installed at the path the harness launches (`Dedup-Thesis/benchmarks_script/lib/config.py`). Building the second overwrites the first in the source tree, so the first is copied out before the second is built. A single-node run of each against a staged partition confirms the binary, the MPI library and the OpenSSL linkage before any campaign time is spent.]

#cmdblock[```text
cd Dedup-Thesis/dedup-engine

make clean && make SRC=dedup_engine-v2.3.0.cpp
install -D -m 755 dedup_engine /home/server1/Dedup-Thesis/dedup-engine/dedup_engine

make clean && make SRC=dedup_engine-v4.1.0.cpp
install -D -m 755 dedup_engine /data/dedup_engine_v41

mpirun --allow-run-as-root --host server1 \
  /home/server1/Dedup-Thesis/dedup-engine/dedup_engine /tmp/fair/partition_0.dat 8192 1
```]

#par(first-line-indent: 3em)[Staging generates the canonical dataset for a size and duplication level once, records its SHA-256 in a manifest, and copies one partition per rank to each node's local storage, which is the placement an S3-compatible store would make (@4.2.5). `paths` prints where the harness writes results and checkpoints, and `preflight` checks node reachability, free space, both engine binaries and the determinism of the generator before the first run starts.]

#cmdblock[```text
cd Dedup-Thesis/benchmarks_script
./benchmark paths
./benchmark preflight --dataset 5120
```]

#par(first-line-indent: 3em)[The campaign runs one dataset size at a time into one output directory, so that a size can be resumed or repeated alone. `plan` prints the matrix and the estimated wall clock without running anything, and `run` refuses a non-empty output directory unless `--resume` is given. The published tree holds one directory per size under `data/`, named by the same labels the thesis uses.]

#cmdblock[```text
DATA="$(cd ../.. && pwd)/data"

for pair in 100:100mb 500:500mb 1024:1gb; do
  size=${pair%%:*}; label=${pair##*:}
  ./benchmark run --dataset "$size" --tests all --n-values 1,2,3,4 \
    --k-values 1,2,4,8 --dup both --reps 3 \
    --output-dir "$DATA/fair_benchmarks_$label" --yes
done

# 3 GB and 5 GB: weak scaling stops where the dataset no longer fits
for label in 3gb 5gb; do
  case "$label" in 3gb) size=3072; wnm=1,2 ;; 5gb) size=5120; wnm=1 ;; esac
  ./benchmark run --dataset "$size" --tests seq,mpi,hybrid,strong \
    --k-values 1,2,4,8 --dup both --reps 3 \
    --output-dir "$DATA/fair_benchmarks_$label" --yes
  ./benchmark run --dataset "$size" --tests weak --n-values "$wnm" \
    --k-values 1,2,4,8 --dup both --reps 3 \
    --output-dir "$DATA/fair_benchmarks_$label" --yes --resume
done
```]

#par(first-line-indent: 3em)[The runner checkpoints after every attempt, so an interrupted campaign is resumed rather than restarted. `status` reports what is complete, what failed and whether the engines are paired; `resume --dry-run` reconciles the checkpoint against the results already on disk and states what it would run; `clean` removes the temporary partitions under `/tmp/fair` and never touches results.]

#cmdblock[```text
./benchmark status   --output-dir "$DATA/fair_benchmarks_5gb"
./benchmark resume   --output-dir "$DATA/fair_benchmarks_5gb" --dry-run
./benchmark resume   --output-dir "$DATA/fair_benchmarks_5gb" --yes
./benchmark clean    --dry-run
```]

#par(first-line-indent: 3em)[The ledger is verified from the repository root before anything is computed from it. `verify_ledger.py` runs the five checks of D.7 over every `result.json` and prints one line per check with the number of records it examined; `--compare` diffs a reproduction against the published tree on the identity fields. Exit status is zero only when every check passes. On the published ledger the run takes under a second and prints this.]

#cmdblock[```text
cd <repository root>
python3 Thesis-Final/scripts/verify_ledger.py --data data
python3 Thesis-Final/scripts/verify_ledger.py --data data --compare /path/to/published/data
```]

#cmdblock[```text
Ledger: data
Runs: 2460   Cells: 820   Engine pairs: 1230

  1 chunk identity           2460 records, 0 disagree
  2 ratio agreement          410 cell pairs, 0 disagree
  3 throughput               2460 records, 0 disagree
  4 communication share      960 records, 0 disagree
  5 egress floor             48 records, 0 disagree

weak coverage at   100 MB: N = [1, 2, 3, 4]
weak coverage at   500 MB: N = [1, 2, 3, 4]
weak coverage at  1024 MB: N = [1, 2, 3, 4]
weak coverage at  3072 MB: N = [1, 2]
weak coverage at  5120 MB: N = [1]

PASS
```]

#block(breakable: false)[#par(first-line-indent: 3em)[The stage that runs without the cluster is ledger verification: it needs only a result tree, which is why a reader who doubts the numbers in @6.0 can settle the part that bears on them in minutes while a reader who doubts the campaign has to repeat it (@6.11). A reproduction that has its own runs works the other way: the `--compare` diff comes first, because it separates a difference in the ledger from a difference in the hardware, and the analysis follows against the new tree.]]

=== D.11 Source Package

#par(first-line-indent: 3em)[The files this appendix describes are distributed, not printed. The package is
#box[#link(repro-url)[#repro-url]], and its root holds every file a reproduction runs, grouped by the stage
that uses it, with the manuscript sources beside them and a README that maps each directory to the section
of this appendix that explains it. The
package is the citable artefact: it can be downloaded, diffed and updated, which a page of typeset code cannot.]

#par(first-line-indent: 3em)[@tbl-d-11-1 lists what the package contains and where each part is explained here.
The two engine sources and their Makefile are the binaries of D.4; the four cluster scripts are D.3; the
benchmark harness, including its interactive terminal front end, is D.5 to D.7; the compose files are the
optional store route of D.5; the analysis scripts and the campaign ledger are D.7. Credentials are not part
of the package: every password in the published scripts is a placeholder, and the testbed's own `.env` is not
distributed.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8pt, table(
    columns: (1.2fr, 2.6fr, 0.9fr),
    align: (left, left, left),
    stroke: 0.5pt,
    inset: 3.5pt,
    table.header([*Directory*], [*What it holds*], [*Explained in*]),
    [`cluster/`], [key distribution, address lists, trust check, package installation], [D.3],
    [`engine/`], [both engine sources and the one Makefile that builds either], [D.4],
    [`harness/`], [dataset generator, launch line, run loop, ledger writer, CLI and terminal front end], [D.5–D.7],
    [`store/`], [optional MinIO/S3-compatible staging stack], [D.5],
    [`analysis/`], [the scripts that derive every table and figure from the ledger], [D.7],
    [`ledger/`], [`runs.csv`, one row per run, 2,460 rows], [D.6, D.7],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "D.11." + str(n),
  caption: [Contents of the reproduction package],
) <tbl-d-11-1>

#par(first-line-indent: 3em)[The listings that earlier drafts of this appendix carried are removed rather than
summarised. Eighteen files printed in full added roughly seventy pages to a manuscript whose argument they do
not advance, and a typeset copy cannot be executed, searched or corrected. The package is the same code, kept
in one place, so that the text and the files cannot drift apart between revisions. A reader who wants the
detail should clone the repository and read the file the relevant section names; a reader who wants to check that
the campaign is reproducible should run the acceptance checks of D.8 against the ledger of D.7.]

#par(first-line-indent: 3em)[If the package cannot be reached, the thesis remains complete without it: every
number in @6.0 is derived from the ledger, the ledger's schema is given in @tbl-d-6-1, and D.8 states the
tolerances a reproduction must meet. The package shortens that path; it is not a hidden premise of the
results.]
