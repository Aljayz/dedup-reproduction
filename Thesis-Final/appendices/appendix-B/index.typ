= APPENDIX B: RAW EXPERIMENTAL DATA <appendix-b>
\
#import "../../config/common.typ": datatable, sizetable

#par(first-line-indent: 3em)[This appendix reproduces the aggregated tables from which @6.0 is written. Every measured value is a mean over three replicates, computed by the aggregation script retained with the manuscript from the per-run `result.json` files; no figure in this thesis was transcribed by hand. The same script writes the ledger—`thesis-data/runs.csv`, one row for each of the 2,460 runs, carrying its configuration, chunk counts, deduplication ratio, and hashing, index, communication, and total times—which is distributed with the manuscript alongside those files and is the authoritative source for any recomputation @pritchard2025.]

#par(first-line-indent: 3em)[Tables are numbered by the section that introduces them—Table B.4.1 is the first table of Section B.4—and grouped by measurement family, not by chapter section, so that a reader verifying a specific claim can find the family from which it was drawn. Each measurement table reports the mean over three replicates with its standard deviation and, where the column is not a fixed structure of the design, the coefficient of variation of the replicates; the census, ratio, and working-set tables carry no replicate spread, because the quantity is fixed by the input, not observed. Speedups are normalised to each engine's own sequential mean. All experiments used the four-node testbed of @4.2, fixed 8 KB chunking, and SHA-256.]

#par(first-line-indent: 3em)[One family is reported here at a resolution the body does not carry. The per-cell throughput grids for 100 MB, 500 MB, 1 GB, and 3 GB report both engines across the full grid of node and thread counts, which @6.7 summarises only at its four reference configurations. The equivalent grid at 5 GB is already given at this resolution in @tab-6-4 and @tab-6-5 and is therefore not repeated here. The per-cell dispersion grids behind the five measurement families of @6.0 are collected in the last section of this appendix, so that every coefficient of variation quoted in that chapter can be traced to a cell.]

=== B.1 Campaign Coverage
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[The census of runs executed per dataset size is printed once, as @tab-6-1, and is not repeated here. The reduced counts at 3 GB and 5 GB follow from the weak-scaling coverage limit stated in @1.5 and are exclusions by design.]

=== B.2 Sequential Baselines
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-seq reports the sequential implementations, one process and one thread, which define the denominator for every speedup in @6.0. The coefficient of variation column is reported because the centralized build's 5 GB cells are the most dispersed measurements in the campaign.]

#figure(
  datatable("sequential-baseline.csv", 8),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.2." + str(n),
  caption: [Sequential baselines by size, duplication level, and engine],
) <tbl-b-seq>

=== B.3 MPI-Only Family
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-mpi reports the MPI-only family at 5 GB: one thread per rank, two to four nodes.]

#figure(
  datatable("mpi-only-baseline.csv", 8),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.3." + str(n),
  caption: [MPI-only family at 5 GB, mean over three replicates with SD and CV],
) <tbl-b-mpi>

=== B.4 Throughput Grids at 100 MB, 500 MB, 1 GB, and 3 GB
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-strong-100mb, @tbl-b-strong-500mb, @tbl-b-strong-1gb, and @tbl-b-strong-3gb report throughput in megabytes per second for both engines across the full node and thread grid at the four smaller dataset sizes. Rows are paired by duplication level, engine, and node count, and the final column gives the largest coefficient of variation among the four thread counts of that row. These grids are the evidence behind @6.7, which reports both engines at $K = 1, 4, 8$ at each size together with the derived ratios; the 5 GB grid is @tab-6-4 and @tab-6-5.]

#figure(
  datatable("strong-100mb.csv", 8, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.4." + str(n),
  caption: [Throughput at 100 MB by duplication level, engine, node, and thread count],
) <tbl-b-strong-100mb>

#figure(
  datatable("strong-500mb.csv", 8, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.4." + str(n),
  caption: [Throughput at 500 MB by duplication level, engine, node, and thread count],
) <tbl-b-strong-500mb>

#figure(
  datatable("strong-1gb.csv", 8, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.4." + str(n),
  caption: [Throughput at 1 GB by duplication level, engine, node, and thread count],
) <tbl-b-strong-1gb>

#figure(
  datatable("strong-3gb.csv", 8, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.4." + str(n),
  caption: [Throughput at 3 GB by duplication level, engine, node, and thread count],
) <tbl-b-strong-3gb>

