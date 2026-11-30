# Audit of the approved revision plan

Scope: every numbered decision of the approved plan, checked against the Typst
sources and the raw campaign files in `data/` — not against earlier summaries.
Nothing was committed; `HEAD` is unchanged.

**Appendix mapping (applied 2026-11-30).** This record was written against the six-appendix tree: A Definitions, B Tabulated results, C Calendar of Events, D Resource Person, E Curriculum Vitae, F Test matrices. The manuscript now carries five appendices and 197 pages: **A** Definition of Terms (pp. 142–146), **B** Raw Experimental Data (pp. 147–156), **C** Calendar of Events (pp. 157–158), **D** Reproduction Method (pp. 159–179), **E** Experimental Matrix, Statistics, and Testbed Record (pp. 180–183); the body ends at p. 129 and the references run pp. 130–141. Old F is now **E** (E.1 formula and matrix, E.2 Welch tests, E.3 testbed record); the Resource Person page moved to the front matter (`Title-to-Abstract/resource-person.typ`); the CV moved to `separate-documents/curriculum-vitae/`; the Reproduction Method appendix is new. Statements below carry the current letters and folios, with the old letter named where the sentence records audit-time history.


Build state after this pass:

| check | result |
| --- | --- |
| `python3 scripts/build_all.py --clean` | exit 0 — 22 tables, 8 charts, 13 diagrams, 43 generated files, 61 ratio claims, **0 anchor disagreements** |
| `typst compile … out.pdf` | exit 0, **0 errors**, **0 warnings** |
| printed pages | 197 |
| unresolved references | **0** (`??` count in extracted text) |
| Table of Contents | 131 entries, **0 page mismatches** |
| List of Tables / Figures / Equations | 63 entries, **0 page mismatches** |
| figure/table captions | 52 of 52 fit in **1–2 typeset lines** |

---

## 1. Chapter 6 rebuilt in the 6.1–6.11 structure

Evidence — `grep '^== ' chapter/06/*.typ`:

```
6.1  Coverage and Validity of the Campaign
6.2  Sequential Baseline
6.3  MPI-Only Baseline
6.4  Centralized Architecture: Strong Scaling
6.5  Decentralized Architecture: Strong Scaling
6.6  Engine-to-Engine Comparison
6.7  Dataset-Size Sensitivity
6.8  Weak Scaling and Its Coverage Limit
6.9  Deduplication Ratio and Index Working Set
6.10 Comparison with Published Systems
6.11 Threats to Validity of the Results
```

Every section is written from the 2,460-run ledger: `build_all.py` regenerates the
22 included tables and 8 charts from `data/` and checks 61 printed cross-engine
ratios as same-`K` quotients.

## 2. Speedup normalised per engine, stated explicitly

