# AUDIT_LEDGER

State anchor for the context-safe manuscript audit. Read this file first every turn;
append new metrics to the registry and tick completed queue items. Thesis files,
`references.yml`, `.dot` sources and data scripts are never edited by the audit.
Only this file and `AUDIT_REPORT.md` change.

**Appendix mapping (applied 2026-11-30).** This record was written against the six-appendix tree: A Definitions, B Tabulated results, C Calendar of Events, D Resource Person, E Curriculum Vitae, F Test matrices. The manuscript now carries five appendices and 197 pages: **A** Definition of Terms (pp. 142–146), **B** Raw Experimental Data (pp. 147–156), **C** Calendar of Events (pp. 157–158), **D** Reproduction Method (pp. 159–179), **E** Experimental Matrix, Statistics, and Testbed Record (pp. 180–183); the body ends at p. 129 and the references run pp. 130–141. Old F is now **E** (E.1 formula and matrix, E.2 Welch tests, E.3 testbed record); the Resource Person page moved to the front matter (`Title-to-Abstract/resource-person.typ`); the CV moved to `separate-documents/curriculum-vitae/`; the Reproduction Method appendix is new. Statements below carry the current letters and folios, with the old letter named where the sentence records audit-time history.


- **Manuscript:** *A Hybrid Pthreads-MPI Framework for Optimizing Data Deduplication in a Cloud Storage System*
- **Author:** Albert Jay B. Rosique, Department of Computing Science, Mindanao State University Main Campus
- **Entry:** `Hybrid-Pthreads-MPI-Framework-for-Optimizing-Data-Deduplication-in-a-Cloud-Storage-System.typ`
- **Audit started:** 2026-11-28
- **Last batch completed:** Batch 19 — **queue complete (19/19)**
- **Findings applied:** 2026-11-28 — 23 of 28 applied, 1 fixed during the audit, 3 cleared on re-check, 1 open (abstract length). See `AUDIT_REPORT.md` → Resolution.

## Audit queue

- [x] B1 — `Title-to-Abstract/title-page.typ`, `Title-to-Abstract/dedication.typ`
- [x] B2 — `Title-to-Abstract/acknowledgements.typ`, `Title-to-Abstract/abstract.typ`
- [x] B3 — `table-of-contents/index.typ`, `config/*.typ` (format, common, figure-format, table-format, layout) — 1 MINOR; `show page` repair applied
- [x] B4 — Chapter 1: `1.1`–`1.6`, `index.typ` — 1 MAJOR (objective count)
- [x] B5 — Chapter 2 part 1: `2.1.1`–`2.1.6` — clean
- [x] B6 — Chapter 2 part 2: `2.2.1`–`2.2.5`, `2.3`, `2.4`, `index.typ` — 1 MINOR (label name)
- [x] B7 — Chapter 3: `3.1`–`3.5`, `index.typ` — 2 MAJOR (rank-0, RAM), 1 MINOR
- [x] B8 — Chapter 4 part 1: `4.1`, `4.1.1`–`4.1.5` — clean
- [x] B9 — Chapter 4 part 2: `4.2`, `4.2.1`–`4.2.6`, `4.3`, `index.typ` — 1 MAJOR (CV scope)
- [x] B10 — Chapter 5 part 1: `5.0`–`5.3` — 1 MINOR (MiB labelled MB)
- [x] B11 — Chapter 5 part 2: `5.4`–`5.6`, `index.typ` — clean
- [x] B12 — Chapter 6 part 1: `6.1`–`6.4` — clean
- [x] B13 — Chapter 6 part 2: `6.5`–`6.8` — 2 MAJOR (ratio minima in 6.6)
- [x] B14 — Chapter 6 part 3: `6.9`–`6.11`, `index.typ` — clean
- [x] B15 — Chapter 7: `7.0`–`7.2`, `index.typ` — 2 MINOR
- [x] B16 — `references.yml` + `thesis-data/reference-verification.csv` — clean (0 unknown, 0 uncited)
- [x] B17 — Appendix A, B — clean
- [x] B18 — Appendix C (Calendar), Appendix D (Resource Person; now front matter) — 1 open decision (date chain)
- [x] B19 — Appendix E (CV; now `separate-documents/`), Appendix F (test matrices; now Appendix E) — 1 MAJOR (341 vs 396 runs), 3 MINOR

