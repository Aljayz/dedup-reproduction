#import "../../config/common.typ": eq, datatable
= APPENDIX E: EXPERIMENTAL MATRIX, STATISTICS, AND TESTBED RECORD <appendix-e>
\

#par(first-line-indent: 3em)[This appendix records the material a reader needs in order to check the campaign's arithmetic and to reproduce its conditions: the test-case formula and the matrix it generates, the descriptive statistics behind the one exploratory test referred to in @6.6, the counting method used for @3.4.4, and the testbed itself.]

=== E.1 Test-Case Formula and Counting Method
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[The campaign size is derived from the counting formula. For each engine, with dataset sizes $S$ and $N_w(s)$ node counts available in weak scaling at size $s$, the number of runs is:]

$ R = 3 times 2 times sum_(s in S) [ 1 + 3 + 9 + 16 + 4 N_w(s) ] $

#par(first-line-indent: 3em)[The five terms in brackets count, in order, the sequential configuration ($N = 1$, $K = 1$), the MPI-only family ($N in {2, 3, 4}$, $K = 1$), the hybrid family ($N in {2, 3, 4}$, $K in {2, 4, 8}$), the strong-scaling grid ($N in {1, dots, 4}$, $K in {1, 2, 4, 8}$), and the weak-scaling grid at four thread counts. The factors are the two duplication levels and the three replicates. With $S = {100, 500, 1024, 3072, 5120}$ MB, $N_w = {4, 4, 4, 2, 1}$, and two engines, the formula yields 2,460 runs, which is the number of records in the ledger. @tbl-e-matrix gives the resulting matrix family by family.]

#counter(figure.where(kind: "appendix-table")).update(0)

#figure(
  block(breakable: false, text(size: 8.5pt, table(
    columns: (auto, 1.1fr, 1.55fr, auto, auto, 1.25fr, auto),
    align: (left, left, left, center, center, left, right),
    stroke: 0.5pt,
    inset: 4pt,
    table.header([*Family*], [*Engine*], [*Parallel structure*], [*$N$*], [*$K$*], [*Datasets*], [*Runs*]),
    [Sequential], [Both], [One process, one thread], [1], [1], [all five], [60],
    [MPI-only], [Both], [One rank per node, no thread pool], [2--4], [1], [all five], [180],
    [Hybrid], [Both], [One rank per node plus thread pool], [2--4], [2, 4, 8], [all five], [540],
    [Strong], [Both], [Both designs, full grid], [1--4], [1, 2, 4, 8], [all five], [960],
    [Weak], [Both], [Dataset grows with node count], [1--4], [1, 2, 4, 8], [100 MB to 5 GB], [720],
    [*Total*], [], [], [], [], [], [*2,460*],
  ))),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "E.1." + str(n),
  caption: [Executed experimental matrix, both engines and three replicates per cell],
) <tbl-e-matrix>

=== E.2 Exploratory Inferential Test
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[The study's conclusions rest on the size of the measured ratios, not on a hypothesis test (@3.5). One test is nevertheless reported so that the reader can see how far the headline engine difference exceeds replicate noise. For each dataset size and duplication level, the three replicate throughputs of the centralized engine at four nodes and four threads were compared with the three replicate throughputs of the decentralized engine at the same configuration, using Welch's unequal-variance $t$-test. Equal dispersion is not assumed, and the data would violate it: the two engines differ by an order of magnitude in variance. The ten resulting $p$-values were adjusted by the Holm step-down procedure to control the family-wise error rate across the ten comparisons.]

#par(first-line-indent: 3em)[The test is labelled exploratory for three reasons: the sample is three per group, the degrees of freedom consequently collapse to about two, and the normality assumption cannot be checked at that size. Its value is diagnostic, not inferential. A null result would have indicated that the campaign's replicates were too noisy to support the comparison, and the test exists to show that they were not @leboudec2022.]

#figure(
  datatable("welch-tests.csv", 9, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "E.2." + str(n),
  caption: [Welch tests with Holm correction at four nodes and four threads],
) <tbl-e-welch>

#par(first-line-indent: 3em)[Every comparison rejects the null of equal means after correction, with the smallest absolute $t$ statistic at 1 GB and 30% duplication ($|t| = 8.17$) and the largest at 3 GB and 70% duplication ($|t| = 139.69$). The test therefore confirms that the twenty- to one-hundred-and-forty-fold ratios reported in @6.6 are no artefacts of replicate dispersion. It does not establish that differences of a few percent elsewhere in the chapter are real, and no conclusion of this thesis depends on such a difference (@4.3.4).]

