# Reproduction Plan — Hybrid Pthreads-MPI Deduplication Testbed

**Status: implemented.** This directory holds the planning record; the reader-facing method is
**Appendix D, "Reproduction Method", pp. 152–173** of the manuscript, which prints the setup and
campaign commands, the acceptance criteria and the source listings. The manuscript is 194 pages:
body to p. 129, references pp. 130–141, appendices A–H at pp. 142–181 (A Definition of Terms
142–146, B Aggregated Experimental Data 147–151, D Reproduction Method 152–173, E Per-Cell Dispersion
174–175, F Experimental Matrix, Statistics, and Testbed Record 176–179, G Resource Person 180,
H Curriculum Vitae 181).

The campaign this plan serves: **five dataset sizes** (100 MB, 500 MB, 1 GB, 3 GB, 5 GB), **two
engines** (`v2.3.0` centralized, `v4.1.0` decentralized), **five families** (sequential, MPI-only,
hybrid, strong, weak), **three replicates** per cell — **820 cells, 2,460 runs**, which form
1,230 engine pairs. Weak scaling is coverage-limited by staging capacity: 3 GB covers N = 1–2 and
5 GB covers N = 1 only.

---

## 1. What a replicator must be able to rebuild

A successful reproduction ends with the same five things the campaign used:

1. **A four-node commodity cluster** on an isolated 802.11ac network — the interconnect is part of
   the result, not a detail: the centralized engine's collapse to the link's payload rate is the
   headline finding.
2. **Two engine binaries** built from one source tree: `dedup_engine-v2.3.0.cpp` (centralized
   orchestrator) and `dedup_engine-v4.1.0.cpp` (decentralized), each in a sequential, an MPI-only
   and a hybrid configuration.
3. **The staged per-node layout**: one canonical stream split into a partition file per rank and
   placed on each node's local storage, the placement an S3-compatible store would make. The
   measured campaign staged over SSH; the MinIO compose files are the optional `--methods minio`
   route and never sat inside the measured path.
4. **The dataset generator's output**, byte-reproducible from seeds: one canonical layout per
   (size, duplication, node count).
5. **The campaign ledger** (`Thesis-Final/thesis-data/runs.csv`, derived from the per-size
   `data/fair_benchmarks_*/thesis_ledger.json`) and the analysis scripts that turn it into the 22
   tables and 8 charts.

If a replicator can produce (1)–(4) and their ledger passes the checks in §7, the thesis's numbers
should land within the tolerances discussed in §8.

---

## 2. Artefact inventory to publish

| Component | Source in the repository | Publish? | Notes |
|---|---|---|---|
| Engine sources | `dedup-engine/dedup_engine-v2.3.0.cpp`, `dedup_engine-v4.1.0.cpp`, `Makefile` | Yes | One Makefile, `SRC=` selects the engine; `-O3 -pthread -std=c++11`, `-lssl -lcrypto` |
| Older engine versions | `dedup-engine/dedup_engine-v1.0.1.cpp` … `v4.0.0.cpp` | Optional | Keep for provenance, not needed to reproduce |
| Cluster scripts | `scripts/` (`copy-sshkey.sh`, `utils.sh`, `check-cluster-trust.sh`, `install-cluster-dependencies.sh`) | Yes | These encode the setup steps |
| Campaign harness | `benchmarks_script/` (`benchmark`, `run.py`, `lib/`) | Yes | The runner that produced the ledger |
| Object store | `docker-compose.cluster-core.yml`, `docker-compose.cluster-worker.yml`, `docker-compose.yml` | Yes (config only) | Optional staging route; exclude `minio/data` (object payloads) |
| Dataset generator | `benchmarks_script/lib/dataset.py` (seed 42) | Yes | Pinned with its seeds |
| Ledger + analysis | `Thesis-Final/thesis-data/runs.csv`, `data/fair_benchmarks_*/thesis_ledger.json`, `Thesis-Final/scripts/*.py` | Yes | Enables verification without re-running |
| Documentation | `DOCUMENTATION.md`, `DATA_DOCUMENTATION.md`, `DATA-DETAILS.md`, `DEDUP.md`, `iperf.md` | Yes | Already written; needs an index |
| Backend / frontend | `backend/`, `frontend/` | Optional | Dashboard around the pipeline; not on the measured path |
| Generated dependencies | `venv/`, `node_modules/` | **No** | Rebuild from lockfiles |