## Master Fact & Metric Registry

### Entry, build, toolchain
- Typst 0.15.1 (PDF `Creator`), Liberation Serif, A4, margins L 3.81 cm / R,T,B 2.54 cm.
- Entry build: **0 errors, 0 warnings, 197 pages** (168 at audit time, two pages shorter again; the five Chapter 6 per-cell CV tables added on 2026-11-29 account for the difference.)
- Front matter: title i (numbering suppressed, TOC prints "i"), dedication ii, acknowledgment iii–iv, abstract v, TOC vi–ix, LoT x, LoF xi, LoE xii.
- Body folios restart at 1; body ends p. 129; references 130–141; A 142–146, B 147–156, C 157–158, D 159–179, E 180–183 (at audit time: body ends 126, references 127–136, A 137, B 141, C 149, D 151, E 152, F 153–156).
- PDF metadata: title empty in `pdfinfo`; author/description/keywords set in `config/layout.typ`; `date: datetime.today()` makes the metadata date build-dependent.
- Title string is duplicated: `config/format.typ:73` (printed) and `config/layout.typ:2` (metadata).
- `references.typ` exists and is 67 bytes; not imported by the entry file.

### Designs and naming rule
- Two designs share hashing stage, digest function, 8 KB chunk, dataset generator.
- **Centralized** (`MPI_Scatterv`): rank 0 reads and scatters raw chunk slices; whole dataset moves (~5,120 MB at 5 GB).
- **Decentralized** (`MPI_Gatherv`): each rank reads its own pre-partitioned stream from local NVMe; digests only (~7.3–13.4 MB at 5 GB).
- Prose must say only *centralized* / *decentralized*; internal identifiers `2.3.0` and `4.1.0` are a prose-leak defect.

### Testbed (Chapter 3 ground truth)
- 4 identical nodes: Intel Core i7-10510U (4C/8T, 1.8 GHz, 8 MB L3), 15 GB RAM, Samsung PM991a NVMe 119 GB, 802.11ac Wi-Fi 5 (~200 Mbps, ~25 MB/s payload), OpenMPI over TCP.

### Campaign matrix
- `N ∈ {1,2,3,4}`, `K ∈ {1,2,4,8}`, duplication 30% (low) / 70% (high), sizes 100 MB, 500 MB, 1 GB, 3 GB, 5 GB, 3 replicates → **2,460 runs**, **1,230 engine pairs**.
- Weak-scaling coverage: 100 MB, 500 MB, 1 GB at N = 1–4; 3 GB at N = 1–2; 5 GB at N = 1 only.

### Key 5 GB anchors (3-replicate means, 70% duplication)
| Case | Centralized | Decentralized | Note |
|---|---|---|---|
| Sequential | 271.3 MB/s | 392.6 MB/s | baseline |
| N=4, K=1 | 27.7 MB/s | 1,291.5 MB/s | 3.29x, 82% efficiency |
| N=4, K=4 | 28.2 MB/s | 3,259.6 MB/s | |
| N=4, K=8 | 28.4 MB/s | 3,638.3 MB/s | centralized 0.10x, decentralized 9.27x |
| N=1, K=4 | centralized 2.4x faster than decentralized | | |

### Abstract claims (as printed, page v)
- 2,460 runs → 1,230 paired comparisons.
- 5 GB, decentralized, against its own sequential mean: 3.04× at K=1 (30% dup) and 3.29× (70% dup); 9.27× at K=8 (70% dup; 7.39× at 30%).
- Cross-engine ratio on identical data: 20.9–21.9× at N=2 K=1; 128.2–139.7× at N=4 K=8.
- Store class named (MinIO, Ceph, Amazon S3) with an explicit no-measured-backend disclaimer; failure-free execution assumed; fixed-size chunking.
- Abstract length 419 words, 9 keywords.

### Bibliography
- `references.yml`: **81** entries (`^[A-Za-z].*:$` count).
- `thesis-data/reference-verification.csv`: 65 `verified`, 3 `verified-no-doi`, 13 `verified-publisher`.
- Distinct citation keys in `.typ` prose: **79** → 2 candidate uncited entries (verify in B16).
- 52 entries dated 2022–2026; 49 peer-reviewed (to re-verify in B16).

