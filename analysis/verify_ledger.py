#!/usr/bin/env python3
"""Check a campaign result tree against the five checks of Appendix D.7.

    python3 Thesis-Final/scripts/verify_ledger.py
    python3 Thesis-Final/scripts/verify_ledger.py --data /mnt/repro/fair_benchmarks_5gb
    python3 Thesis-Final/scripts/verify_ledger.py --compare /path/to/published/data

Reads ``<root>/fair_benchmarks_<size>/<engine>_<method>/<test>/<label>/n<N>_k<K>_<dup>_rep<R>/result.json``
and runs, in the order D.7 states them:

1. chunk identity      ``total_chunks = size / 8192``, times N in weak scaling;
2. ratio agreement     the deduplication ratio is identical between the engines
                       at the same size, duplication level, family, N and K;
3. throughput          ``throughput_mbps = payload / total_seconds``, where the
                       payload is the size except in weak scaling, where it is
                       N times the per-node size;
4. communication share 88--99% for the centralized engine at N >= 2;
5. egress floor         centralized communication time at four nodes and 5 GB is
                       at least 3840 MB / 25 MB/s, the 154 s bound of 5.6.2.

``--compare`` additionally diffs a reproduction against the published tree,
field by field, on the identity fields only: timings are expected to differ and
are excluded.  Exit status is 0 when every check passes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CHUNK_BYTES = 8192
CENTRALIZED = "v2.3.0"
DECENTRALIZED = "v4.1.0"
PAYLOAD_RATE = 25.0          # MB/s recorded for the campaign testbed (4.2.2)
EGRESS_NODES = 4
EGRESS_SIZE_MB = 5120
EGRESS_FLOOR = (EGRESS_SIZE_MB * (EGRESS_NODES - 1) / EGRESS_NODES) / PAYLOAD_RATE

SIZE_MB = {
    "fair_benchmarks_100mb": 100,
    "fair_benchmarks_500mb": 500,
    "fair_benchmarks_1gb": 1024,
    "fair_benchmarks_3gb": 3072,
    "fair_benchmarks_5gb": 5120,
}
LEAF = re.compile(r"^n(\d+)_k(\d+)_(\d+)_rep(\d+)$")

# Fields that the reproduction may not change: they are properties of the input
# and the configuration, not of the machine.
IDENTITY_FIELDS = (
    "total_chunks",
    "unique_chunks",
    "dedup_ratio",
    "chunk_size_bytes",
    "mpi_ranks",
    "threads_per_rank",
)


def read_tree(root: Path) -> list[dict]:
    """Load every result record under a campaign root, with its path metadata."""
    records = []
    for size_dir in sorted(Path(root).glob("fair_benchmarks_*")):
        size_mb = SIZE_MB.get(size_dir.name)
        if size_mb is None:
            continue
        for path in sorted(size_dir.glob("*/*/*/n*_k*_*_rep*/result.json")):
            match = LEAF.match(path.parent.name)
            if not match:
                continue
            engine_dir = path.parents[3].name
            engine, _, method = engine_dir.partition("_")
            try:
                data = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            records.append({
                "path": path,
                "name": path.relative_to(Path(root)).as_posix(),
                "size_mb": size_mb,
                "engine": engine,
                "method": method,
                "test": path.parents[2].name,
                "n": int(match.group(1)),
                "k": int(match.group(2)),
                "dup": int(match.group(3)),
                "rep": int(match.group(4)),
                **data,
            })
    return records


def payload_mb(rec: dict) -> float:
    """Aggregate payload the run processed: the dataset, times N in weak scaling."""
    return rec["size_mb"] * (rec["n"] if rec["test"] == "weak" else 1)


def check_chunks(records: list[dict]) -> list[str]:
    bad = []
    for rec in records:
        expected = int(payload_mb(rec) * 1024 * 1024 // CHUNK_BYTES)
        if rec.get("total_chunks") != expected:
            bad.append(f"{rel(rec)}: total_chunks {rec.get('total_chunks')} != {expected}")
    return bad


def check_ratio(records: list[dict]) -> list[str]:
    cells = defaultdict(dict)
    for rec in records:
        key = (rec["size_mb"], rec["dup"], rec["test"], rec["n"], rec["k"])
        cells[key][rec["engine"]] = rec
    bad = []
    for key, pair in sorted(cells.items()):
        if CENTRALIZED not in pair or DECENTRALIZED not in pair:
            continue
        a = pair[CENTRALIZED].get("dedup_ratio")
        b = pair[DECENTRALIZED].get("dedup_ratio")
        if a is None or b is None or abs(a - b) > 1e-4:
            bad.append(f"{key}: centralized {a} vs decentralized {b}")
    return bad


def check_throughput(records: list[dict]) -> list[str]:
    bad = []
    for rec in records:
        total = rec.get("total_seconds")
        rate = rec.get("throughput_mbps")
        if not total or rate is None:
            bad.append(f"{rel(rec)}: missing total_seconds or throughput_mbps")
            continue
        expected = payload_mb(rec) / total
        if abs(rate - expected) > max(1e-3, 1e-3 * expected):
            bad.append(f"{rel(rec)}: {rate} MB/s != {expected:.3f} MB/s")
    return bad


def check_share(records: list[dict]) -> list[str]:
    bad = []
    for rec in records:
        if rec["engine"] != CENTRALIZED or rec["n"] < 2:
            continue
        total = rec.get("total_seconds") or 0
        comm = rec.get("comm_seconds") or 0
        share = comm / total if total else 0
        if not 0.88 <= share <= 0.99:
            bad.append(f"{rel(rec)}: comm share {share:.3f}")
    return bad


def check_egress(records: list[dict]) -> list[str]:
    bad = []
    for rec in records:
        if (rec["engine"] != CENTRALIZED or rec["n"] != EGRESS_NODES
                or rec["size_mb"] != EGRESS_SIZE_MB):
            continue
        comm = rec.get("comm_seconds") or 0
        if comm < EGRESS_FLOOR:
            bad.append(f"{rel(rec)}: comm {comm:.1f} s < {EGRESS_FLOOR:.1f} s")
    return bad


def compare(published: list[dict], published_root: Path,
            reproduced: list[dict], reproduced_root: Path) -> list[str]:
    """Diff the identity fields of two trees on the same relative paths."""
    def index(records, root):
        return {str(rec["path"].relative_to(root)): rec for rec in records}

    left = index(published, published_root)
    right = index(reproduced, reproduced_root)
    bad = []
    for name in sorted(set(left) - set(right)):
        bad.append(f"missing in reproduction: {name}")
    for name in sorted(set(right) - set(left)):
        bad.append(f"not in published tree: {name}")
    for name in sorted(set(left) & set(right)):
        for field in IDENTITY_FIELDS:
            a, b = left[name].get(field), right[name].get(field)
            if isinstance(a, float) or isinstance(b, float):
                same = a is not None and b is not None and abs(a - b) < 1e-4
            else:
                same = a == b
            if not same:
                bad.append(f"{name}: {field} {a} != {b}")
    return bad


def rel(rec: dict) -> str:
    return rec["name"]


def report(label: str, failures: list[str], total: int, unit: str = "records") -> bool:
    if failures:
        print(f"  {label:<26} {len(failures)} of {total} disagree")
        for line in failures[:5]:
            print(f"      {line}")
        if len(failures) > 5:
            print(f"      ... and {len(failures) - 5} more")
        return False
    print(f"  {label:<26} {total} {unit}, 0 disagree")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=None,
                    help="campaign root holding fair_benchmarks_* (default: <repo>/data)")
    ap.add_argument("--compare", type=Path, default=None, metavar="PUBLISHED",
                    help="also diff against a published campaign root, identity fields only")
    args = ap.parse_args()

    root = args.data or (ROOT / "data")
    if not root.exists():
        print(f"no such directory: {root}", file=sys.stderr)
        return 2
    records = read_tree(root)
    if not records:
        print(f"no result.json found under {root}", file=sys.stderr)
        return 2

    # A cell is one configuration of one engine; an engine pair is the same
    # configuration measured on both engines in one replicate.
    cells = {(r["engine"], r["size_mb"], r["dup"], r["test"], r["n"], r["k"]) for r in records}
    comparison = {(r["size_mb"], r["dup"], r["test"], r["n"], r["k"]) for r in records}
    paired = {(r["size_mb"], r["dup"], r["test"], r["n"], r["k"], r["rep"]) for r in records}
    paired = {key for key in paired
              if sum(1 for r in records
                     if (r["size_mb"], r["dup"], r["test"], r["n"], r["k"], r["rep"]) == key) == 2}

    print(f"Ledger: {root}")
    print(f"Runs: {len(records)}   Cells: {len(cells)}   Engine pairs: {len(paired)}")
    print()

    ok = True
    ok &= report("1 chunk identity", check_chunks(records), len(records))
    ok &= report("2 ratio agreement", check_ratio(records), len(comparison), "cell pairs")
    ok &= report("3 throughput", check_throughput(records), len(records))
    ok &= report("4 communication share", check_share(records),
                 sum(1 for r in records if r["engine"] == CENTRALIZED and r["n"] >= 2))
    ok &= report("5 egress floor", check_egress(records),
                 sum(1 for r in records if r["engine"] == CENTRALIZED
                     and r["n"] == EGRESS_NODES and r["size_mb"] == EGRESS_SIZE_MB))

    if args.compare:
        rules = compare(read_tree(args.compare), args.compare, records, root)
        print()
        ok &= report("6 published diff", rules, len(records))

    print()
    for size in sorted({r["size_mb"] for r in records}):
        nodes = sorted({r["n"] for r in records if r["size_mb"] == size and r["test"] == "weak"})
        print(f"weak coverage at {size:>5} MB: N = {nodes}")

    print()
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
