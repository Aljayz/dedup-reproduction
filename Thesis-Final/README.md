# Hybrid Pthreads-MPI Framework for Data Deduplication in Distributed Storage

> **Bachelor's Thesis** — Mindanao State University, Department of Computing Science  
> **Author:** Albert Jay B. Rosique  
> **Adviser:** Prof. Janice F. Wade, MSCS | **Co-Adviser:** Prof. Llewelyn A. Elcana, MSCS (CAR)

---

## About

This thesis investigates the performance of hybrid Pthreads-MPI parallelism for data deduplication in a distributed storage system. Two engine designs were built from the same hashing stage, digest function, 8 KB chunk size and dataset generator, and differ only in how data reaches a compute node:

| Design | Architecture | How data reaches a rank | What crosses the network |
|--------|--------------|-------------------------|--------------------------|
| Centralized | Orchestrator rank, `MPI_Scatterv` | Rank 0 reads the dataset and scatters raw chunk slices | The whole dataset, 5,120 MB at 5 GB |
| Decentralized | Data-parallel, `MPI_Gatherv` | Each rank reads its own pre-partitioned stream from local NVMe | Digests only, 7.3–13.4 MB at 5 GB |

The thesis refers to the two engines only as the centralized and decentralized designs. For reproduction, the builds behind those labels are engine version 2.3.0 (centralized) and engine version 4.1.0 (decentralized); those identifiers survive only in the engine column of the raw run ledger and in the build scripts, never as a label in the thesis.

Both engines were measured on byte-identical partitions at five dataset sizes, two duplication levels, one to four nodes, one to eight threads per node and three replicates per cell: 2,460 runs forming 1,230 engine pairs (820 replicated engine-cells).

---

## Key Results

All values are means over three replicates at 5 GB; speedup is normalised to each engine's own sequential mean at the same size and duplication level (271.3 MB/s for the centralized engine, 392.6 MB/s for the decentralized engine, at 70% duplication), because the two sequential binaries differ by 39–45% on identical bytes.

| Metric | Centralized | Decentralized |
|--------|-------------|---------------|
| N=1, K=1 throughput | 348.5 MB/s | 386.8 MB/s |
| N=4, K=1 throughput | 27.7 MB/s | 1,291.5 MB/s |
| N=4, K=4 throughput | 28.2 MB/s | 3,259.6 MB/s |
| N=4, K=8 throughput | 28.4 MB/s | **3,638.3 MB/s** |
| Communication share at N≥2 | 94.4–98.7% | 12.9–22.7% at N=4, K=1 |
| Speedup at N=4, K=1 | 0.10× | **3.29×** (82% efficiency) |
| Speedup at N=4, K=8 | 0.10× | **9.27×** |
| Decentralized ÷ centralized, N=4, K=1 | — | 46.7–57.0× |
| Decentralized ÷ centralized, N=4, K=8 | — | up to 139.7× |

Key findings:
- **Distribution pattern dominates node count**: the centralized engine collapses to the interconnect's payload rate (20–40 MB/s against a measured 25 MB/s link) the moment a second node joins, and stays there at every thread count.
- **The decentralized design scales without threading**: 1.85×, 2.60× and 3.30× at two, three and four nodes at one thread per node (92%, 87%, 83% node efficiency).
- **A single node reverses the ordering**: at one node and four threads the centralized engine is 2.4× faster, because it decouples the read from the hashing loop.
- **The ceiling is the digest exchange**: at four nodes and four threads it accounts for 42–51% of runtime, and a fourth node adds under 1% over the third.
- **The mechanism is communication volume**: 5,120 MB against 7.3–13.4 MB, a factor of 380–700.

---

## Experimental Setup

### Hardware
| Component | Specification |
|-----------|--------------|
| Nodes | 4 × identical |
| CPU | Intel Core i7-10510U (4C/8T, 1.8 GHz, 8 MB L3) |
| RAM | 15 GB per node |
| Storage | Samsung PM991a NVMe SSD, 119 GB per node |
| Network | 802.11ac Wi-Fi 5, isolated wireless subnet (~200 Mbps, 25 MB/s payload) |
| MPI | OpenMPI over TCP |

### Experimental Matrix
| Parameter | Values |
|-----------|--------|
| Nodes (N) | 1, 2, 3, 4 |
| Threads per node (K) | 1, 2, 4, 8 |
| Duplication levels | 30% (low), 70% (high) |
| Dataset sizes | 100 MB, 500 MB, 1 GB, 3 GB, 5 GB |
| Replicates | 3 per configuration |
| Engines | Centralized (`MPI_Scatterv`) and decentralized (`MPI_Gatherv`) |
| Total completed runs | 2,460 (1,230 paired cells) |