**Decision:** publish sources, scripts, configs, seeds and the ledger; exclude environments and
object data. The package should be small enough to archive with a DOI.

### Verified against the repository (29 November 2026)

Fetched from `server1` (Tailscale `100.111.4.101`) to `Dedup-Thesis/` at the project root
(2.1 GB, excluding `venv/`, `node_modules/`, `minio/data/` and `.git/`). What the code confirms:

- `dedup-engine/Makefile` builds one target, `dedup_engine`, from `SRC` (default
  `dedup_engine-v2.3.0.cpp`) with `mpic++ -O3 -pthread -std=c++11` and `-lssl -lcrypto`.
- `dedup_engine-v2.3.0.cpp` line 23: `constexpr std::size_t CHUNKS_PER_RANK_PER_STEP = 512;`
  with `DEFAULT_CHUNK_SIZE = 8 * 1024` — the step arithmetic in §5.3.3, §5.6.1 and §5.6.2 holds
  for the centralized engine as printed.
- `benchmarks_script/lib/config.py` maps the two engines to `/home/server1/Dedup-Thesis/dedup-engine/dedup_engine`
  (centralized, `data_parallel: False`) and `/data/dedup_engine_v41` (decentralized,
  `data_parallel: True`).
- `benchmarks_script/lib/common.py` builds the command as
  `mpirun ... -host <nodes> <engine> [--data-parallel] <dataset> 8192 <threads>`; the "sequential"
  and "MPI-only" families are *run-time* configurations of the same binary (N = 1, K = 1 versus
  K = 1, N ≥ 2), not separate builds.
- The v4.1.0 source has no `CHUNKS_PER_RANK_PER_STEP`; its batched-I/O constant is `BATCH = 128`.

---

## 3. Hardware and network prerequisites

- **Nodes:** 4 × commodity laptops/desktops, ≥4 physical cores, 16 GB DDR4, ~120 GB NVMe, one
  wireless adapter each. The thesis's testbed: 4 cores at 1.8 GHz, single-channel memory — memory
  topology matters because the hashing rate is the compute ceiling.
- **Interconnect:** 802.11ac (Wi-Fi 5) access point on an isolated subnet, no other traffic. A
  wired fabric would remove the bottleneck that produces the paper's central result; a reproduction
  on Ethernet is a *different experiment* and should be reported as such.
- **Addressing:** static LAN addresses plus hostnames (`server1`, `server3`, `server4`, `server14`
  in the original), passwordless SSH between all nodes for MPI launch, and a shared clock.
- **Baseline measurement:** `iperf3` between node pairs, recorded before the campaign (the thesis
  reports 25 MB/s payload rate ≈ 200 Mbps).

---

## 4. From-scratch sequence

Each phase should end with a recorded artefact and a pass/fail check, so a replicator can stop at
the first divergence instead of running the whole campaign blind.

### Phase 0 — Freeze and inventory
- Record OS image, kernel, MPI, OpenSSL, Python, Docker and MinIO versions.
- Record CPU model, core count, RAM, storage model, wireless adapter and driver.
- **Exit:** a `versions.txt` and `hardware.md` per node.

### Phase 1 — Base system and network
- Install Ubuntu 24.04 LTS on all four nodes; set hostnames and static addresses.
- Create the same user on every node, distribute SSH keys (`scripts/copy-sshkey.sh`), verify trust
  (`scripts/check-cluster-trust.sh`).
- Disable sleep and Wi-Fi power saving; pin the access point channel.
- **Exit:** `ssh` and `mpirun --host ... hostname` succeed from every node; `iperf3` baseline
  recorded and within the expected band.

