= APPENDIX C: CALENDAR OF EVENTS <appendix-c>
\
#par(first-line-indent: 3em)[This appendix records the schedule on which the study was carried out, from the drafting of the conceptual framework in November 2025 to the completion of the revised manuscript targeted for December 2026. Each phase carries the work it covered, the period it ran in, and the artifact it left behind (@tbl-c-calendar), so the calendar can be checked against the manuscript.]

#par(first-line-indent: 3em)[Two spans are fixed by records: the re-experiment of 18--20 November 2026, whose 2,460 ledger timestamps all fall inside that window, and the writing that followed it, up to the submission of this manuscript on 27 November 2026. The defense dates and the remaining periods are the author's own record, stated at month level because the phases overlap in practice.]

#counter(figure.where(kind: "appendix-table")).update(0)

#[
  // Keep every row whole: a phase split across a page break reads as two phases.
  #show table.cell: set block(breakable: false)
  // Cells are short; justifying them opens rivers between the words.
  #set par(justify: false)

  #figure(
  text(size: 8.5pt, table(
    columns: (auto, 1.45fr, auto, 1.05fr),
    align: (left, left, center, left),
    stroke: 0.5pt,
    inset: 3pt,
    table.header([*Phase*], [*Activities*], [*Period*], [*Output*]),
    [1], [Conceptual framework drafted: the chunking--hashing--index--recipe pipeline, the two tiers of parallelism, and the reconciliation step that combines what each node has found; literature survey begun], [November--December 2025], [Conceptual framework (Figure~1.1.1)],
    [2], [Title proposal defended before the panel; comments incorporated into the objectives and the scope], [Mid-December 2025], [Approved proposal],
    [3], [Experiment: four-node testbed assembled, dependencies installed, both engines implemented and built, simulation harness written, datasets generated, and the initial campaign run], [January--April 2026], [Engine builds; testbed; initial campaign],
    [4], [Measurement data analysed and documented; methodology and results written up for the defense], [May--first half of June 2026], [Analysis; defense manuscript],
    [5], [Final thesis defense. The panel questioned the fairness of the engine comparison], [20 June 2026], [Panel comments],
    [6], [Revision: measurement design reworked for byte-identical partitions and per-engine speedup normalisation; superseded 5 GB campaign archived on 1 September 2026; node and thread matrix re-specified (@3.4.4)], [July--September 2026], [Revised design; fair-benchmark datasets],
    [7], [Implementation hardening: defects exposed by the revised matrix fixed, fault-tolerance and recovery paths corrected, both engines stabilised for a complete four-node re-run], [October--November 2026], [Hardened engines; stable four-node builds],
    [8], [Re-experiment: sequential, MPI-only, hybrid, strong-scaling, and weak-scaling families, both engines, three replicates per cell], [November 2026], [2,460 runs; `thesis-data/runs.csv`],
    [9], [Fair campaign aggregated and analysed; Chapter 6 rebuilt on it; Appendices B and E assembled], [November 2026], [Chapters 6--7; Appendices B, D and E],
    [10], [Revised manuscript finalised: formatting, Crossref reference checks, figures and diagrams regenerated from source], [27 November 2026], [This manuscript],
    [11], [Completion of the revision and final submission], [Target: December 2026], [Final manuscript],
  )),
  kind: "appendix-table",
  supplement: [Table],
  numbering: n => "C.1." + str(n),
    caption: [Calendar of events, November 2025 to December 2026],
  ) <tbl-c-calendar>
]

#par(first-line-indent: 3em)[The phases overlap in time even though the calendar presents them in order. The framework drafted in phase 1 was not fixed until the theory chapter was written. The measurement design was rebuilt in phase 6 because the comparison reported in phase 4 had given the two engines neither the same bytes nor the same denominator, the objection the panel raised at the defense in phase 5. The degree recorded in the accompanying curriculum vitae was conferred in July 2026, before this revision: the rework was carried out after graduation at the panel's request, and phases 6 to 11 record it. The engines were then hardened in phase 7. Defects were fixed and fault-tolerance and recovery paths corrected, so that the re-run could complete. Only the campaign of phase 8 is measured, not recalled: 2,460 runs over the forty-one hours between the first and last ledger timestamps.]