### Data Pipeline
- **Ledger**: `../data/` — the 2,460 run records; the only source for every number in Chapter 6
- **Aggregation**: `scripts/build_dataset.py` → `thesis-data/runs.csv` and the 22 aggregated tables in `thesis-data/tables/` (17 mean ± SD grids, plus a per-cell coefficient-of-variation companion for each of the five Chapter 6 grids; those five companions are printed as tables B.9.1–B.9.5 in Appendix B.9)
- **Figures**: `scripts/build_figures.py` → the 8 Chapter 6 data charts (matplotlib 3.11.2 from the project-local venv, pinned in `scripts/requirements.txt`); `scripts/build_diagrams.py` (Graphviz `.dot` → SVG)
- **One command**: `python3 Thesis-Final/scripts/build_all.py` creates or reuses `<repository root>/.tools/venv` from `scripts/requirements.txt`, runs both data scripts, checks that every table and chart the manuscript includes was written by that run, scans the artifacts for retired campaign text, prints the plan's anchor values with each disagreement flagged, and compares every hand-typed data figure in the abstract, §1.3, Chapter 6 and §7.1 with `thesis-data/tables/` — 278 figures, each either a table cell, a registered derivation or a named scenario constant; one that fits none of the three fails the run. It also checks the front matter against the body and the ledger: the title page's degree, researcher and adviser strings must match the PDF metadata, the CV, the acknowledgements and the resource-person table; the abstract's description of the campaign (five sizes, 100 MB to 5 GB, four nodes, one to eight threads, three replicates, two duplication levels, 2,460 runs, 1,230 pairs) is re-derived from `runs.csv`; and the abstract's printed folio is read from the compiled document with `typst eval` and must be the page the compliance matrix cites (p. v). A last group keeps Appendix A.3 from breaking silently: it counts the labelled equations in the chapters and requires the notation rows to name every one and no other, then compiles the thesis privately and checks from the PDF that the header and all rows set on a single page (Typst drops, rather than clips, rows that overflow the non-breakable block), that the equation numbers the table prints are the numbers the body prints, that each section's index restarts at 1, that the List of Equations agrees with the body in both number and page, that no reference names a number no equation prints, and that no word on that page falls outside the page box. `typst`, `pdftotext` and `dot` therefore all need to be on `PATH`. `--clean` deletes the generated CSVs, `runs.csv` and the Chapter 6 charts first; `--strict-anchors` makes an anchor disagreement a non-zero exit.
- **References**: `references.yml`, generated by `scripts/build_references.py` (hand-fixed seminal works plus 2022–2026 works whose fields are taken from the Crossref record for their DOI), and re-checked entry by entry by `scripts/verify_references.py`, which writes `thesis-data/reference-verification.csv` — the audit trail with the DOI, the matched record and the status for all 81 entries

### Reference verification

`python3 scripts/verify_references.py` resolves the DOI declared in an entry through Crossref; failing that it searches Crossref, restricts the search to the publication year, checks a book's ISBN in Open Library, and finally fetches the publisher's own programme page for venues that issue no DOI (USENIX, whose proceedings carry none). Each row records the evidence URL, the matched title/year/venue and a status:

| Status | Count | Meaning |
|--------|-------|---------|
| `verified` | 65 | DOI resolved in Crossref; title and year agree |
| `verified-no-doi` | 3 | book with no registered DOI; ISBN checked in Open Library |
| `verified-publisher` | 13 | venue issues no DOI; title found on the publisher page |

The printed list keeps the American Physical Society style used throughout the manuscript. Stock APS prints no DOI for a journal article, so `config/aps-doi.csl` is that style with one clause added — the DOI after the page range, its label bound to the value so a break cannot orphan `doi:`. All 65 Crossref-verified works carry one. The other sixteen have none to print (eleven USENIX papers, two web resources and three monographs), so they keep their venue, URL or imprint fields. Setting the same entries with stock APS gives a bibliography identical apart from those DOIs, so nothing else is restyled.

Composition of the 81 entries: **52 are published 2022–2026 (64.2%), 49 of them peer-reviewed (60.5%)**. The nine non-peer-reviewed sources that remain are deliberate: six monographs (`amdahl`-era treatises and the two 2022/2023 deduplication and performance-analysis books), one NIST special publication, the iperf3 measurement-tool page (tool provenance for the link characterisation) and MinIO's own documentation, which the plan permits as the object-store reference. No vendor blog posts remain. Every entry is cited at least once and every citation key resolves.

---

## Repository Structure

