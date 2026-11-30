=== Timing <2.2.2>

#par(first-line-indent: 3em)[Timing separates _inline_ deduplication, which runs before the write is acknowledged, from _post-process_ deduplication, which runs after the data has been written and rewrites it later in reduced form @feng2022. Inline bounds storage consumption at every moment but puts the deduplication work inside the client-visible write latency. Post-process takes that cost off the write path but stores data transiently that will later be discarded, so it needs spare capacity proportional to the expected reduction @oh2018.]

#par(first-line-indent: 3em)[A third position grew with encrypted and similarity-based reduction. Deduplication moves to a background stage that performs near-duplicate detection and delta compression, because those operations cost too much to sit inline @huang2024 @li2025rewrite. Timing decides which resource is contended. Inline deduplication contends for CPU and index bandwidth on the ingest path, which is the resource this study's framework parallelises. Post-process and background deduplication contend for storage bandwidth, and both fall outside the present evaluation.]

#par(first-line-indent: 3em)[Only the inline case is evaluated here, because that is where parallelising hashing and index lookup moves the metric a client cares about, the rate at which data can be ingested.]
