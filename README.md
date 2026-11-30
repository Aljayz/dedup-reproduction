# Reproduction package — Hybrid Pthreads-MPI deduplication testbed

Everything needed to rebuild the campaign reported in *A Hybrid Pthreads-MPI Framework for
Optimizing Data Deduplication in a Cloud Storage System* is collected in this directory, so that a
reader can download one archive and start instead of retyping listings from the appendix.

The thesis describes the method in **Appendix D, "Reproduction Method"** (D.3 node and network
rebuild, D.4 toolchain and engine builds, D.5 staging, D.6 campaign execution, D.7 ledger
verification, D.8 acceptance criteria). This directory holds the files those sections name.

- Repository: <https://github.com/Aljayz/dedup-reproduction> (this directory is its root)
- Manuscript: `Thesis-Final/` in the accompanying archive `thesis-final-revision`, not in this repository

---

## Layout

| Directory | Contents | Appendix D |
|---|---|---|
| `cluster/` | `copy-sshkey.sh`, `utils.sh`, `check-cluster-trust.sh`, `install-cluster-dependencies.sh` — key distribution, address lists, trust check, package installation | D.3 |
| `engine/` | `dedup_engine-v2.3.0.cpp` (centralized), `dedup_engine-v4.1.0.cpp` (decentralized) and the one `Makefile` that builds either | D.4 |
| `harness/` | `benchmark` launcher, `run.py`, `lib/` (dataset generator, launch line, run loop, ledger, CLI, interactive TUI), `tests/` | D.5–D.7 |
| `store/` | Optional MinIO/S3-compatible staging stack (`docker-compose.yml`, cluster core and worker variants) | D.5 |
| `analysis/` | `build_dataset.py`, `build_figures.py`, `build_diagrams.py`, `build_all.py`, `verify_ledger.py`, `verify_references.py` — the scripts that derive every table and figure from the ledger | D.7 |
| `ledger/` | `runs.csv` — the campaign ledger, one row per run, 2,460 rows | D.6, D.7 |
| `.env.nodes` | The node map the harness reads at import: one `SERVER<n>_IP` line per machine | D.3 |
| `.env.example` | The keys the cluster scripts read; copy to `.env` and fill in | D.3 |

---

## Quick start

1. **Nodes.** Four machines on one isolated subnet, static addresses, hostnames matching
   `.env.nodes`. Copy `.env.example` to `.env` and fill in the addresses and credentials.
2. **Trust.** Fill the password map at the top of `cluster/copy-sshkey.sh`, then
   `./cluster/copy-sshkey.sh && ./cluster/check-cluster-trust.sh`.
3. **Toolchain.** `cluster/install-cluster-dependencies.sh`, or install by hand the packages listed
   in Appendix D.3.
4. **Engines.**
   ```bash
   cd engine
   make clean && make SRC=dedup_engine-v2.3.0.cpp
   install -D -m 755 dedup_engine /home/server1/Dedup-Thesis/dedup-engine/dedup_engine
   make clean && make SRC=dedup_engine-v4.1.0.cpp
   install -D -m 755 dedup_engine /data/dedup_engine_v41
   ```
5. **Stage and run.**
   ```bash
   cd ../harness
   ./benchmark paths          # where results and checkpoints go
   ./benchmark preflight      # node reachability, free space, both binaries, generator determinism
   ./benchmark run            # the campaign; resumable
   ./benchmark status         # progress from the checkpoint
   ```
   `./benchmark` with no subcommand opens the interactive terminal front end.
6. **Verify.** `../analysis/verify_ledger.py --data <result tree>` runs the five checks of
   Appendix D.7 and exits non-zero on any disagreement.

The harness creates its own `.venv` on first launch and needs only the standard library plus
`prompt_toolkit`.

---

## Regenerating the tables and figures

`analysis/` assumes the thesis tree layout: `build_dataset.py` reads `data/fair_benchmarks_*/` at the
repository root and writes `Thesis-Final/thesis-data/`; `build_figures.py` and `build_diagrams.py`
write into `Thesis-Final/chapter/06/figures/` and the diagram directories; `build_all.py` drives all
of them and verifies the manuscript's includes. Place them at `Thesis-Final/scripts/` with
`ledger/runs.csv` at `Thesis-Final/thesis-data/runs.csv`, or pass the paths the scripts document.

---

## Not included

- The generated corpora and per-rank partitions: reproducible from the published seeds
  (`lib/dataset.py`, seed 42) and large.
- MinIO object payloads (`minio/data/`), the virtual environment, and `node_modules/`.
- Credentials: every password in this package is a placeholder (`CHANGEME`); the campaign's own
  `.env` is not published.

## Licence

No licence has been assigned to this package. Treat the code as the author's work; contact the
author before redistributing it.
