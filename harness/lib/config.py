from pathlib import Path

ENGINES = {
    "v2.3.0": {
        "path": "/home/server1/Dedup-Thesis/dedup-engine/dedup_engine",
        "data_parallel": False,
        "methods": ["scp"],
        "label": "Centralized Orchestrator",
    },
    "v4.1.0": {
        "path": "/data/dedup_engine_v41",
        "data_parallel": True,
        "methods": ["scp", "minio"],
        "label": "Decentralized Batched I/O",
    },
}

DEFAULT_DATASET_SIZES_MB = [10, 100, 500, 1024, 3072, 5120]
DEFAULT_N_VALUES = [1, 2, 3, 4]
DEFAULT_K_VALUES = [1, 2, 4, 8]
DEFAULT_DUP_LEVELS = ["30", "70"]
DEFAULT_DUP_PCTS = [30, 70]
DEFAULT_REPS = 3

TEST_TYPES = {
    "seq": {
        "label": "sequential",
        "filter": lambda n, k: n == 1 and k == 1,
        "desc": "Single-process baseline",
    },
    "mpi": {
        "label": "mpi_only",
        "filter": lambda n, k: n > 1 and k == 1,
        "desc": "MPI-only parallelism",
    },
    "hybrid": {
        "label": "hybrid",
        "filter": lambda n, k: n > 1 and k > 1,
        "desc": "MPI + Pthreads combined",
    },
    "strong": {
        "label": "strong",
        "filter": lambda n, k: True,
        "desc": "Fixed dataset, full matrix",
    },
    "weak": {
        "label": "weak",
        "filter": lambda n, k: True,
        "desc": "Per-node scaled dataset, full matrix",
    },
}

TEST_TYPE_ALIASES = {
    "sequential": "seq",
    "mpi_only": "mpi",
    "all": None,
}

FAIR_DIR = Path.home().parent / "server1" / "Dedup-Thesis" / "THESIS_DATA" / "fair_benchmarks"
CHECKPOINT_FILE = FAIR_DIR / "checkpoint.json"
HISTORY_FILE = FAIR_DIR / "history.txt"
LOG_FILE = FAIR_DIR / "fair_benchmark.log"
LEDGER_FILE = FAIR_DIR / "thesis_ledger.json"
PATHS_FILE = FAIR_DIR / "paths.json"
PROFILES_FILE = FAIR_DIR / "profiles.json"
TMUX_SESSION = "fair-benchmark"
