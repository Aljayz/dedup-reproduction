#set page(numbering: "1")
#heading("CHAPTER 2")<2.0>

#counter(heading).update(2)
#set heading(depth: 2, numbering: "1.")

== Review on Related Fundamental Concepts <2.1>
#par(first-line-indent: 3em)[The conceptual and empirical basis of the study is set out here. Deduplication's principles and economics come first, followed by the two computational bottlenecks that motivate parallelisation: cryptographic fingerprinting and fingerprint-index lookup. The parallel programming models that address them are then reviewed, separately and as hybrids, with particular attention to collective-communication behaviour, since that behaviour decides whether a hybrid design scales. Distributed deduplication architectures follow, so that the present framework can be located among existing system designs. The chapter ends with a taxonomy of deduplication techniques and a statement of the gap this study fills. Sources from 2022 to 2026 are given priority throughout; older work is retained where it defines a concept, introduces a system that remains a reference point, or reports measurements that have not been superseded.]

#include "2.1.1.typ"
#include "2.1.2.typ"
#include "2.1.3.typ"
#include "2.1.4.typ"
#include "2.1.5.typ"
#include "2.1.6.typ"

== Taxonomy and Techniques of Data Deduplication <2.2>
#par(first-line-indent: 3em)[Four interacting dimensions separate deduplication systems: the granularity at which redundancy is detected, the point in the write path where it is removed, the locus of the fingerprint index, and the algorithm that divides the stream into units. Each choice moves cost between computation, memory and communication, and each therefore constrains the parallel architecture that can be built around it @feng2022.]

#include "2.2.1.typ"
#include "2.2.2.typ"
#include "2.2.3.typ"
#include "2.2.4.typ"
#include "2.2.5.typ"

#include "2.3.typ"
#include "2.4.typ"
