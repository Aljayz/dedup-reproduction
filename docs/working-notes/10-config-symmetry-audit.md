# Configuration-symmetry audit (manuscript-wide)

> **Appendix letters in this note are historical.** They follow the tree as it stood when the note was written
> (C architecture evaluation / Resource Person, D CV, E/F variants). The manuscript now carries seven appendices
> at pp. 142-181 and is 194 pages (body to p. 129, references pp. 130-141): **A** Definition of Terms 142-146,
> **B** Aggregated Experimental Data 147-151, **D** Reproduction Method 152-173, **E** Per-Cell Dispersion
> 174-175, **F** Experimental Matrix, Statistics, and Testbed Record 176-179, **G** Resource Person 180,
> **H** Curriculum Vitae 181.

Scope: every place a cross-engine comparison or an engine-specific K grid appears in
the built thesis. Convention: a cross-engine throughput ratio is the quotient of two
cells at the same stated K; speedup is per engine against that engine's own sequential
mean. A single-engine K grid is allowed only when the claim is explicitly about that
engine and its K is stated, or when a caption/text explains why the other engine's
K cells collapse.

Verification is executable, not asserted: `scripts/build_all.py` runs
`ratio_check()` and `anchor_check()` on every build. The final clean run reports
61 same-K ratio claims and 0 anchor disagreements.

## Inventory

| Location | What is printed | Status |
|---|---|---|
| Abstract | 20.9–21.9 (N2, K1) and 128.2–139.7 (N4, K8), 5 GB; 3.04×/9.27× are per-engine speedups | symmetric, K stated |
| Sec. 1.5 | matrix coverage only; no engine-specific cell | not applicable |
| Sec. 1.6 | no numeric engine comparison | not applicable |
| Sec. 4.2.5 / MinIO clauses | object-store class; no measured store and no throughput attributed | not applicable |
| Sec. 5.3, Sec. 5.5 | payload-volume ratio 5,120 MB vs 7.3–13.4 MB (380–700×) | excluded: volume ratio, not a cell ratio; no K applies |
| Sec. 5.4 | decentralized K=1/4/8 thread scaling (1.16×, 2.52×, 1.12×) | single-engine by design, K stated |
| Sec. 5.5 | same-K communication shares: centralized K1 94.4–97.8% vs decentralized K1 4.9–22.7% | symmetric |
| Sec. 5.6 | architecture comparison, no numeric cell ratio | not applicable |
| Sec. 6.1 | coverage/validity; 39–45% sequential-binary gap (K1) | symmetric |
| Sec. 6.2 | sequential baselines for both engines; 39–45% gap | symmetric |
| Sec. 6.3 | MPI-only both engines at K1; ratio 47 at N4 | symmetric |
| Sec. 6.4 | centralized full N×K grid; 2.2× single-node factor at K4 for both | symmetric; Figure 6.4b compression justified in text |
| Sec. 6.5 | decentralized full N×K grid; central K4 comparison at same K | symmetric |
| Sec. 6.6 | absolute K1 cells for both; ratios K1/K4/K8; prose 20.9–21.9 (N2 K1), 29.4–41.2 (N3 K1), 46.7–57.0 (N4 K1), 136.1/115.5 (K4), 139.7/128.2 (K8), 27.0–139.5 (N4 K4 all sizes), 13.8 (MPI-only N2 K1) | symmetric; table note points to K4/K8 absolute cells; Figure 6.6 caption states central K1 compression |
| Sec. 6.7 | both engines K1/K4/K8 at all sizes; sequential denominator; matched-K8 gain; CV over six cells | symmetric |
| Sec. 6.8 | weak scaling both engines at one thread per rank | symmetric |
| Sec. 6.9 | dedup ratio and index working set; engine-independent | not applicable |
| Sec. 6.10 | scaling/bottleneck comparison; 380–700× is payload volume | no cross-engine cell ratio |
| Sec. 6.11 | limitations; no ratio | not applicable |
| Sec. 7.1 | explicit K for each claim: 20.9–21.9 (N2 K1), 46.7–57.0 (N4 K1), 139.7 (K8), 2.4× (N1 K4), 42.1–51.3% (N4 K4), 20–36 MB/s (5 GB, N3–4) | symmetric |
| Sec. 7.2 | decentralized 3.29×/9.27× and centralized 0.10×, all at one thread | symmetric |
| Appendix B.1–B.4 | coverage and strong grids; both engines full K grid | symmetric |
| Appendix B.5 | speedup and communication tables now both engines K1/K4/K8; ratio table absolute K1 both plus ratios K1/K4/K8 | symmetric / noted |
| Appendix B.6 | duplicate of the two-panel size table | symmetric |
| Appendix B.7 | weak scaling both engines at K1 | symmetric |
| Appendix B.8 | dedup/index, engine-independent | not applicable |
| Appendix D, E | no data tables or engine grids | not applicable |
| Appendix F | Welch test at N4K4 for both engines | symmetric |
| Captions | Tables 6.4/6.5 full grids; Table 6.6 ratio note; Table 6.7 two-panel; Figure 6.4b explained in text; Figure 6.6 central K1 justified; Figure 6.7 central K4 justified | symmetric / justified |