```
├── Hybrid-Pthreads-MPI-...-System.typ   # Main thesis file
├── chapter/                             # Chapters 1-7
│   ├── 01/                              # Introduction
│   ├── 02/                              # Review of Related Literature
│   ├── 03/                              # Theoretical Framework
│   ├── 04/                              # Methodology
│   ├── 05/                              # Architectural Design
│   ├── 06/                              # Results and Discussion
│   │   └── figures/                     # Matplotlib charts (PNG)
│   └── 07/                              # Summary, Conclusions, Recommendations
├── appendices/
│   ├── appendix-A/                      # Definition of Terms
│   ├── appendix-B/                      # Raw Experimental Data (aggregated tables)
│   ├── appendix-C/                      # Calendar of Events
│   ├── appendix-D/                      # Reproduction Method
│   └── appendix-E/                      # Test matrix and formula, Welch tests, testbed photographs
├── separate-documents/                  # Curriculum vitae, submitted as its own document
├── Title-to-Abstract/                   # Title page, dedication, acknowledgements, abstract, resource person
├── config/                              # Typst layout, format and shared helpers
├── scripts/                             # Dataset, figure, diagram and reference build scripts; build_all.py is the one entry point; requirements.txt pins the venv
├── thesis-data/                         # runs.csv and the aggregated tables used by the text
├── references.yml                       # Bibliography (YAML)
└── out.pdf                              # Build output
```

The reproduction package that Appendix D.11 points to sits at the repository root, outside this
directory: `reproduction/` holds the cluster scripts, both engine sources and their Makefile, the
benchmark harness with its interactive front end, the optional store compose files, the analysis
scripts and the campaign ledger `runs.csv`, with a README that maps each directory to the appendix
section that explains it.

---

## Architecture Diagrams

Every diagram is authored as Graphviz source in `chapter/<n>/diagrams/*.dot` and rendered to `chapter/<n>/figures/*.svg` by `python3 scripts/build_diagrams.py`. Edit the `.dot` file and re-run the script; do not edit the SVG by hand. No image-generation tool is used anywhere in the figure pipeline: the 13 diagrams below and the 8 Chapter 6 charts in `scripts/build_figures.py` are the whole of it.

| Figure | `.dot` source | Content |
|--------|---------------|---------|
| 1.1.1 | `chapter/01/conceptual-framework` | Conceptual framework: streaming chunking, hashing, index lookup, recipe |
| 3.1.1 | `chapter/03/theoretical-framework` | Four pillars → framework → metrics → hypotheses |
| 4.1.1 | `chapter/04/research-methodology` | Five-phase research methodology |
| 5.1.1 | `chapter/05/centralized` | Centralized orchestrator (hub-and-spoke, single scatter) |
| 5.2.1 | `chapter/05/centralized-sub-arch` | Intra-node Pthreads sub-architecture, centralized engine |
| 5.3.1 | `chapter/05/decentralized` | Decentralized data-parallel (symmetric peers, local NVMe) |
| 5.4.1 | `chapter/05/decentralized-sub-arch` | Intra-node Pthreads sub-architecture, decentralized engine |
| 5.5.1 | `chapter/05/centralized-chunk-lifecycle` | Chunk lifecycle, centralized engine |
| 5.5.2 | `chapter/05/inter-node-comm-centralized` | Inter-node communication protocol, centralized engine |
| 5.5.3 | `chapter/05/centralized-global-assembly` | Global recipe assembly, centralized engine |
| 5.6.1 | `chapter/05/decentralized-chunk-lifecycle` | Chunk lifecycle, decentralized engine |
| 5.6.2 | `chapter/05/inter-node-comm-decentralized` | Inter-node communication protocol, decentralized engine |
| 5.6.3 | `chapter/05/decentralized-global-assembly` | Global recipe assembly, decentralized engine |

Figure widths are set at the `.typ` level, not in the `.dot`: a diagram wider than the 394 pt text block is capped at `width: 100%` (which shrinks its 10 pt labels to 8.0–9.6 pt, still legible in print), and every narrower diagram is placed at its native size so its labels print at the 10 pt they are drawn at. Growing a diagram therefore means checking that scale factor, not just re-running `dot`.

Color scheme: Blue = MPI, Green = Pthreads/local I/O, Orange = compute, Gray = storage, Red = bottleneck.

---

## Compilation

Requires Typst 0.14.2 or newer (built and verified here with 0.15.1). Graphviz is needed only to re-render the diagrams.

```bash
# From this directory
typst compile Hybrid-Pthreads-MPI-Framework-for-Optimizing-Data-Deduplication-in-a-Cloud-Storage-System.typ out.pdf

# From the repository root — identical output, the build no longer depends on --root
typst compile --root . Thesis-Final/Hybrid-Pthreads-MPI-Framework-for-Optimizing-Data-Deduplication-in-a-Cloud-Storage-System.typ out.pdf
```

