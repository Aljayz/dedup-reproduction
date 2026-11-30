#!/usr/bin/env python3
"""Author and render every architecture / flow diagram as Graphviz source.

Each diagram is written as a human-editable ``.dot`` file next to the chapter it
belongs to, then rendered to SVG.  Replacing the previous hand-imported raster
flowcharts: these are textual, reviewable, deterministic, and vector-crisp.

    dot -V                      # graphviz must be on PATH
    python3 Thesis-Final/scripts/build_diagrams.py
"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
THESIS = os.path.join(ROOT, "Thesis-Final")

HEAD = """
  graph [fontname="DejaVu Sans", fontsize=10, bgcolor="white", pad="0.15",
         nodesep="0.30", ranksep="0.34", compound=true];
  node  [fontname="DejaVu Sans", fontsize=10, shape=box, style="rounded,filled",
         fillcolor="#ffffff", color="#333333", penwidth=1.0, margin="0.14,0.07"];
  edge  [fontname="DejaVu Sans", fontsize=9, color="#555555", penwidth=1.0,
         arrowsize=0.7];
"""

MPI = 'fillcolor="#dbe7f3", color="#2f5d8a"'
PTH = 'fillcolor="#e3f0e6", color="#3f7a52"'
STO = 'fillcolor="#eeeeee", color="#666666"'
BAD = 'fillcolor="#f7dede", color="#a24b4b"'
DEC = 'fillcolor="#fff6d9", color="#8a6d3b"'
CLU = 'fillcolor="#f4f6fa"; color="#b8c4d6"; style="rounded,dashed"'

# --------------------------------------------------------------------------
DIAGRAMS: dict[str, tuple[str, str]] = {}

DIAGRAMS["chapter/01/conceptual-framework"] = ("TB", f"""
digraph G {{
{HEAD}
  graph [ranksep="0.11", nodesep="0.26"];
  subgraph cluster_store {{
    label="S3-compatible object store (MinIO, Ceph, Amazon S3)\\nstripes ingested data across nodes";
    fontsize=9; fontcolor="#2f5d8a"; {CLU};
    stripe [label="Dataset already partitioned one stream per node", {STO}];
  }}

  src   [label="Input data stream", {STO}];
  part  [label="Partitioning\\n(one stream per node)", {MPI}];
  chunk [label="Fixed-size chunking\\n8 KB", {PTH}];
  hash  [label="SHA-256 hashing\\nK Pthreads per node", {PTH}];
  check [label="Duplicate check\\nagainst global index", shape=diamond, {DEC}];
  store [label="Store chunk and\\ninsert digest", {STO}];
  ref   [label="Increment reference\\ncounter", {STO}];
  recipe[label="Update file recipe", {STO}];
  glob  [label="Assemble global recipe\\n(MPI_Reduce ×2 + MPI_Gatherv)", {MPI}];
  out   [label="Deduplicated storage", {STO}];

  stripe -> src [style=dashed, color="#2f5d8a"];
  src -> part -> chunk -> hash -> check;
  check -> store [label="  no"];
  check -> ref   [label="  yes"];
  store -> recipe;
  ref   -> recipe;
  recipe -> glob -> out;
}}
""")

DIAGRAMS["chapter/03/theoretical-framework"] = ("TB", f"""
digraph G {{
{HEAD}
  graph [ranksep="0.20", nodesep="0.24"];
  p1 [label="Deduplication pipeline\\nchunking · hashing · index", {STO}];
  p2 [label="Parallel models\\nMPI collectives · Pthreads · LogP", {PTH}];
  p3 [label="Content-addressable storage\\nlocation-independent identity", {STO}];
  p4 [label="Two-tier hybridisation\\nMPI between nodes, Pthreads within a node", {MPI}];

  fw [label="Hybrid Pthreads-MPI\\ndeduplication framework", {BAD}, penwidth=1.6];
  met [label="Metrics\\nthroughput · speedup · efficiency", {STO}];
  hyp [label="Hypotheses\\nH1 threading · H2 scaling · H3 architecture", {DEC}];

  // stack the four pillars in one column so the figure stays narrow enough to
  // print at close to the size it is drawn at
  p1 -> p2 [style=invis];
  p2 -> p3 [style=invis];
  p3 -> p4 [style=invis];
  p1 -> fw; p2 -> fw; p3 -> fw; p4 -> fw;
  fw -> met -> hyp;
}}
""")

DIAGRAMS["chapter/04/research-methodology"] = ("TB", f"""
digraph G {{
{HEAD}
  graph [nodesep="0.18", ranksep="0.30"];
  p1 [label="Phase 1 — Problem identification\\nand requirements analysis", {STO}];
  p2 [label="Phase 2 — Framework design\\nand architecture", {STO}];
  p3 [label="Phase 3 — Implementation and\\nprototype development", {STO}];
  p4 [label="Phase 4 — Experimental evaluation\\nand performance analysis", {MPI}];
  p5 [label="Phase 5 — Synthesis, validation\\nand documentation", {STO}];

  s1 [label="Sec. 4.1.1", shape=plaintext, fontcolor="#666666"];
  s2 [label="Sec. 4.1.2", shape=plaintext, fontcolor="#666666"];
  s3 [label="Sec. 4.1.3", shape=plaintext, fontcolor="#666666"];
  s4 [label="Sec. 4.1.4, 4.2, 4.3", shape=plaintext, fontcolor="#666666"];
  s5 [label="Sec. 4.1.5, Ch. 6", shape=plaintext, fontcolor="#666666"];

  p1 -> p2 -> p3 -> p4 -> p5;
  p1 -> s1 [style=dotted, arrowhead=none];
  p2 -> s2 [style=dotted, arrowhead=none];
  p3 -> s3 [style=dotted, arrowhead=none];
  p4 -> s4 [style=dotted, arrowhead=none];
  p5 -> s5 [style=dotted, arrowhead=none];
}}
""")

DIAGRAMS["chapter/05/centralized"] = ("TB", f"""
digraph G {{
{HEAD}
  subgraph cluster_r0 {{
    label="Rank 0 — orchestrator node"; fontsize=9; {CLU}
    sto [label="S3-compatible store\\n(MinIO, Ceph, S3)\\nstaging, not measured", {STO}, style="rounded,dashed"];
    ds  [label="Reads entire dataset\\n(one stream)", {STO}];
    sc  [label="MPI_Scatter\\nraw 8 KB chunks", {BAD}];
    gc  [label="MPI_Gather\\nstep digests", {MPI}];
    dp  [label="DHT partitioner\\ndht_owner()", {MPI}];
    red [label="MPI_Reduce\\nunique counts", {MPI}];
    sto -> ds [style=dashed, color="#2f5d8a", label="  staged"];
    ds -> sc; sc -> gc; gc -> dp; dp -> red;
  }}

  subgraph cluster_w {{
    label="Ranks 1 … N-1 — workers"; fontsize=9; {CLU}
    rx  [label="Blocked in MPI_Scatter\\n(no compute)", {BAD}];
    hs  [label="K Pthreads\\nSHA-256 digest slots", {PTH}];
    gd  [label="MPI_Gather\\ndigests to rank 0", {MPI}];
    pd  [label="Receive DHT partition\\nbuild unordered_set", {STO}];
    rr  [label="MPI_Reduce\\nlocal unique count", {MPI}];
    rx -> hs; hs -> gd; gd -> pd; pd -> rr;
  }}

  sc -> rx [label="  O(N) serial distribution", color="#a24b4b", penwidth=1.6];
  gd -> gc;
  dp -> pd [label="  MPI_Scatterv"];
  rr -> red;
}}
""")

DIAGRAMS["chapter/05/centralized-sub-arch"] = ("TB", f"""
digraph G {{
{HEAD}
  in  [label="MPI_Scatter receive\\ninto contiguous buffer", {MPI}];
  par [label="Master thread splits buffer\\ninto K equal index ranges", {PTH}];
  t1  [label="Thread 1\\nSHA-256 → slot range 1", {PTH}];
  t2  [label="Thread 2\\nSHA-256 → slot range 2", {PTH}];
  tk  [label="Thread K\\nSHA-256 → slot range K", {PTH}];
  vec [label="Shared std::vector<Digest>\\ndisjoint slots, no locking", {STO}];
  bar [label="Join all threads", {PTH}];
  gth [label="MPI_Gather\\ndigests to rank 0", {MPI}];
  rec [label="Later: receive DHT partition\\nvia MPI_Scatterv", {MPI}];
  set [label="Build local unordered_set", {STO}];
  rep [label="MPI_Reduce\\nunique count", {MPI}];

  in -> par;
  par -> t1; par -> t2; par -> tk;
  t1 -> vec; t2 -> vec; tk -> vec;
  vec -> bar -> gth -> rec -> set -> rep;
}}
""")

DIAGRAMS["chapter/05/centralized-chunk-lifecycle"] = ("TB", f"""
digraph G {{
{HEAD}
  s1 [label="Stage 1 — rank 0 reads next batch", {STO}];
  s2 [label="Stage 2 — MPI_Scatter distributes batch", {BAD}];
  s3 [label="Stage 3 — each rank hashes its chunks", {PTH}];
  s4 [label="Stage 4 — MPI_Gather returns digests", {MPI}];
  s5 [label="Stage 5 — more batches?", shape=diamond, {DEC}];
  s6 [label="Stage 6 — DHT partition distribution", {MPI}];
  s7 [label="Stage 7 — global result assembly", {STO}];
  s1 -> s2 -> s3 -> s4 -> s5;
  s5 -> s1 [label="  yes"];
  s5 -> s6 [label="  no"];
  s6 -> s7;
}}
""")

DIAGRAMS["chapter/05/inter-node-comm-centralized"] = ("LR", f"""
digraph G {{
{HEAD}
  rank0 [label="Rank 0\\n(orchestrator)", {BAD}];
  ranki [label="Rank i\\n(worker)", {STO}];

  sc [label="MPI_Scatter\\n16 MB per step × 320", {MPI}];
  ga [label="MPI_Gather\\n64 KB per step × 320", {MPI}];
  bc [label="MPI_Bcast\\n4N bytes of counts", {MPI}];
  sv [label="MPI_Scatterv\\n6.9 MB of index", {MPI}];
  rd [label="MPI_Reduce\\n8 B per rank", {MPI}];

  rank0 -> sc -> ranki;
  ranki -> ga -> rank0;
  rank0 -> bc -> ranki;
  rank0 -> sv -> ranki;
  ranki -> rd -> rank0;
  {{rank=same; sc; ga; bc; sv; rd;}}
}}
""")

DIAGRAMS["chapter/05/centralized-global-assembly"] = ("TB", f"""
digraph G {{
{HEAD}
  red [label="MPI_Reduce\\nper-rank unique counts", {MPI}];
  tot [label="total_chunks", {STO}];
  uni [label="unique_chunks", {STO}];
  dup [label="duplicate_chunks\\n= total − unique", {STO}];
  rat [label="Deduplication ratio\\nR = total / unique", {DEC}];
  shr [label="Reported throughput\\nMB·s⁻¹", {STO}];
  red -> tot; red -> uni; tot -> dup; uni -> dup;
  uni -> rat; tot -> rat; rat -> shr;
}}
""")

DIAGRAMS["chapter/05/decentralized"] = ("TB", f"""
digraph G {{
{HEAD}
  graph [nodesep="0.40", ranksep="0.44"];
  subgraph cluster_a {{
    label="All ranks are symmetric peers"; fontsize=9; {CLU}
    sto [label="S3-compatible store\\n(MinIO, Ceph, S3)\\nstaging, not measured", {STO}, style="rounded,dashed"];
    ls [label="Local NVMe partition\\npart-<rank>.dat", {STO}];
    io [label="Batched reads\\n128 chunks per read", {PTH}];
    hs [label="K Pthreads\\nSHA-256", {PTH}];
    dh [label="Thread-local sets\\n→ rank DHT", {PTH}];
    sz [label="Serialize DHT", {STO}];
    sto -> ls [style=dashed, color="#2f5d8a", label="  staged"];
    ls -> io -> hs -> dh -> sz;
  }}

  red [label="MPI_Reduce\\nchunk counts", {MPI}];
  gv  [label="MPI_Gatherv\\ndigest buffers", {MPI}];
  mrg [label="Rank 0 merges digests\\ncomputes global ratio", {DEC}];
  sz -> red; sz -> gv; red -> mrg; gv -> mrg;
}}
""")

DIAGRAMS["chapter/05/decentralized-sub-arch"] = ("TB", f"""
digraph G {{
{HEAD}
  f   [label="Rank's partition file", {STO}];
  buf [label="1 MB read buffer\\n128 × 8 KB chunks", {PTH}];
  t1  [label="Thread 1\\nprivate unordered_set", {PTH}];
  t2  [label="Thread 2\\nprivate unordered_set", {PTH}];
  tk  [label="Thread K\\nprivate unordered_set", {PTH}];
  bar [label="thread join (std::thread)", {PTH}];
  mrg [label="Serial merge, no lock\\n→ rank-level DHT", {STO}];
  ser [label="Serialize 32-byte digests", {STO}];
  com [label="MPI_Reduce ×2 + MPI_Gatherv", {MPI}];

  f -> buf;
  buf -> t1; buf -> t2; buf -> tk;
  t1 -> bar; t2 -> bar; tk -> bar;
  bar -> mrg -> ser -> com;
}}
""")

DIAGRAMS["chapter/05/decentralized-chunk-lifecycle"] = ("TB", f"""
digraph G {{
{HEAD}
  s1 [label="Stage 1 — local batched read\\n(no network)", {STO}];
  s2 [label="Stage 2 — SHA-256 digest\\n(≈85% of per-node compute)", {PTH}];
  s3 [label="Stage 3 — insert into thread-private set\\nno locking", {PTH}];
  s4 [label="Stage 4 — join, merge, serialize,\\nMPI_Reduce ×2 + MPI_Gather (lengths),\\nMPI_Gatherv", {MPI}];
  s5 [label="Stage 5 — rank 0 merges, computes ratio,\\nupdates in-memory recipe", {DEC}];
  s1 -> s2 -> s3 -> s4 -> s5;
}}
""")

DIAGRAMS["chapter/05/inter-node-comm-decentralized"] = ("LR", f"""
digraph G {{
{HEAD}
  graph [nodesep="0.42", ranksep="0.46"];
  subgraph cluster_peers {{
    label="Compute phase — no inter-node traffic"; fontsize=9; {CLU}
    r0 [label="Rank 0", {STO}];
    r1 [label="Rank 1", {STO}];
    rn [label="Rank N−1", {STO}];
  }}
  red [label="MPI_Reduce ×2\\ncounters (16 B/rank)", {MPI}];
  glen [label="MPI_Gather\\nbuffer lengths (8 B/rank)", {MPI}];
  gv  [label="MPI_Gatherv\\nserialized digests", {MPI}];
  agg [label="Rank 0 aggregation", {DEC}];
  r0 -> red; r1 -> red; rn -> red;
  r0 -> gv; r1 -> gv; rn -> gv;
  r0 -> glen; r1 -> glen; rn -> glen;
  glen -> gv [style=dashed, label="displacements"];
  red -> agg; gv -> agg;
  {{rank=same; gv; agg;}}
}}
""")

DIAGRAMS["chapter/05/decentralized-global-assembly"] = ("TB", f"""
digraph G {{
{HEAD}
  n [label="N serialized rank DHTs", {STO}];
  m [label="Rank 0 merges into\\nglobal unordered_set", {DEC}];
  u [label="unique = |set|", {STO}];
  t [label="total = Σ rank counts", {STO}];
  r [label="R = total / unique", {DEC}];
  c [label="recipe counters\\n(total, unique, duplicate)", {STO}];
  n -> m; m -> u; m -> t; u -> r; t -> r; r -> c;
}}
""")


DIAGRAMS["appendices/appendix-E/testbed-layout"] = ("TB", f"""
digraph G {{
{HEAD}
  ap [ordering=out, label="Dedicated 5 GHz access point\\n802.11ac (Wi-Fi 5)", {DEC}];

  subgraph cluster_nodes {{
    label="Isolated subnet, static addressing, no external traffic\\nwired ports unconnected on all four nodes";
    labelloc="b"; fontsize=9; margin=10; {CLU}
    n4 [label="node 4 — server14", {PTH}];
    n3 [label="node 3 — server4", {PTH}];
    n2 [label="node 2 — server3", {PTH}];
    n1 [label="node 1 — server1", {PTH}];
  }}

  ap -> n1; ap -> n2; ap -> n3; ap -> n4;
}}
""")


def main() -> None:
    missing = [n for n, (_, body) in DIAGRAMS.items() if "digraph" not in body]
    if missing:
        sys.exit(f"malformed diagram(s): {missing}")
    for rel, (rankdir, body) in DIAGRAMS.items():
        base = os.path.join(THESIS, rel)
        dot_dir = os.path.join(os.path.dirname(base), "diagrams")
        fig_dir = os.path.join(os.path.dirname(base), "figures")
        os.makedirs(dot_dir, exist_ok=True)
        os.makedirs(fig_dir, exist_ok=True)
        name = os.path.basename(rel)
        body = body.replace("digraph G {", f'digraph G {{\n  rankdir={rankdir};', 1)
        dot_path = os.path.join(dot_dir, name + ".dot")
        svg_path = os.path.join(fig_dir, name + ".svg")
        with open(dot_path, "w", encoding="utf-8") as fh:
            fh.write(body.strip() + "\n")
        proc = subprocess.run(["dot", "-Tsvg", dot_path, "-o", svg_path],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            sys.exit(f"dot failed for {dot_path}:\n{proc.stderr}")
        print("wrote", os.path.relpath(svg_path, ROOT))


if __name__ == "__main__":
    main()