## Ratio verification

`ratio_check()` in `scripts/build_all.py` verifies:

- 24 ratios in `engine-ratio-5gb.csv` (8 rows × K1/K4/K8), each recomputed as
  decentralized K / centralized K;
- 10 Gain K8 cells in `size-sensitivity.csv`, each decentralized K8 / centralized K8;
- 27 prose/abstract claims, each tied to the exact printed token and the same-K cells:
  abstract 20.9–21.9 and 128.2–139.7; the 39–45% sequential-binary gap (3 files);
  Sec. 6.3 ratio 47; Sec. 6.5 2.2; Sec. 6.6 1.1, 2.4×, 1.8×, 2.2×, 1.7×, 20.9–21.9,
  29.4–41.2, 46.7–57.0, 136.1, 115.5, 139.7, 128.2, 27.0–139.5, 13.8;
  Sec. 6.7 26.2× and 48.5×; Sec. 7.1 46.7 to 57.0, 139.7, 2.4×, 20.9–21.9, 46.7–57.0.

Final run: `ratio check: 61 printed cross-engine ratios are same-K quotients`.

## Anchor corrections

The five former warnings were stale plan figures, not manuscript claims:

| Claim | Old expectation | Printed / data-scoped | Reason |
|---|---|---|---|
| decentralized N4K1 speedup, sizes ≥500 MB | 3.04–3.29× | 2.74–3.29× | 500 MB is in scope and gives 2.74×; 3.04–3.29× is 5 GB only |
| efficiency, sizes ≥500 MB | 76–82% | 68.4–82.2% | same scope; 5 GB is 76.1–82.2% |
| N4K4 engine ratio, all sizes | 28–136× | 27.0–139.5× | 28–136× was the 5 GB band projected onto all sizes; 5 GB is 115.5–136.1× |
| centralized throughput, N≥2 | 20–36 MB/s | 13.8–46.0 MB/s (all sizes); 19.9–36.1 (5 GB, N3–4) | 20–36 describes 5 GB N3–4; all-size family includes 100 MB |
| centralized communication, N≥2 | 95–99% | 90.9–98.7% (all sizes); 94.4–98.7% (5 GB) | 95–99 was a rounded 5 GB figure; 100 MB reaches 90.9% |

The checker now carries both scopes and a comment explaining the plan summary's
rounding. No measured value was changed.

## Additional sweep fixes

- Abstract: exact matched-K ends and the 5 GB qualifier; per-engine speedups stated as
  3.04×/9.27×.
- Sec. 5.5: communication comparison changed from centralized-all-K vs decentralized-K1 to
  same-K (K1 both).
- Sec. 6.5: single-node 2.2× factor now states both engines at K4.
- Sec. 6.7: the stale 49× was double-rounded from the 48.5× cell; text now prints the exact table values 26.2× and 48.5×.
- Sec. 7.1: 5 GB qualifiers added to the 19.9–40.4, 94.4–98.7, 20–36 and ratio ranges.
- Sec. 7.2: centralized 0.10× stated at one thread.
