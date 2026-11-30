#set heading(depth: 2, numbering: "1.")

== Experimental Setup and Cluster Configuration <4.2>

#par(first-line-indent: 3em)[The evaluation ran on a dedicated four-node cluster, assembled to reproduce the structural properties of a cloud storage deployment: multiple commodity nodes, a shared interconnect, local storage per node, and data striped across nodes. Four nodes also keep the testbed small enough to characterise completely. The subsections that follow specify the hardware, the interconnect and its measured capacity, the software stack, the MPI and threading configuration, the data layout, and why the testbed is a valid instrument for the question.]

#include "4.2/4.2.1.typ"
#include "4.2/4.2.2.typ"
#include "4.2/4.2.3.typ"
#include "4.2/4.2.4.typ"
#include "4.2/4.2.5.typ"
#include "4.2/4.2.6.typ"
