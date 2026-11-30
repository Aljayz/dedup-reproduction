#import "../../config/common.typ": datatable
== Centralized Architecture: Strong Scaling <6.4>

#par(first-line-indent: 3em)[@tab-6-4 reports the centralized engine at 5 GB across the full node and thread grid. Each cell is a mean with its standard deviation over three replicates, the final column gives the largest coefficient of variation among the row's four cells, and the speedups quoted below use this engine's own sequential mean (@tab-6-2). The table has two regimes, and the boundary between them is the second node.]

#figure(
  datatable("centralized-strong-5gb.csv", 7, size: 8pt, inset: 2pt),
  caption: [Centralized engine at 5 GB: throughput by node and thread count],
) <tab-6-4>

#par(first-line-indent: 3em)[At $N = 1$ the engine behaves as a threaded pipeline and scales well. Throughput rises from 348.5 ± 8.5 MB/s at one thread to 625.0 ± 10.4 at two and 977.9 ± 80.1 at four at 70% duplication, 1.79 and 2.81 times its own single-thread rate, or speedups of 2.30 and 3.60 against its sequential mean, then falls to 726.5 ± 11.5 at eight threads. The fall is the oversubscription penalty: eight logical threads on four physical cores share execution units, and hashing is exactly the arithmetic-heavy code that gains nothing from simultaneous multithreading @utrera2026. This is the highest rate the centralized engine reaches at 5 GB, and it needs one node, because a single rank receives the whole dataset through a memory buffer and never waits for a network transfer between steps.]

#par(first-line-indent: 3em)[@fig-6-4 plots the same grid as throughput against node count at each thread count, for 5 GB and 70% duplication. The regime change appears there as a single step: all four thread counts lie on top of one another on both sides of it, so thread count stops mattering exactly where node count starts to.]

#figure(
  image("figures/strong-centralized.png", width: 75%),
  caption: [Centralized throughput at 5 GB and 70% duplication by node count],
) <fig-6-4>

#par(first-line-indent: 3em)[With a second node in the run, throughput collapses to 34.3 ± 3.0 MB/s (70%) or 31.7 ± 1.0 (30%) at one thread, and stays between 19.9 and 40.4 MB/s for every configuration with $N >= 2$ whatever the thread count; the communication share is 94.4–98.7% throughout. Threading cannot help: raising $K$ from 1 to 8 changes throughput by less than 20% at three and four nodes, because the threads idle while the rank waits in the collective. The residual throughput tracks the interconnect's payload rate, not any compute property, 19.9–36.1 MB/s at three and four nodes against the link's measured 25 MB/s (@4.2.2.1), which identifies the bottleneck as the transfer itself and not the code around it. The collapse holds at every other size: across all five dataset sizes and every thread count with $N >= 2$, the centralized strong-scaling family spans 15.2–45.7 MB/s, with communication accounting for 90.9–98.7% of runtime in every run of that family.]

#par(first-line-indent: 3em)[@fig-6-4b isolates that bottleneck by plotting the communication share of wall-clock time against node count for both engines at one thread and for the decentralized engine at four, on the same 5 GB, 70% duplication configuration. The centralized $K = 4$ and $K = 8$ shares lie within four percentage points of its $K = 1$ curve at every node count (@tbl-b-comm), so one curve carries all three.]

#figure(
  image("figures/comm-overhead.png", width: 75%),
  caption: [Communication share of runtime at 5 GB and 70% duplication],
) <fig-6-4b>

#par(first-line-indent: 3em)[For the centralized engine the share is a step function: 3.0–3.1% at one node and one thread (5.2–7.0% at four and eight threads, still under a tenth of the runtime), and above 90% from the second node onward. At four nodes the compression is slightly less severe at high duplication (94.6% against 97.8% at one thread, 95.8 against 98.6 at four), because a larger unique set makes the gather slightly heavier without changing the dominant term. @5.2.1's serial term accounts for the shape: the transfer of the whole dataset through one interface, which does not shrink with additional nodes and becomes the entire runtime as soon as it is present.]

#par(first-line-indent: 3em)[Dispersion in this family is moderate by the campaign's standards: median coefficient of variation 1.5%, maximum 9.6%, the latter at 70% duplication, two nodes and eight threads, where a 5 GB run takes about two minutes and the collective's completion time varies with channel conditions. @tbl-b-cv-centralized prints the coefficient of variation of every cell in that grid, so each row maximum quoted above can be traced to the cell that sets it.]