=== E.3 System Report, Testbed Layout, and Run Record
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[The testbed is documented here in three forms, each recorded, not reconstructed. @tbl-e-3-1 is a system report read from the four campaign nodes; @fig-e-3-1 gives their physical layout as configured for the campaign; @fig-e-3-2 reproduces the campaign console record for the four-node 5 GB configurations and closes with the completion line of the core run set, 341 of the campaign's 396 runs at this size.]

#figure(
  text(size: 8pt, table(
    columns: (auto, 1.5fr, auto, 1.45fr, 1.3fr, auto),
    align: (left, left, center, left, left, center),
    stroke: 0.5pt,
    inset: 4pt,
    table.header([*Node*], [*Processor*], [*Memory*], [*Storage*], [*Wireless adapter*], [*Kernel*]),
    [1 (server1)], [Intel i7-10510U, 4C/8T], [15 GiB], [Samsung PM991a, 128 GB], [QCA6174 802.11ac], [6.8.0-142],
    [2 (server3)], [Intel i7-10510U, 4C/8T], [15 GiB], [Samsung PM991a, 128 GB], [QCA6174 802.11ac], [6.8.0-134],
    [3 (server4)], [Intel i7-10510U, 4C/8T], [15 GiB], [Samsung PM991a, 128 GB], [QCA6174 802.11ac], [6.8.0-136],
    [4 (server14)], [Intel i7-10510U, 4C/8T], [15 GiB], [Samsung PM991a, 128 GB], [QCA6174 802.11ac], [6.8.0-134],
  )),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "E.3." + str(n),
  caption: [System report of the four campaign nodes, read over SSH: identical hardware, differing only in kernel patch level],
) <tbl-e-3-1>

#par(first-line-indent: 3em)[The report was read from each node with `lscpu`, `free`, `lsblk`, `lspci`, `ip`, and `uname`. Processor, memory capacity, storage model and wireless adapter agree on all four machines, so the homogeneity stated in @4.2.1 is a measured property of the deployment, not an assumption about it. The kernel patch level is the only field that varies.]

#figure(
  image("figures/testbed-layout.svg", width: 72%),
  kind: "appendix-image",
  supplement: [Figure],
  numbering: n => "E.3." + str(n),
  caption: [Physical layout: four nodes on one dedicated 5 GHz access point, wired interfaces unconnected],
) <fig-e-3-1>

#par(first-line-indent: 3em)[The layout follows the configuration described in @4.2.2. The wired interface is present but down on all four nodes, so the access point is the only path between them and every message a run exchanges crosses it.]

#par(first-line-indent: 3em)[The extract in @fig-e-3-2 is transcribed from `console_core.log` in the 5 GB campaign directory, timestamps and values included; no line was retyped or reconstructed. The build identifier that opens each line has been replaced by the design label used throughout this thesis, so the record carries the same two names as every other page. The duration printed beside each result is the wall clock of its launch, while the throughput divides the 5,120 MB payload by the harness's measured pipeline time, which is shorter by the start-up interval: multiplying the two columns therefore overstates the dataset by about 1%, as 20.177 × 256.8 s = 5,181 MB shows for the first line, whose ledger record gives 253.8 s of pipeline time.]

#figure(
  block(width: 100%, inset: 7pt, radius: 2pt, stroke: 0.4pt + luma(160), fill: luma(247))[
    #show raw.where(block: true): set block(fill: none, inset: 0pt)
    #text(size: 6.8pt, raw("[2026-11-18 14:17:28]   centralized scp | 5120MB | strong | n4_k8_30_rep1 → 20.176993 MB/s (256.8s)
[2026-11-18 14:21:56]   centralized scp | 5120MB | strong | n4_k8_30_rep2 → 19.567891 MB/s (264.7s)
[2026-11-18 14:26:18]   centralized scp | 5120MB | strong | n4_k8_30_rep3 → 20.014534 MB/s (259.0s)
[2026-11-18 14:33:08]   decentralized scp | 5120MB | strong | n4_k8_30_rep1 → 2887.567727 MB/s (5.2s)
[2026-11-18 14:33:14]   decentralized scp | 5120MB | strong | n4_k8_30_rep2 → 2767.835877 MB/s (4.9s)
[2026-11-18 14:33:22]   decentralized scp | 5120MB | strong | n4_k8_30_rep3 → 2692.203102 MB/s (5.5s)
[2026-11-18 18:52:20] Complete: 341 runs, 0 errors
", block: true, lang: "text"))
  ],
  kind: "appendix-image",
  supplement: [Figure],
  numbering: n => "E.3." + str(n),
  caption: [Six four-node, eight-thread 5 GB runs at 30% duplication, three replicates per engine, and the completion line of the core run set, 341 of that campaign's 396 runs],
) <fig-e-3-2>