### Inventory (verified 2026-11-28)
- 78 `.typ` files; 66 unique `<label>`s; 155 `@`-reference uses; 54 `#figure`; 0 literal `#table` (tables are built through `config/table-format.typ`).
- 17 CSVs in `thesis-data/tables/`; 8 charts in `chapter/06/figures/`; 14 `.dot` sources; 1 figure each in appendices/F, chapters 1, 3, 4; 10 SVGs in `chapter/05/figures/`.
- `#lorem`, `TODO`, `FIXME`, `XXX`: 0 occurrences in `.typ` files.

### Pending items (status corrected against the files, not the prompt)
- Dedication: **live** (17 lines, `= DEDICATION`), not commented out.
- Acknowledgment: **live** (8 first-person paragraphs, bold names), not a `#lorem` stub.
- Appendix E.3 (old F.3): three photographic plates (cluster, node, run in progress) — genuinely open; audit in B19 as documented-pending vs unlabelled gap.

## Batch log
| Batch | Date | Files | CRIT | MAJOR | MINOR |
|---|---|---|---|---|---|
| B1 | 2026-11-28 | title-page.typ, dedication.typ | 0 | 2 | 6 |
| B2 | 2026-11-28 | acknowledgements.typ, abstract.typ | 0 | 2 | 2 |
| B3 | 2026-11-28 | toc/index.typ, config/*.typ | 0 | 0 | 1 |
| B4 | 2026-11-28 | chapter/01/* | 0 | 1 | 0 |
| B5 | 2026-11-28 | chapter/02/2.1.* | 0 | 0 | 0 |
| B6 | 2026-11-28 | chapter/02/2.2.*, 2.3, 2.4 | 0 | 0 | 1 |
| B7 | 2026-11-28 | chapter/03/* | 0 | 2 | 1 |
| B8 | 2026-11-28 | chapter/04/4.1.* | 0 | 2 | 1 |
| B9 | 2026-11-28 | chapter/04/4.2.*, 4.3 | 0 | 0 | 0 |
| B10 | 2026-11-28 | chapter/05/5.0–5.3 | 0 | 0 | 1 |
| B11 | 2026-11-28 | chapter/05/5.4–5.6 | 0 | 0 | 0 |
| B12 | 2026-11-28 | chapter/06/6.1–6.4 | 0 | 0 | 0 |
| B13 | 2026-11-28 | chapter/06/6.5–6.8 | 0 | 2 | 0 |
| B14 | 2026-11-28 | chapter/06/6.9–6.11 | 0 | 0 | 0 |
| B15 | 2026-11-28 | chapter/07/* | 0 | 0 | 2 |
| B16 | 2026-11-28 | references.yml, verification csv | 0 | 0 | 0 |
| B17 | 2026-11-28 | appendix A, B | 0 | 0 | 0 |
| B18 | 2026-11-28 | appendix C, D (now C, front matter) | 0 | 0 | 0 |
| B19 | 2026-11-28 | appendix E, F (now `separate-documents/`, E) | 0 | 1 | 3 |

Severity totals (open): 0 CRITICAL, 11 MAJOR, 17 MINOR. 1 MINOR fixed (B1-8 `show page`).

## Watch items for later batches
- Stale-campaign scan (`175\.9`, `655,360`, `655360`, `N = 9`, `dual-orchestrator`) matched four files. Inspection of the 5 GB arithmetic in `chapter/05/5.5.typ:38` shows the `655,360` there is a legitimate chunk count (5 GB ÷ 8 KB = 655,360 chunks, `m = 655,360 / 65,536 = 10` passes), not the retired "seeks" figure. All four matches are `655,360`, the 5 GB chunk count (2.1.2 pairs it with 12,800 chunks at 100 MB; 4.2.5, 5.4 and 5.5 use it in the same arithmetic), so it is a reused correct constant rather than a retired "seeks" figure. Re-confirm the surrounding arithmetic in B5, B9, B10, B11, since a surviving Phase A–E measurement outside Chapter 6 would be a MAJOR claim-integrity finding.
- `AUDIT.md` (187 lines) is already committed at the repo root from the Chapter 6 rebuild; it is not this ledger and must not be overwritten. Keep `AUDIT_REPORT.md` as the audit of record and cite `AUDIT.md` only as prior work.
- Abstract currently 419 words / 9 keywords; department cap unverified (logged B2-MINOR).
- Compliance matrix lives outside the PDF (`transcribed/compliance_matrix.typ`); the acknowledgment promises it (logged B2-MINOR).
- Rebuild premise check (2026-11-28): `references.yml` 81 entries with 52 dated 2022–2026; Chapter 6 has 11 numbered sections plus index; Appendix E (then F) exists; 14 `.dot` sources. The older "57 references / 6 recent / delete Appendix C" plan no longer describes this tree.

## Decisions settled (2026-11-28)

**D1 — date chain. Settled: option (a).** Defense `20 June 2026` (App. C), degree `July 2026` (App. E at the time; the CV is now `separate-documents/curriculum-vitae/`), revised manuscript `27 November 2026`, title page `November 2026`. Appendix C now says: "The degree recorded in the accompanying curriculum vitae was conferred in July 2026, before this revision: the rework was carried out after graduation at the panel's request, and phases 6 to 11 record it." No date was changed.

**D2 — rank 0 in the centralized engine. Settled from the ledger: rank 0 hashes.** No engine source ships in this repository (`glob **/*.{c,cpp,h,hpp,cc}` → 0 files), so the question was decided from the run records rather than the code. `data/fair_benchmarks_5gb/v2.3.0_scp/strong/5120MB/n1_k4_70_rep1/result.json` records `mpi_ranks: 1`, `hash_seconds: 3.557263`, `total_chunks: 655360` and 1,059.9 MB/s: with a single rank, a reserved orchestrator would leave no process to hash. The centralized engine therefore hashes on rank 0, and `3.1.4` and `4.3.2` were corrected; `4.2.4` ("rank 0 performs both orchestration and its share of work") was already right.

## Repairs applied

1. `config/layout.typ`: removed the unsupported `show page` block (0 warnings afterwards).
2. Institution named `Mindanao State University — Main Campus` on the title page and in both acknowledgment paragraphs.
3. Title defined once in `config/common.typ` and imported by `config/format.typ` and `config/layout.typ`.
4. Abstract: duplication-conditioned speedup ranges; ordering scoped to two or more nodes; reversal scoped to a single node with four or more threads; keyword `MPI Collectives`.
5. `1.4`: six objectives.
6. Rank 0: `3.1.4` and `4.3.2` corrected, Appendix A rank definition updated.
7. Memory: 16 GB installed / 15 GiB visible in `3.4.3`, `4.2.1`, `4.2.5` and Appendix A.
8. CV ceiling: 9.6% scoped to the 5 GB strong-scaling grid, 24.3% at 1 GB, in `4.2.5` and `4.3.4`.
9. Appendix C: one sentence on the post-graduation revision.
10. Appendix E (old F): core-run-set scoping of the 341-run line, unit-convention sentence in `4.2.5`, digest-payload explanation, `twenty-` range, `tbl-e-3-1` label.
11. `7.1`: universal claim scoped to two or more nodes.
12. `2.3`: label renamed `tab-2-3`.
13. `3.1.2`: thread-count ceiling corrected to 42.2–55.3% at eight threads.
14. Dead `config/table-format.typ` deleted with its commented import block.

Three findings were cleared on re-check and deliberately not applied: `6.6`'s 13.8 and 20.3 (recomputed 13.78 and 20.28 for the cells named) and `7.1`'s `0.6–6.4%` (correct at four threads; `6.5`'s wider range covers four and eight).

## Layout pass (2026-11-28)

Changed pages were rendered to PNG and inspected as images (physical pages 1–5, 17, 36, 41–44, 51, 61, 65–67, 72–73, 111–112, 130–131, 147, 159–160, and the Appendix E pages (then F)). Repairs made at source: `2.3.typ` reference no longer prints "Table Table 2.3.1" and its table is unjustified and unhyphenated; `3.4.typ` comma; `4.2.1.typ` dangling participle split with a semicolon; `appendices/appendix-E/index.typ` missing `\` after the appendix heading and `block(breakable: false)` around the E.1 matrix so its Total row is not stranded; `config/format.typ` gives figure captions `leading: 0.65em` so wrapped captions no longer read as two paragraphs. Final PDF: 268 pages (168 then), 0 warnings, 0 words outside the text block, no orphaned headings.