### Phase 2 — Toolchain
- `build-essential`, `openmpi-bin`, `libopenmpi-dev`, `libssl-dev`, `python3-venv`, `docker`,
  `docker compose`, `iperf3`, `rsync`.
- Rebuild the analysis environment from the lockfile (`requirements.txt` / `pyproject.toml`), not
  from a copied `venv/`.
- **Exit:** `mpic++ --version`, `openssl version`, `python -c "import matplotlib"` all recorded.

### Phase 3 — Object store (optional staging route)
- If the MinIO route is used, bring it up with the two compose files (core + worker), create the
  buckets the pipeline uses (`dedup-files`, `dedup-staging`), and confirm the S3 endpoint from every
  node.
- **Settled:** MinIO is a staging transport only, as the manuscript states in §4.2 and Appendix D.5;
  it never sat inside the measured path. The measured campaign staged partitions over SSH, and a
  reproduction that does the same needs no store at all.

### Phase 4 — Build the engines
- `make SRC=dedup_engine-v2.3.0.cpp` and `make SRC=dedup_engine-v4.1.0.cpp`, each installed under a
  distinct name so both coexist.
- The sequential, MPI-only and hybrid families are **run-time configurations of these same two
  binaries** (N = 1, K = 1; K = 1, N ≥ 2; N ≥ 2, K ≥ 2), not separate builds — there are two
  binaries, not six. Record the build flags and any compile-time constant the arithmetic depends
  on, `CHUNKS_PER_RANK_PER_STEP` in particular, which fixes the step count and the per-step split.
- **Exit:** all binaries run a 100 MB smoke test on one node and on two nodes.

### Phase 5 — Dataset staging
- Run the generator with the published seeds for each (size, duplication) pair.
- Build the canonical per-node layout once per (size, duplication, node count) and checksum it, so
  later runs reuse the cache rather than re-generating.
- **Exit:** chunk counts match the expected totals (12,800 / 64,000 / 131,072 / 393,216 / 655,360
  for 100 MB / 500 MB / 1 GB / 3 GB / 5 GB) and the measured deduplication ratio matches the
  configured level at one node.

### Phase 6 — Campaign
- Run the five families (sequential, MPI-only, hybrid, strong, weak) at both duplication levels,
  one to four nodes, one to eight threads, three replicates: 820 cells, 2,460 runs. Weak scaling
  is coverage-limited: 3 GB covers N = 1–2 and 5 GB covers N = 1, the cells the staging capacity
  allowed.
- Keep the runner's checkpoint/resume behaviour; the original campaign took ~41 hours of wall
  clock, so interruption is normal.
- Log every run to the ledger with the same schema (`dataset_mb`, `engine`, `test`, `nodes`,
  `threads`, `dup_pct`, `rep`, `total_chunks`, `unique_chunks`, `dedup_ratio`, `read_seconds`,
  `hash_seconds`, `dht_seconds`, `comm_seconds`, `total_seconds`, `throughput_mbps`, `timestamp`).

### Phase 7 — Verify the ledger
Run these before any analysis; each is a cheap falsification test the thesis itself relies on:
- `total_chunks = size / 8 KiB` for every run;
- the deduplication ratio is **identical between engines** at every (size, dup, node count);
- `throughput_mbps ≈ payload / pipeline time`, not payload / wall clock;
- communication share = `comm_seconds / total_seconds`, in 90–99% for the centralized family at
  N ≥ 2 and 4–51% for the decentralized family;
- the (N−1)/N egress bound: `comm_seconds ≥ |D|(N−1)/(N·r)` at the measured payload rate.
- **Exit:** a diff report against the published `runs.csv` for at least one full cell.

### Phase 8 — Analysis and figures
- Rebuild the aggregated tables and charts from the ledger with the published scripts, then compare
  against the published ones; differences should be explainable by hardware or timing, not by method.