=== B.5 Speedup and Communication Share at 5 GB
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-speedup reports speedup relative to each engine's own sequential mean and @tbl-b-comm the communication share of wall-clock time. The engine-to-engine ratio table is printed once, as @tab-6-6, and is not repeated here. The speedup table is the one that must be read with @3.3.2 in mind: each column is normalised to its own engine's baseline, not to a shared one, and both engines are printed over the same $K = 1, 4, 8$ grid. The absolute columns of @tab-6-6 show $K = 1$ for both engines; the $K = 4$ and $K = 8$ absolute cells are in the strong-scaling tables—5 GB in @tab-6-4 and @tab-6-5, the four smaller sizes in @tbl-b-strong-100mb to @tbl-b-strong-3gb—and each ratio column there is the quotient of the two same-$K$ cells.]

#figure(
  datatable("speedup-5gb.csv", 9, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.5." + str(n),
  caption: [Speedup at 5 GB against each engine's own sequential mean; Cent. = centralized, Dec. = decentralized],
) <tbl-b-speedup>

#figure(
  datatable("comm-5gb.csv", 9, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.5." + str(n),
  caption: [Communication share of wall-clock time at 5 GB, mean ± SD; Cent. = centralized, Dec. = decentralized],
) <tbl-b-comm>

#pagebreak()
=== B.6 Dataset-Size Sensitivity
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-size reports both engines over the same $K = 1, 4, 8$ grid at all five dataset sizes; the upper panel gives throughput, and the lower panel the decentralized sequential denominator, the $K = 1$ speedup, the matched-$K = 8$ engine ratio, and the row CV.]

#figure(
  sizetable("size-sensitivity.csv"),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.6." + str(n),
  caption: [Effect of dataset size at four nodes: throughput (upper) and derived ratios (lower)],
) <tbl-b-size>

#pagebreak()
=== B.7 Weak Scaling
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-weak reports the weak-scaling family. Rows are absent where the coverage limit excludes a configuration; they are not missing measurements, and every printed row is the mean of three replicates, so what is missing at 3 GB and 5 GB is node counts rather than repetitions (@6.8).]

#figure(
  datatable("weak-scaling.csv", 9, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.7." + str(n),
  caption: [Weak-scaling throughput and efficiency by size and node count],
) <tbl-b-weak>

=== B.8 Deduplication Ratio and Index Working Set
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-dedup reports the measured deduplication ratio, which is identical for both engines at every cell and is therefore reported once. @tbl-b-workingset reports the per-rank index working set, the quantity that explains the cache behaviour discussed in @6.9.]

#figure(
  datatable("dedup-ratio.csv", 6),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.8." + str(n),
  caption: [Deduplication ratio by size, duplication level, and node count],
) <tbl-b-dedup>

#figure(
  datatable("working-set.csv", 7),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.8." + str(n),
  caption: [Index working set per rank and its share of L3 cache],
) <tbl-b-workingset>

#pagebreak()
=== B.9 Per-Cell Dispersion
#counter(figure.where(kind: "appendix-table")).update(0)

#par(first-line-indent: 3em)[@tbl-b-cv-centralized through @tbl-b-cv-weak give the coefficient of variation of every cell in the five measurement families of @6.0, at the same node and thread resolution as the tables they accompany. They are collected here so that the dispersion behind each mean in that chapter can be checked without interrupting its argument; a cell with a single replicate would print as n-limited, and no cell in this campaign needs that.]

#figure(
  datatable("centralized-strong-5gb-cv.csv", 6, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.9." + str(n),
  caption: [Per-cell coefficient of variation for the centralized 5 GB grid (%)],
) <tbl-b-cv-centralized>

#figure(
  datatable("decentralized-strong-5gb-cv.csv", 6, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.9." + str(n),
  caption: [Per-cell coefficient of variation for the decentralized 5 GB grid (%)],
) <tbl-b-cv-decentralized>

#figure(
  datatable("engine-ratio-5gb-cv.csv", 7, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.9." + str(n),
  caption: [Per-cell coefficient of variation for the 5 GB engine comparison (%)],
) <tbl-b-cv-ratio>

#figure(
  datatable("size-sensitivity-cv.csv", 10, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.9." + str(n),
  caption: [Per-cell coefficient of variation for the dataset-size grid (%)],
) <tbl-b-cv-size>

#figure(
  datatable("weak-scaling-cv.csv", 6, size: 8pt, inset: 2pt),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "B.9." + str(n),
  caption: [Per-cell coefficient of variation for the weak-scaling grid; a single-replicate cell would read n-limited (%)],
) <tbl-b-cv-weak>
