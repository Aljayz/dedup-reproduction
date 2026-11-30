#set heading(depth: 3)

=== Hardware and Cluster Configuration <4.2.1>

#par(first-line-indent: 3em)[Four identical compute nodes made up the testbed, each configured as follows:]
#list(indent: 3em)[*Processor:* Intel Core i7-10510U, four physical cores and eight logical threads, 1.8 GHz base frequency with turbo boost to 4.9 GHz, 8 MB L3 cache shared across cores.]
#list(indent: 3em)[*Memory:* 16 GB DDR4-3200 in a single SO-DIMM slot, of which 15 GiB is visible to the operating system (#link(<tbl-e-3-1>)[Appendix E.3]); it operates at 2667 MT/s in single-channel mode, a configuration that limits memory bandwidth relative to a dual-channel arrangement and therefore favours index-resident workloads, which is relevant to the cache analysis of @6.9.]
#list(indent: 3em)[*Storage:* 128 GB M.2 2280 PCIe NVMe SSD (Samsung PM991a) per node, used to hold each node's data partition for the duration of a run.]
#list(indent: 3em)[*Network interface:* Qualcomm Atheros QCA6174, 802.11ac (Wi-Fi 5), connected to a dedicated 5 GHz access point on an isolated subnet.]

#par(first-line-indent: 3em)[Homogeneity matters here: no configuration confounds architecture with hardware variation. The gap between four physical cores and eight logical threads is used deliberately. $K = 4$ saturates the physical cores, and $K = 8$ tests oversubscription, which the literature identifies as a common source of degradation in hybrid codes, since two logical threads share one set of execution units @utrera2026. Where $K = 8$ fails to improve on $K = 4$, the cause is architectural.]