### Phase 9 — Compare against the thesis
- Check the headline numbers as the manuscript prints them at 5 GB and 70% duplication: the
  decentralized engine at four nodes reaches 3.29× its own sequential mean at one thread per node
  and 9.27× at eight threads; the centralized engine sits at 20–36 MB/s from two nodes upward with
  94.4–98.7% of runtime in collectives; the engine ratio is 20.9–21.9 at two nodes and 46.7–57.0 at
  four nodes with one thread, up to 139.7 at eight threads; the four-node scatter bound is 154 s.
- Report every deviation with its likely cause (link rate, core count, storage, MPI version).

---

## 5. Decisions, now settled

1. **Scope:** both are documented (Appendix D.1). The full four-node protocol rebuilds all 820
   cells and 2,460 runs; the reduced two-node variant reproduces the ordering but not the absolute
   rates and is labelled indicative.
2. **Where it lives in the thesis:** a new appendix after Appendix C, which became **Appendix D
   (Reproduction Method, pp. 152–173)** in the A–H structure. Chapter 4 stays about
   design; the resource-person page moved to the front matter and the CV left the bound volume.
3. **What is shipped vs regenerated:** seeds, generator and checksums ship; canonical corpora and
   the object payloads do not, since they regenerate from the seeds.
4. **Hosting:** no public repository address, DOI or licence has been assigned. Appendix D.2 states
   that the components travel with the manuscript as the deposit it describes, and claims no
   identifier; a DOI would supersede that sentence, not contradict it.
5. **Licence and consent:** unchanged — the code is the author's, and the licence and permission to
   publish the hardware description are the author's to confirm before any deposit is released.
6. **MinIO's role:** staging transport only, as measured. Appendix D.5 and §4.2 say so; no storage
   product sat inside the measured path.

---

## 6. Acceptance criteria

A reproduction counts as successful when:

- 2,460 runs exist over 820 cells with three replicates each;
- the per-cell deduplication ratio matches between engines;
- the centralized family sits above 90% communication share at N ≥ 2 and its throughput tracks the
  measured link rate;
- the decentralized family reaches 3.0–3.3× at one thread and 7.4–9.3× at eight at 5 GB, within a
  tolerance stated up front (recommendation: ±20%, hardware-dependent);
- the 154 s four-node bound holds as a lower bound on measured communication time.

---

## 7. Risks and what they change

| Risk | Effect | Mitigation |
|---|---|---|
| Different Wi-Fi hardware/driver | Absolute rates shift; the collapse still appears but at a different link rate | Report measured `iperf3` rate; express results as fractions of it |
| Wired instead of wireless | The centralized bottleneck disappears — the result would not reproduce | Keep wireless, or report the wired run as a separate experiment |
| MPI/OpenSSL version drift | Small throughput shifts; SHA-256 path may differ | Pin versions in the package |
| Python/RNG drift in the generator | Different corpora, different unique counts | Pin interpreter and seeds; publish checksums |
| MinIO version drift | Staging layout or metadata changes on the optional route | Pin the container image digest |
| Memory topology differs | Hashing rate changes, so the compute ceiling moves | Record DIMM configuration; report per-core hashing rate |
| Run-time cost | 41 h campaign plus setup | Publish the ledger so others can verify without re-running |

---

## 8. Effort and deliverables

- **Setup:** roughly one day for OS, network and SSH trust; half a day for toolchain; half a day for
  the optional MinIO route.
- **Build and staging:** under an hour once the toolchain is present; dataset generation dominates.
- **Campaign:** about 41 hours of wall clock (the thesis records 40.9 h), resumable.
- **Analysis:** minutes with the published scripts.

**Deliverables, as delivered:** the method is **Appendix D** of the manuscript (pp. 152–173), with
D.10 listing the commands and scripts and D.11 naming the source package; the deposit it
describes carries `scripts/`, `benchmarks_script/`, `dedup-engine/`, the compose files, the ledger
and `Thesis-Final/scripts/`. A separate `REPRODUCTION.md` at the repository root was not written:
Appendix D is the reproduction document, and duplicating it outside the thesis would create a second
copy to keep in step.
