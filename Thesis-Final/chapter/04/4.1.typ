#set heading(depth: 2, numbering: "1.")

== Research Methodology <4.1>

#par(first-line-indent: 3em)[The study followed a design-science methodology @hevner2004. A problem is identified and motivated, objectives derived from it, an artefact designed and built, and that artefact evaluated against the objectives under controlled conditions. The approach is prescriptive: its output is a working framework together with measured evidence about when the framework helps and when it does not. Five stages structure the work, from problem identification and requirements analysis through framework design, implementation and prototyping, and experimental evaluation, to synthesis, validation and documentation. @research-methodology maps the stages to the chapters that report them.]

#figure(
    image("figures/research-methodology.svg", width: 100%),
    caption: [Research methodology and the chapters in which each stage is reported],
  ) <research-methodology>

#par(first-line-indent: 3em)[The design-and-test cycle at its centre is iterative: the first engine was built, measured, found communication-bound, and replaced by a second that changed only the distribution pattern. Evaluation is also instrumented, not observational, since every run records time in hashing, index access and communication separately. That lets the analysis attribute a change in throughput to a component of the pipeline instead of to the framework as a whole @zhai2023.]

#include "4.1/4.1.1.typ"
#include "4.1/4.1.2.typ"
#include "4.1/4.1.3.typ"
#include "4.1/4.1.4.typ"
#include "4.1/4.1.5.typ"