Start preview (`typst watch`, or an editor's Typst preview) on the main `.typ` file, not on a chapter file: the bibliography and the cross-file labels live in the main file, so a chapter compiled on its own reports unresolved citations.

**Current status**: zero errors and zero warnings. 197 pages. Section and subsection headings take their spacing from `block` properties (above and below), not forced line breaks: a break placed before a heading can be laid out at the bottom of the previous page, which made the Table of Contents report the previous page for every heading that started a page (7.2 and about a dozen other sections). With block spacing there are no such breaks, 7.1 and 7.2 use the same spacing as every other section, and the chapter rows of the Table of Contents now carry their page numbers as well. Page numbering runs unbroken from the abstract to the last appendix, including the bibliography, whose pages print their numbers so the Table of Contents entry can be found. Every entry in the Table of Contents — seven chapters, five appendices, every section and subsection heading, and the lists of tables, figures and equations — was checked programmatically against the printed page number of the page its heading appears on; there are no mismatches. Every table in Chapter 6 and Appendix B is emitted by `scripts/build_dataset.py` from `data/`, every Chapter 6 chart by `scripts/build_figures.py`, and every diagram by `scripts/build_diagrams.py`. `python3 Thesis-Final/scripts/build_all.py --clean` is the one command that rebuilds the 22 tables, the 8 data charts and the 14 Graphviz diagrams from the ledger and the authored `.dot` sources, verifies all 44 against the manuscript's includes, and reports the plan's anchor values; two consecutive clean runs produce identical `sha256` sums. The n-limited rule is encoded rather than assumed: a cell with fewer than three replicates would print its mean with `n = k` and `n-limited` in place of SD and CV, and no cell in this campaign needs it because every cell holds its three runs. Every row of `weak-scaling.csv` instead states its node coverage, because the coverage limit is node breadth, not replication: the 5 GB family has one node and the 3 GB family two. `build_all.py` checks this against the raw `data/*/result.json` files rather than against `runs.csv`: it requires replicates 1–3 in every cell and recomputes the weak coverage (100 MB, 500 MB and 1 GB at N = 1–4; 3 GB at N = 1–2; 5 GB at N = 1).
The five appendices, with the printed page range each occupies (as the Table of Contents and the PDF give them):

- **Appendix A — Definition of Terms** (pp. 142–146): abbreviations, defined terms, and the notation used in the tables.
- **Appendix B — Raw Experimental Data** (pp. 147–156): campaign coverage, sequential baselines, the MPI-only family, the throughput grids by dataset size, speedup and communication share at 5 GB, dataset-size sensitivity, weak scaling, deduplication ratio and index working set, and per-cell dispersion.
- **Appendix C — Calendar of Events** (pp. 157–158): the schedule from the conceptual framework in November 2025 to the manuscript in December 2026, phase by phase with periods and outputs (Table C.1.1), including the 18–20 November 2026 re-experiment.
- **Appendix D — Reproduction Method** (pp. 159–179): scope and artefact inventory, node and network rebuild, toolchain and engine builds, object-store and dataset staging, campaign execution, ledger verification, acceptance criteria, effort and risks, the commands and dependency tables, and the source package in D.11.
- **Appendix E — Experimental Matrix, Statistics, and Testbed Record** (pp. 180–183): the test-case formula, the executed matrix (Table E.1.1), the exploratory Welch tests (Table E.2.1), and the system report, layout figure, and console record.

**Font**: Liberation Serif (metric-compatible with Times New Roman).

**Front matter and Appendix E.3**: both are complete as built. `Title-to-Abstract/index.typ` includes `dedication.typ`, `acknowledgements.typ` and, per the adviser, the resource-person page that was formerly an appendix; Appendix E.3 documents the testbed with the system report, the layout figure and the console record; no photographic plate is reserved. The curriculum vitae is formatted but kept outside the thesis build, in `separate-documents/curriculum-vitae/`.

---

## Citation

```bibtex
@bachelorsthesis{rosique2025hybrid,
  title     = {A Hybrid Pthreads-MPI Framework for Optimizing Data
               Deduplication in a Cloud Storage System},
  author    = {Rosique, Albert Jay B.},
  year      = {2026},
  school    = {Mindanao State University}
}
```

---

## Contact

**Albert Jay B. Rosique**  
Email: rosique.ab288@s.msumain.edu.ph  
Address: Kalilintad, Brgy. Rapasun, MSU, Marawi City, Philippines
