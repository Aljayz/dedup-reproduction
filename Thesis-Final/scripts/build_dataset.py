#!/usr/bin/env python3
"""Derive every table in the revised thesis from the fair-benchmark campaign.

Reads ``data/fair_benchmarks_<size>/<engine>_scp/<test>/n<N>_k<K>_<dup>_rep<R>/result.json``
and writes:

* ``Thesis-Final/thesis-data/runs.csv``          one row per completed run
* ``Thesis-Final/thesis-data/tables/*.csv``      aggregated tables used by the manuscript

Every aggregate is computed over the three replicates of a cell.  Speedup is
normalised per engine to that engine's own sequential baseline at the same
dataset size and duplication level, because the two engine binaries implement
the single-threaded reference path differently.

Run from the repository root:  python3 Thesis-Final/scripts/build_dataset.py
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
import statistics as st
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "Thesis-Final", "thesis-data")
TABLES = os.path.join(OUT, "tables")

SIZE_MB = {
    "fair_benchmarks_100mb": 100,
    "fair_benchmarks_500mb": 500,
    "fair_benchmarks_1gb": 1024,
    "fair_benchmarks_3gb": 3072,
    "fair_benchmarks_5gb": 5120,
}
SIZES = [100, 500, 1024, 3072, 5120]
REPS = 3
LEAF = re.compile(r"^n(\d+)_k(\d+)_(\d+)_rep(\d+)$")
ENGINES = ["v2.3.0", "v4.1.0"]
ENGINE_LABEL = {
    "v2.3.0": "Centralized",
    "v4.1.0": "Decentralized",
}
TESTS = ["sequential", "mpi_only", "hybrid", "strong", "weak"]
L3_BYTES = 8 * 1024 * 1024

runs: list[dict] = []


def load() -> None:
    for dirname, size_mb in SIZE_MB.items():
        base = os.path.join(DATA, dirname)
        if not os.path.isdir(base):
            raise SystemExit(f"missing dataset directory: {base}")
        for engine in ENGINES:
            for test in TESTS:
                tdir = os.path.join(base, f"{engine}_scp", test)
                if not os.path.isdir(tdir):
                    raise SystemExit(f"missing test directory: {tdir}")
                for size_dir in sorted(os.listdir(tdir)):
                    sdir = os.path.join(tdir, size_dir)
                    if not os.path.isdir(sdir):
                        continue
                    for leaf in sorted(os.listdir(sdir)):
                        m = LEAF.match(leaf)
                        if not m:
                            continue
                        rpath = os.path.join(sdir, leaf, "result.json")
                        if not os.path.isfile(rpath):
                            raise SystemExit(f"missing result.json: {rpath}")
                        with open(rpath, encoding="utf-8") as fh:
                            res = json.load(fh)
                        n, k, dup, rep = (int(x) for x in m.groups())
                        # The two engine generations do not emit an identical
                        # schema: the data-parallel results omit read_seconds,
                        # dht_seconds and load_imbalance_factor, and roughly
                        # half of all results omit duplicate_chunks.  Only the
                        # fields common to every generation are required.
                        for field in ("total_chunks", "unique_chunks", "dedup_ratio",
                                      "hash_seconds", "comm_seconds", "total_seconds",
                                      "throughput_mbps", "timestamp"):
                            if field not in res:
                                raise SystemExit(f"{rpath}: missing {field}")
                        runs.append(
                            {
                                "dataset_mb": size_mb,
                                "engine": engine,
                                "test": test,
                                "nodes": n,
                                "threads": k,
                                "dup_pct": dup,
                                "rep": rep,
                                "total_chunks": res["total_chunks"],
                                "unique_chunks": res["unique_chunks"],
                                "dedup_ratio": res["dedup_ratio"],
                                "read_seconds": res.get("read_seconds"),
                                "hash_seconds": res["hash_seconds"],
                                "dht_seconds": res.get("dht_seconds"),
                                "comm_seconds": res["comm_seconds"],
                                "total_seconds": res["total_seconds"],
                                "throughput_mbps": res["throughput_mbps"],
                                "timestamp": res["timestamp"],
                            }
                        )


def cell(rows: list[dict], key) -> list[dict]:
    return [r for r in rows if key(r)]


def mean(xs):
    return sum(xs) / len(xs)


def sd(xs):
    return st.stdev(xs) if len(xs) > 1 else 0.0


def agg(rows: list[dict], **sel) -> dict | None:
    picked = [
        r
        for r in rows
        if all(r[k] == v for k, v in sel.items())
    ]
    if not picked:
        return None
    if len(picked) > REPS:
        raise SystemExit(
            f"cell {sel} has {len(picked)} replicates, more than the {REPS} "
            "the design specifies")
    tp = [r["throughput_mbps"] for r in picked]
    tot = [r["total_seconds"] for r in picked]
    comm = [r["comm_seconds"] for r in picked]
    comm_pct = [c / t * 100 for c, t in zip(comm, tot)]
    return {
        "n_reps": len(picked),
        # A cell with fewer than REPS replicates cannot support a standard
        # deviation or a coefficient of variation.  It is reported as n-limited
        # by the table writers rather than given a spread it does not have.
        "limited": len(picked) < REPS,
        "tp": mean(tp),
        "tp_sd": sd(tp),
        "tp_cv": (sd(tp) / mean(tp) * 100) if mean(tp) else 0.0,
        "total": mean(tot),
        "total_sd": sd(tot),
        "comm": mean(comm),
        "comm_pct": mean(comm_pct),
        "comm_pct_sd": sd(comm_pct),
        "comm_pct_cv": (sd(comm_pct) / mean(comm_pct) * 100) if mean(comm_pct) else 0.0,
        "dedup": mean([r["dedup_ratio"] for r in picked]),
        "unique": mean([r["unique_chunks"] for r in picked]),
        "total_chunks": mean([r["total_chunks"] for r in picked]),
        "rows": picked,
    }


def f1(x: float) -> str:
    return f"{x:.1f}"


def f2(x: float) -> str:
    return f"{x:.2f}"


def f3(x: float) -> str:
    return f"{x:.3f}"


def pm(x: float, s: float, digits: int = 1) -> str:
    """One table cell holding mean +- SD over the three replicates."""
    return f"{x:,.{digits}f} \u00b1 {s:,.{digits}f}"


def cv_max(*cells, key: str = "tp_cv") -> str:
    """Largest coefficient of variation among the cells of one table row."""
    return f1(max(c[key] for c in cells))


def write_csv(name: str, header: list[str], rows: list[list]) -> None:
    path = os.path.join(TABLES, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------- statistics
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Lentz)."""
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def betai(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = (
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    bt = math.exp(lbt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def welch(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """Two-sided Welch t-test; returns (t, df, p)."""
    nx, ny = len(xs), len(ys)
    mx, my = mean(xs), mean(ys)
    vx, vy = st.variance(xs), st.variance(ys)
    se = math.sqrt(vx / nx + vy / ny)
    if se == 0:
        return (float("inf"), float(nx + ny - 2), 0.0)
    t = (mx - my) / se
    df = (vx / nx + vy / ny) ** 2 / (
        (vx / nx) ** 2 / (nx - 1) + (vy / ny) ** 2 / (ny - 1)
    )
    p = betai(df / 2.0, 0.5, df / (df + t * t))
    return (t, df, p)


def holm(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, (m - rank) * pvals[i])
        running = max(running, val)
        adj[i] = running
    return adj


# ---------------------------------------------------------------- main
def main() -> None:
    load()
    os.makedirs(TABLES, exist_ok=True)

    # ---- integrity checks -------------------------------------------------
    if len(runs) != 2460:
        raise SystemExit(f"expected 2460 runs, found {len(runs)}")
    engines_by_cell = defaultdict(set)
    reps_by_cell = defaultdict(int)
    for r in runs:
        key = (r["dataset_mb"], r["test"], r["nodes"], r["threads"], r["dup_pct"], r["rep"])
        engines_by_cell[key].add(r["engine"])
        reps_by_cell[key] += 1
    for key, engines in engines_by_cell.items():
        if len(engines) != 2:
            raise SystemExit(f"unpaired cell {key}: engines={engines}")
    for key, count in reps_by_cell.items():
        if count != 2:
            raise SystemExit(f"cell {key} has {count} engine-runs, expected 2")
    pairs = len(engines_by_cell)
    if pairs != 1230:
        raise SystemExit(f"expected 1230 engine pairs, found {pairs}")

    # dedup ratios must agree across engines for matched cells
    ratio_by_cell = defaultdict(set)
    for r in runs:
        key = (r["dataset_mb"], r["test"], r["nodes"], r["dup_pct"], r["rep"])
        ratio_by_cell[key].add(round(r["dedup_ratio"], 5))
    bad = {k: v for k, v in ratio_by_cell.items() if len(v) > 1}
    if bad:
        raise SystemExit(f"dedup ratios differ across engines: {list(bad)[:3]}")

    # ---- runs.csv ---------------------------------------------------------
    runs.sort(key=lambda r: (r["dataset_mb"], r["engine"], r["test"], r["nodes"],
                             r["threads"], r["dup_pct"], r["rep"]))
    cols = ["dataset_mb", "engine", "test", "nodes", "threads", "dup_pct", "rep",
            "total_chunks", "unique_chunks", "dedup_ratio", "read_seconds",
            "hash_seconds", "dht_seconds", "comm_seconds", "total_seconds",
            "throughput_mbps", "timestamp"]
    with open(os.path.join(OUT, "runs.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in runs:
            num = lambda v: "" if v is None else f"{v:.6f}"
            w.writerow([
                r["dataset_mb"], r["engine"], r["test"], r["nodes"], r["threads"],
                r["dup_pct"], r["rep"], r["total_chunks"], r["unique_chunks"],
                f"{r['dedup_ratio']:.5f}", num(r["read_seconds"]),
                f"{r['hash_seconds']:.6f}", num(r["dht_seconds"]),
                f"{r['comm_seconds']:.6f}", f"{r['total_seconds']:.6f}",
                f"{r['throughput_mbps']:.3f}", r["timestamp"],
            ])

    # ---- coverage ---------------------------------------------------------
    cov_rows = []
    for size in SIZES:
        per = [r for r in runs if r["dataset_mb"] == size]
        weak_n = sorted({r["nodes"] for r in per if r["test"] == "weak"})
        cov_rows.append([
            size, len(per), len(per) // 2,
            sum(1 for r in per if r["test"] == "sequential") // 2,
            sum(1 for r in per if r["test"] == "mpi_only") // 2,
            sum(1 for r in per if r["test"] == "hybrid") // 2,
            sum(1 for r in per if r["test"] == "strong") // 2,
            f"N = {weak_n[0]}" if len(weak_n) == 1 else f"N = {weak_n[0]}\u2013{weak_n[-1]}",
        ])
    cov_rows.append([
        "Total", len(runs), len(runs) // 2,
        sum(1 for r in runs if r["test"] == "sequential") // 2,
        sum(1 for r in runs if r["test"] == "mpi_only") // 2,
        sum(1 for r in runs if r["test"] == "hybrid") // 2,
        sum(1 for r in runs if r["test"] == "strong") // 2,
        "\u2013",
    ])
    write_csv("coverage.csv",
              ["Dataset (MB)", "Runs", "Engine pairs", "Sequential", "MPI-only",
               "Hybrid", "Strong", "Weak nodes"],
              cov_rows)

    # ---- sequential baseline ---------------------------------------------
    seq: dict[tuple[int, int, str], dict] = {}
    rows = []
    for size in SIZES:
        for dup in (30, 70):
            for engine in ENGINES:
                a = agg(runs, dataset_mb=size, engine=engine, test="sequential",
                        nodes=1, threads=1, dup_pct=dup)
                seq[(size, dup, engine)] = a
                rows.append([
                    size, dup, ENGINE_LABEL[engine],
                    f2(a["total"]), f2(a["total_sd"]),
                    f1(a["tp"]), f1(a["tp_sd"]), f1(a["tp_cv"]),
                ])
    write_csv("sequential-baseline.csv",
              ["Dataset (MB)", "Dup (%)", "Engine", "Time (s)", "SD (s)",
               "Throughput (MB/s)", "SD (MB/s)", "CV (%)"],
              rows)

    # ---- MPI-only baseline (5 GB, both duplications) ----------------------
    rows = []
    for dup in (30, 70):
        for engine in ENGINES:
            for n in (2, 3, 4):
                a = agg(runs, dataset_mb=5120, engine=engine, test="mpi_only",
                        nodes=n, threads=1, dup_pct=dup)
                base = seq[(5120, dup, engine)]
                rows.append([
                    dup, ENGINE_LABEL[engine], n,
                    f1(a["tp"]), f1(a["tp_sd"]), f1(a["tp_cv"]),
                    f2(a["tp"] / base["tp"]), f1(a["comm_pct"]),
                ])
    write_csv("mpi-only-baseline.csv",
              ["Dup (%)", "Engine", "Nodes", "Throughput (MB/s)", "SD (MB/s)",
               "CV (%)", "Speedup", "Comm. share (%)"],
              rows)

    # ---- strong scaling, 5 GB: pivots ------------------------------------
    for engine, fname, title in (
        ("v2.3.0", "centralized-strong-5gb.csv", "Centralized"),
        ("v4.1.0", "decentralized-strong-5gb.csv", "Decentralized"),
    ):
        rows = []
        for dup in (30, 70):
            for n in (1, 2, 3, 4):
                cells = []
                for k in (1, 2, 4, 8):
                    a = agg(runs, dataset_mb=5120, engine=engine, test="strong",
                            nodes=n, threads=k, dup_pct=dup)
                    cells.append(a)
                rows.append(
                    [dup, n]
                    + [pm(a["tp"], a["tp_sd"]) for a in cells]
                    + [cv_max(*cells)]
                )
        write_csv(fname,
                  ["Dup (%)", "Nodes", "K = 1", "K = 2", "K = 4", "K = 8",
                   "CV max (%)"],
                  rows)

    # ---- strong scaling, per-cell grids at the sizes the body omits ------
    # Chapter 6 tabulates the full node-and-thread grid at 5 GB only (the
    # Tables of @6.4 and @6.5); the four smaller sizes are measured in full
    # but are summarised there at the four reference configurations alone, so
    # Appendix B reports them at the same cell resolution as the 5 GB grid.
    for size, slug in ((100, "100mb"), (500, "500mb"), (1024, "1gb"),
                       (3072, "3gb")):
        rows = []
        for dup in (30, 70):
            for engine in ENGINES:
                for n in (1, 2, 3, 4):
                    cells = []
                    for k in (1, 2, 4, 8):
                        a = agg(runs, dataset_mb=size, engine=engine, test="strong",
                                nodes=n, threads=k, dup_pct=dup)
                        cells.append(a)
                    rows.append(
                        [dup, ENGINE_LABEL[engine], n]
                        + [pm(a["tp"], a["tp_sd"]) for a in cells]
                        + [cv_max(*cells)]
                    )
        write_csv(f"strong-{slug}.csv",
                  ["Dup (%)", "Engine", "Nodes", "K = 1", "K = 2", "K = 4",
                   "K = 8", "CV max (%)"],
                  rows)

    # ---- speedup, 5 GB ---------------------------------------------------
    rows = []
    for dup in (30, 70):
        for n in (1, 2, 3, 4):
            b2 = seq[(5120, dup, "v2.3.0")]
            b4 = seq[(5120, dup, "v4.1.0")]
            c1 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=1, dup_pct=dup)
            c4 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=4, dup_pct=dup)
            c8 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=8, dup_pct=dup)
            d1 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=1, dup_pct=dup)
            d4 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=4, dup_pct=dup)
            d8 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=8, dup_pct=dup)
            # Every engine is shown at the same K grid, each normalised to its
            # own sequential mean; no ratio subtracts two different baselines.
            rows.append([
                dup, n,
                pm(c1["tp"] / b2["tp"], c1["tp_sd"] / b2["tp"], 2),
                pm(c4["tp"] / b2["tp"], c4["tp_sd"] / b2["tp"], 2),
                pm(c8["tp"] / b2["tp"], c8["tp_sd"] / b2["tp"], 2),
                pm(d1["tp"] / b4["tp"], d1["tp_sd"] / b4["tp"], 2),
                pm(d4["tp"] / b4["tp"], d4["tp_sd"] / b4["tp"], 2),
                pm(d8["tp"] / b4["tp"], d8["tp_sd"] / b4["tp"], 2),
                cv_max(c1, c4, c8, d1, d4, d8),
            ])
    write_csv("speedup-5gb.csv",
              ["Dup (%)", "Nodes", "Cent.\nK = 1", "Cent.\nK = 4",
               "Cent.\nK = 8", "Dec.\nK = 1", "Dec.\nK = 4",
               "Dec.\nK = 8", "CV max\n(%)"],
              rows)

    # ---- engine-to-engine ratio at equal configuration, 5 GB --------------
    rows = []
    for dup in (30, 70):
        for n in (1, 2, 3, 4):
            a21 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=1, dup_pct=dup)
            a24 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=4, dup_pct=dup)
            a28 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=8, dup_pct=dup)
            a41 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=1, dup_pct=dup)
            a44 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=4, dup_pct=dup)
            a48 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=8, dup_pct=dup)
            rows.append([
                dup, n,
                pm(a21["tp"], a21["tp_sd"]), pm(a41["tp"], a41["tp_sd"]),
                f2(a41["tp"] / a21["tp"]),
                f2(a44["tp"] / a24["tp"]),
                f2(a48["tp"] / a28["tp"]),
                cv_max(a21, a24, a28, a41, a44, a48),
            ])
    write_csv("engine-ratio-5gb.csv",
              ["Dup (%)", "Nodes", "Centralized K = 1", "Decentralized K = 1",
               "Ratio K = 1", "Ratio K = 4", "Ratio K = 8", "CV max (%)"],
              rows)

    # ---- communication share, 5 GB --------------------------------------
    rows = []
    for dup in (30, 70):
        for n in (1, 2, 3, 4):
            c1 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=1, dup_pct=dup)
            c4 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=4, dup_pct=dup)
            c8 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                     nodes=n, threads=8, dup_pct=dup)
            d1 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=1, dup_pct=dup)
            d4 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=4, dup_pct=dup)
            d8 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                     nodes=n, threads=8, dup_pct=dup)
            rows.append([
                dup, n,
                pm(c1["comm_pct"], c1["comm_pct_sd"]),
                pm(c4["comm_pct"], c4["comm_pct_sd"]),
                pm(c8["comm_pct"], c8["comm_pct_sd"]),
                pm(d1["comm_pct"], d1["comm_pct_sd"]),
                pm(d4["comm_pct"], d4["comm_pct_sd"]),
                pm(d8["comm_pct"], d8["comm_pct_sd"]),
                cv_max(c1, c4, c8, d1, d4, d8, key="comm_pct_cv"),
            ])
    write_csv("comm-5gb.csv",
              ["Dup (%)", "Nodes", "Cent.\nK = 1 (%)",
               "Cent.\nK = 4 (%)", "Cent.\nK = 8 (%)",
               "Dec.\nK = 1 (%)", "Dec.\nK = 4 (%)",
               "Dec.\nK = 8 (%)", "CV max\n(%)"],
              rows)

    # ---- dataset-size sensitivity (N = 4) --------------------------------
    rows = []
    for size in SIZES:
        for dup in (30, 70):
            b4 = seq[(size, dup, "v4.1.0")]
            c1 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=1, dup_pct=dup)
            c4 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=4, dup_pct=dup)
            c8 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=8, dup_pct=dup)
            d1 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=1, dup_pct=dup)
            d4 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=4, dup_pct=dup)
            d8 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=8, dup_pct=dup)
            # Both engines are printed at the same K grid, and the engine gain
            # is a matched-K quotient: decentralized K8 over centralized K8.
            sp = d1["tp"] / b4["tp"]
            rows.append([
                size, dup,
                pm(c1["tp"], c1["tp_sd"]),
                pm(c4["tp"], c4["tp_sd"]),
                pm(c8["tp"], c8["tp_sd"]),
                pm(d1["tp"], d1["tp_sd"]),
                pm(d4["tp"], d4["tp_sd"]),
                pm(d8["tp"], d8["tp_sd"]),
                pm(b4["tp"], b4["tp_sd"]),
                pm(sp, d1["tp_sd"] / b4["tp"], 2),
                f1(d8["tp"] / c8["tp"]),
                cv_max(c1, c4, c8, d1, d4, d8),
            ])
    write_csv("size-sensitivity.csv",
              ["Dataset\n(MB)", "Dup\n(%)", "Centralized\nK = 1",
               "Centralized\nK = 4", "Centralized\nK = 8",
               "Decentralized\nK = 1", "Decentralized\nK = 4",
               "Decentralized\nK = 8", "Decentralized\nsequential",
               "Speedup\nK = 1", "Gain\nK = 8", "CV max\n(%)"],
              rows)

    # ---- weak scaling ----------------------------------------------------
    # The weak-scaling family was executed at fewer node counts as the dataset
    # grows: one node at 5 GB and one or two at 3 GB, because the staging
    # controller cannot hold several copies of the dataset at once (@1.5).  The
    # final column states that breadth on every row so the coverage limit
    # travels with the numbers instead of living only in the prose.  A cell with
    # fewer than three replicates would print as "mean (n = k)" with
    # "n-limited" where its SD, efficiency and CV belong; no cell in the current
    # ledger is in that state, and the rule is encoded so that one could never
    # silently acquire a spread the ledger does not support.
    def weak_cell(a: dict) -> str:
        if a["limited"]:
            return f"{a['tp']:,.1f} (n = {a['n_reps']})"
        return pm(a["tp"], a["tp_sd"])

    rows = []
    for size in SIZES:
        ns = sorted({r["nodes"] for r in runs
                     if r["dataset_mb"] == size and r["test"] == "weak"})
        coverage = f"{ns[0]}" if len(ns) == 1 else f"{ns[0]}\u2013{ns[-1]}"
        for dup in (30, 70):
            base2 = agg(runs, dataset_mb=size, engine="v2.3.0", test="weak",
                        nodes=1, threads=1, dup_pct=dup)
            base4 = agg(runs, dataset_mb=size, engine="v4.1.0", test="weak",
                        nodes=1, threads=1, dup_pct=dup)
            for n in ns:
                a2 = agg(runs, dataset_mb=size, engine="v2.3.0", test="weak",
                         nodes=n, threads=1, dup_pct=dup)
                a4 = agg(runs, dataset_mb=size, engine="v4.1.0", test="weak",
                         nodes=n, threads=1, dup_pct=dup)
                rows.append([
                    size, dup, n,
                    weak_cell(a2),
                    "n-limited" if a2["limited"]
                    else f1(a2["tp"] / base2["tp"] / n * 100),
                    weak_cell(a4),
                    "n-limited" if a4["limited"]
                    else f1(a4["tp"] / base4["tp"] / n * 100),
                    "n-limited" if (a2["limited"] or a4["limited"])
                    else cv_max(a2, a4),
                    coverage,
                ])
    # The four wide columns carry explicit line breaks so an 8 pt header never
    # splits a unit such as "MB/s" across two lines.
    write_csv("weak-scaling.csv",
              ["Dataset\n(MB)", "Dup\n(%)", "Nodes", "Centralized\nMB/s",
               "Centralized\neff. (%)", "Decentralized\nMB/s",
               "Decentralized\neff. (%)", "CV max\n(%)",
               "Nodes\navailable"],
              rows)

    # ---- replicate invariance of the work done ---------------------------
    # Deduplication ratio and unique-chunk count are properties of the input
    # and of the chunk size, not of the run: they must be identical in all
    # three replicates and in both engines, otherwise the paired design breaks.
    for size in SIZES:
        for dup in (30, 70):
            for n in (1, 2, 3, 4):
                for engine in ENGINES:
                    a = agg(runs, dataset_mb=size, engine=engine, test="strong",
                            nodes=n, threads=1, dup_pct=dup)
                    if len({round(r["dedup_ratio"], 6) for r in a["rows"]}) != 1:
                        raise SystemExit(
                            f"dedup ratio varies across replicates: {size} MB "
                            f"dup {dup}% N{n} {engine}")
                    if len({r["unique_chunks"] for r in a["rows"]}) != 1:
                        raise SystemExit(
                            f"unique count varies across replicates: {size} MB "
                            f"dup {dup}% N{n} {engine}")

    # ---- deduplication ratio --------------------------------------------
    rows = []
    for size in SIZES:
        for dup in (30, 70):
            vals = []
            for n in (1, 2, 3, 4):
                a = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                        nodes=n, threads=1, dup_pct=dup)
                vals.append(f3(a["dedup"]))
            rows.append([size, dup] + vals)
    write_csv("dedup-ratio.csv",
              ["Dataset (MB)", "Dup (%)", "N = 1", "N = 2", "N = 3", "N = 4"],
              rows)

    # ---- index working set ----------------------------------------------
    rows = []
    for size in SIZES:
        for dup in (30, 70):
            for n in (1, 2, 3, 4):
                a = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                        nodes=n, threads=1, dup_pct=dup)
                per_rank = a["unique"] / n
                dht_bytes = per_rank * 32
                rows.append([
                    size, dup, n, f"{int(round(per_rank)):,}",
                    f2(dht_bytes / (1024 * 1024)),
                    f1(dht_bytes / L3_BYTES * 100),
                    "Yes" if dht_bytes <= L3_BYTES else "No",
                ])
    write_csv("working-set.csv",
              ["Dataset (MB)", "Dup (%)", "Nodes", "Unique digests / rank",
               "Digest bytes (MB)", "Share of 8 MB L3 (%)", "Cache-resident"],
              rows)

    # ---- Welch t-tests: engine comparison at N = 4, K = 4 ---------------
    tests = []
    for size in SIZES:
        for dup in (30, 70):
            a = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                    nodes=4, threads=4, dup_pct=dup)
            b = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                    nodes=4, threads=4, dup_pct=dup)
            xs = [r["throughput_mbps"] for r in a["rows"]]
            ys = [r["throughput_mbps"] for r in b["rows"]]
            t, df, p = welch(xs, ys)
            tests.append({"size": size, "dup": dup, "t": t, "df": df, "p": p,
                          "a": mean(xs), "b": mean(ys)})
    adjusted = holm([x["p"] for x in tests])
    rows = []
    for x, pa in zip(tests, adjusted):
        rows.append([
            x["size"], x["dup"], f1(x["a"]), f1(x["b"]),
            f2(x["t"]), f1(x["df"]),
            "< 0.001" if x["p"] < 0.001 else f3(x["p"]),
            "< 0.001" if pa < 0.001 else f3(pa),
            "Reject H0" if pa < 0.05 else "Retain H0",
        ])
    write_csv("welch-tests.csv",
              ["Dataset (MB)", "Dup (%)", "Centralized mean", "Decentralized mean",
               "t", "df", "p", "p (Holm)", "Decision"],
              rows)

    # ---- per-cell coefficient of variation, one companion grid per table --
    # The body prints mean +- SD in every cell and one row-wide CV so each grid
    # stays legible at 8 pt.  These companions carry the CV of each individual
    # cell, computed from the same three replicates, so a reader can check any
    # cell's dispersion without deriving it, and the values are regenerated by
    # this script from data/ like every other table.  A cell that holds fewer
    # than three replicates is marked n-limited rather than given a CV.
    def cv_of(a: dict, key: str = "tp_cv") -> str:
        return "n-limited" if a["limited"] else f2(a[key])

    def ratio_cv(num: dict, den: dict) -> str:
        """CV of the per-replicate quotient, not a quotient of two CVs."""
        n = {r["rep"]: r["throughput_mbps"] for r in num["rows"]}
        d = {r["rep"]: r["throughput_mbps"] for r in den["rows"]}
        vals = [n[k] / d[k] for k in sorted(set(n) & set(d))]
        if len(vals) < 2:
            return "n-limited"
        return f2(sd(vals) / mean(vals) * 100)

    for engine, fname in (("v2.3.0", "centralized-strong-5gb-cv.csv"),
                          ("v4.1.0", "decentralized-strong-5gb-cv.csv")):
        rows = []
        for dup in (30, 70):
            for n in (1, 2, 3, 4):
                cells = [agg(runs, dataset_mb=5120, engine=engine, test="strong",
                             nodes=n, threads=k, dup_pct=dup)
                         for k in (1, 2, 4, 8)]
                rows.append([dup, n] + [cv_of(a) for a in cells])
        write_csv(fname,
                  ["Dup (%)", "Nodes", "K = 1", "K = 2", "K = 4", "K = 8"],
                  rows)

    rows = []
    for dup in (30, 70):
        for n in (1, 2, 3, 4):
            a21 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=1, dup_pct=dup)
            a24 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=4, dup_pct=dup)
            a28 = agg(runs, dataset_mb=5120, engine="v2.3.0", test="strong",
                      nodes=n, threads=8, dup_pct=dup)
            a41 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=1, dup_pct=dup)
            a44 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=4, dup_pct=dup)
            a48 = agg(runs, dataset_mb=5120, engine="v4.1.0", test="strong",
                      nodes=n, threads=8, dup_pct=dup)
            rows.append([
                dup, n, cv_of(a21), cv_of(a41),
                ratio_cv(a41, a21), ratio_cv(a44, a24), ratio_cv(a48, a28),
            ])
    write_csv("engine-ratio-5gb-cv.csv",
              ["Dup (%)", "Nodes", "Centralized\nK = 1", "Decentralized\nK = 1",
               "Ratio\nK = 1", "Ratio\nK = 4", "Ratio\nK = 8"],
              rows)

    rows = []
    for size in SIZES:
        for dup in (30, 70):
            b4 = seq[(size, dup, "v4.1.0")]
            c1 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=1, dup_pct=dup)
            c4 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=4, dup_pct=dup)
            c8 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                     nodes=4, threads=8, dup_pct=dup)
            d1 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=1, dup_pct=dup)
            d4 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=4, dup_pct=dup)
            d8 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                     nodes=4, threads=8, dup_pct=dup)
            rows.append([
                size, dup,
                cv_of(c1), cv_of(c4), cv_of(c8),
                cv_of(d1), cv_of(d4), cv_of(d8),
                cv_of(b4), ratio_cv(d1, b4),
            ])
    write_csv("size-sensitivity-cv.csv",
              ["Dataset\n(MB)", "Dup\n(%)", "Cent.\nK = 1",
               "Cent.\nK = 4", "Cent.\nK = 8",
               "Dec.\nK = 1", "Dec.\nK = 4",
               "Dec.\nK = 8", "Dec.\nsequential",
               "Speedup\nK = 1"],
              rows)

    rows = []
    for size in SIZES:
        ns = sorted({r["nodes"] for r in runs
                     if r["dataset_mb"] == size and r["test"] == "weak"})
        coverage = f"{ns[0]}" if len(ns) == 1 else f"{ns[0]}\u2013{ns[-1]}"
        for dup in (30, 70):
            for n in ns:
                a2 = agg(runs, dataset_mb=size, engine="v2.3.0", test="weak",
                         nodes=n, threads=1, dup_pct=dup)
                a4 = agg(runs, dataset_mb=size, engine="v4.1.0", test="weak",
                         nodes=n, threads=1, dup_pct=dup)
                rows.append([size, dup, n, cv_of(a2), cv_of(a4), coverage])
    write_csv("weak-scaling-cv.csv",
              ["Dataset\n(MB)", "Dup\n(%)", "Nodes", "Centralized",
               "Decentralized", "Nodes\navailable"],
              rows)

    # ---- console summary -------------------------------------------------
    print(f"runs: {len(runs)}  engine pairs: {pairs}")
    print("\nanchor values used in the text")
    for size in SIZES:
        for dup in (70, 30):
            b4 = seq[(size, dup, "v4.1.0")]
            a41 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                      nodes=4, threads=1, dup_pct=dup)
            a48 = agg(runs, dataset_mb=size, engine="v4.1.0", test="strong",
                      nodes=4, threads=8, dup_pct=dup)
            c48 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                      nodes=4, threads=8, dup_pct=dup)
            c41 = agg(runs, dataset_mb=size, engine="v2.3.0", test="strong",
                      nodes=4, threads=1, dup_pct=dup)
            print(
                f"  {size:5d} MB dup{dup}: seq4 {b4['tp']:7.1f} | "
                f"v4 N4K1 {a41['tp']:7.1f} (x{a41['tp']/b4['tp']:.2f}) | "
                f"v4 N4K8 {a48['tp']:7.1f} | v2 N4K8 {c48['tp']:6.1f} | "
                f"gain {a48['tp']/c48['tp']:6.1f}x | v2 N4K1 comm {c41['comm_pct']:.1f}% | "
                f"v4 N4K1 comm {a41['comm_pct']:.1f}%"
            )
    print("\ntables written to", TABLES)


if __name__ == "__main__":
    main()