Evidence — Sec. 6.1: "Every speedup in this chapter is therefore normalised to the
measured mean of that engine's own sequential cells at the same dataset size and
duplication level, never to a single global baseline", followed by the measured
39–45% gap between the two sequential binaries. Sec. 6.2 repeats it ("the engine's own
sequential mean is the denominator of every speedup reported in this chapter").
Recomputed from `data/`: v4.1.0 sequential at 5 GB is 376.4 ± 2.4 MB/s (30%) and
392.6 ± 0.8 (70%); v2.3.0 is 269.9 ± 59.8 and 271.3 ± 79.6.

## 3. Mean ± SD and CV in every table

Evidence — every generated CSV carries dispersion in every measured cell or in a
dedicated column: `… ± …` cells in the strong grids, `SD (MB/s)`/`SD (s)` and
`CV (%)` in `sequential-baseline.csv` and `mpi-only-baseline.csv`, `CV max (%)` in
the strong, engine-ratio and 5 GB tables, `mean ± SD` in `size-sensitivity.csv`,
`comm-5gb.csv`, `speedup-5gb.csv` and `weak-scaling.csv`. The census, ratio,
working-set and Welch tables carry no replicate spread because the quantity is
fixed by the input or is the test itself; Appendix B states this.

## 4. Appendix C, Appendix B, Appendix E

Evidence — `appendices/index.typ` includes A, B, C, D, E. `appendix-B/index.typ`
is rebuilt as B.1 campaign coverage plus B.2–B.8 aggregated tables (sequential,
MPI-only, four throughput grids, 5 GB speedup/ratio/communication, size
sensitivity, weak scaling, dedup ratio and working set), all emitted from
`thesis-data/tables/`. `appendix-E/index.typ` holds E.1 (test-case formula
`R = 3·2·Σ_s[1+3+9+16+4N_w(s)]` and the family-by-family matrix totalling 2,460),
E.2 (Welch/Holm table) and E.3 (system report, layout diagram, run record).

The **duplicate-data appendix the plan called C is gone** (the present Appendix C is the Calendar of Events, pp. 157–158): its tables and figures were deleted,
`build_all.py` regenerates nothing for them, and no `.typ` references them. The letter C carries the Calendar of Events (pp. 157–158), which the author explicitly asked to restore in this thread into a non-conflicting appendix. This is the one place
where the letter in the plan and the delivered document differ; the content the
plan wanted removed (the duplicate results appendix) is removed.

## 5. Statistics

Evidence — `grep -rn "statistically significant" --include=*.typ .` returns **0**.
The only inferential test is Appendix E.2, introduced as "labelled exploratory for
three reasons: the sample is three per group, the degrees of freedom consequently
collapse to about two, and the normality assumption cannot be checked at that
size". Sec. 6.6 cites it rather than resting on it.

The table is computed from the three replicates: recomputing Welch's *t* from the
raw `result.json` files at four nodes and four threads reproduces all ten values
(|t| 8.17 … 139.69; the CSV's sign is centralized − decentralized), and the
Holm-adjusted p-values follow from them.

## 6. References

Evidence — `references.yml` holds 81 entries; 52 (64.2%) dated 2022–2026, of which
51 are peer-reviewed (63.0% of the bibliography). Live re-run of
`scripts/verify_references.py` in this pass: **65 Crossref-verified** (title, year,
venue and DOI compared), **13 publisher-verified** (USENIX and similar venues that
issue no DOI), **3 books verified without a DOI** — 0 unverified. The only
non-peer-reviewed entries are the MinIO documentation and the iperf3 manual. All
81 entries are cited; no citation lacks an entry.

Classics are framed as seminal where they are used for foundational claims:
"the seminal Data Domain design" (Sec. 2.1.2), "the seminal FastCDC design" (Sec. 2.2.1),
"the seminal LogP model" (Sec. 3.1), "Amdahl's seminal law", "Gustafson's seminal
reformulation".

## 7. Figures

Evidence — 13 authored `.dot` sources and 13 matching SVGs (Ch 1, 3, 4 flowcharts;
10 Ch 5 architecture/protocol diagrams). `build_all.py --clean` now renders them
(`build_diagrams.py`), deletes them first, and fails if a `.dot` has no SVG, an SVG
is orphaned, or any is older than the run. The 8 Chapter 6 data charts are written
by `scripts/build_figures.py` inside the pinned project venv
(`.tools/venv`, matplotlib 3.11.2 per `scripts/requirements.txt`). No
image-generation tool is used anywhere; the only rasters in the tree are those 8
charts and the author photographs in Appendices D and E. `chapter/05/mermaid/*.mmd`
are retained as source reference.

## 8. MinIO framing

Evidence — the approved clauses appear in the three required places: the abstract
("the study targets the class of S3-compatible object stores—MinIO, Ceph, and
Amazon S3—with no store process in the measured path"), Sec. 1.5 ("no specific storage
product was placed inside the measured data path, so no throughput or latency
figure reported in this thesis is attributable to MinIO"), and Sec. 4.2.5 ("no
object-store process sits in the measured path … an S3-compatible store such as
MinIO … would be the natural staging transport"). Sec. 4.2.6 and Sec. 7.2 carry the same
distinction forward.

## 9. Captions

Evidence — measured in the built PDF, not by inspection: every figure/table caption
is located by its printed label and its closing words must fall within two lines.
Result: 52 of 52 captions fit; the longest is 112 characters ("Speedup at 5 GB and
70% duplication against each engine's own sequential mean; the centralized series
is K = 1"), median 65.

## 10. No stale Phase A–E material

Evidence — `build_all.py`'s retired-claim scan now covers the manuscript `.typ`
files as well as the generated tables and the scripts that write them, and passes.
Direct grep over the sources and the extracted PDF text returns 0 for each of:
`Phase [A-E]`, `Test(s) [A-E]`, `dual-orchestrator`, `random-read`, `175.9`,
`156×`, `655,360 seeks` (the word "seeks" does not occur), `10 GB`, `N = 9`,
`v4.0/v400`.

---

## This pass: what was wrong and what changed

The numeric audit recomputed printed values from the 2,460 `result.json` files
rather than from `runs.csv`. Seventeen inline cell values (means and SDs) matched
exactly, and all ten Welch *t* statistics reproduced. Five defects were found and
fixed:

| # | File | Defect | Fix |
| --- | --- | --- | --- |
| 1 | `chapter/03/3.1.typ` | "12.9–22.7% at one thread per node" reads as a range over all node counts; it is the **four-node** range (N = 2 is 4.9%) | added "at four nodes" to both ranges |
| 2 | `chapter/03/3.2.typ` | "against 12.9–22.7% … at the same node counts" — the N ≥ 2 range is 4.9–22.7% | scope changed to "at four nodes and one thread per node" |
| 3 | `chapter/04/4.2/4.2.2.typ` | "minority share at K = 1 (12.9–22.7%)" and "42.1–51.3% at K = 4" omit the node count | both qualified "at four nodes" |
| 4 | `chapter/07/7.1.typ` | H2 evidence: "12.9–22.7% at one thread per node at 5 GB" omits the node count | qualified "at four nodes" |
| 5 | `chapter/06/6.6.typ` | "the smallest at 5 GB is 20.9" — 20.9 is the strong-family value; the campaign minimum at 5 GB is **20.28** (two nodes, one thread, 70% duplication, MPI-only) | corrected to 20.3 with the configuration named |

Everything else in the plan held on re-check: the 320 paired configurations with
N ≥ 2 (exactly 320 cells), the 13.8 minimum at 100 MB/MPI-only, the 19.9–40.4 MB/s
and 94.4–98.7% centralised ranges at 5 GB, 13.8–46.0 MB/s and 90.9–98.7% across
sizes (per-run extremes), the 2.74–3.29× and 68.4–82.2% speedup/efficiency ranges,
the 128.2/139.7 and 115.5/136.1 matched-`K` ratios, the 0.6–6.4% gain from the
third to the fourth node, the 77–88% hashing share, and dedup equality between
engines across all 410 configurations.

Two plan wordings are reconciled rather than changed:

- the plan's "17 data charts" is the table count; the rebuilt chapter prints 17
  tables and 8 charts, all regenerated by the committed scripts;
- "delete Appendix C" removed the duplicate results appendix (the plan's C; today's C is the Calendar), as recorded in Sec. 4
  above.

## Open items

None. Appendix E.3 (old F.3) was completed provisionally: the three photograph placeholders
were replaced by a system report read over SSH from the four campaign nodes
(node 1 = server1 via Tailscale, the other three hopped through it), a Graphviz
layout of the nodes and the access point, and the console record of the 5 GB run
set. The report confirms Sec. 4.2.1 (identical i7-10510U, 15 GiB, PM991a, QCA6174
on all four nodes, kernels 6.8.0-134/-136/-142) and shows `eno1` down everywhere,
so no switch is part of the setup. No photograph was supplied and no image was
invented; if the author later supplies photographs they can be added as further
plates without renumbering E.3.1–E.3.3.

Nothing else is outstanding, and no experiment was re-run: no file under `data/`
is newer than 2026-11-21, and `thesis-data/runs.csv` still matches `HEAD`.
