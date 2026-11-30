#!/usr/bin/env python3
"""Render every data figure in the revised thesis from ``thesis-data/runs.csv``.

Charts are regenerated from the fair-benchmark campaign only; no image is
carried over from any superseded campaign.  Each chart is drawn at 200 dpi
with a serif family so it matches the body text of the manuscript.

Run with the project-local interpreter:
    .tools/venv/bin/python Thesis-Final/scripts/build_figures.py
"""

from __future__ import annotations

import csv
import os
import statistics as st
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNS = os.path.join(ROOT, "Thesis-Final", "thesis-data", "runs.csv")
OUT = os.path.join(ROOT, "Thesis-Final", "chapter", "06", "figures")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "DejaVu Serif", "Times New Roman"],
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
})

C = {
    "centralized": "#a24b4b",
    "decentralized": "#2f5d8a",
    "decentralized2": "#4f8f6f",
    "decentralized3": "#8a6d3b",
    "ideal": "#888888",
}
MARKERS = ["o", "s", "^", "D"]

rows: list[dict] = []
with open(RUNS, newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        rows.append({
            "size": int(r["dataset_mb"]),
            "engine": r["engine"],
            "test": r["test"],
            "n": int(r["nodes"]),
            "k": int(r["threads"]),
            "dup": int(r["dup_pct"]),
            "tp": float(r["throughput_mbps"]),
            "comm": float(r["comm_seconds"]),
            "total": float(r["total_seconds"]),
        })

SIZES = [100, 500, 1024, 3072, 5120]


def agg(size, engine, test, n, k, dup, field="tp"):
    vals = [r[field] for r in rows
            if r["size"] == size and r["engine"] == engine and r["test"] == test
            and r["n"] == n and r["k"] == k and r["dup"] == dup]
    if not vals:
        return None
    return (st.mean(vals), st.stdev(vals) if len(vals) > 1 else 0.0)


def comm_pct(size, engine, test, n, k, dup):
    sel = [r for r in rows
           if r["size"] == size and r["engine"] == engine and r["test"] == test
           and r["n"] == n and r["k"] == k and r["dup"] == dup]
    if not sel:
        return None
    return st.mean([r["comm"] / r["total"] * 100 for r in sel])


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", os.path.relpath(path, ROOT))


# 1 -- MPI-only baseline ---------------------------------------------------
def fig_mpi_only():
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    for (engine, dup), color, marker, style in [
        (("v2.3.0", 30), C["centralized"], "o", "-"),
        (("v2.3.0", 70), C["centralized"], "s", "--"),
        (("v4.1.0", 30), C["decentralized"], "^", "-"),
        (("v4.1.0", 70), C["decentralized"], "D", "--"),
    ]:
        ns = [2, 3, 4]
        ys = [agg(5120, engine, "mpi_only", n, 1, dup)[0] for n in ns]
        ax.plot(ns, ys, marker=marker, color=color, linestyle=style,
                linewidth=1.3, markersize=4,
                label=f"{'Centralized' if engine == 'v2.3.0' else 'Decentralized'} {dup}%")
    ax.set_yscale("log")
    ax.set_xlabel("Nodes (N)")
    ax.set_ylabel("Throughput (MB/s, log scale)")
    ax.set_xticks([2, 3, 4])
    ax.legend(frameon=False, fontsize=7)
    save(fig, "mpi-only-baseline.png")


# 3/4 -- strong scaling ----------------------------------------------------
def fig_strong(engine, name, dup):
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    for i, k in enumerate([1, 2, 4, 8]):
        ns = [1, 2, 3, 4]
        ys = [agg(5120, engine, "strong", n, k, dup)[0] for n in ns]
        ax.plot(ns, ys, marker=MARKERS[i], linewidth=1.3, markersize=4,
                label=f"K = {k}",
                color=[C["decentralized"], C["decentralized2"],
                       C["decentralized3"], C["centralized"]][i])
    ax.set_xlabel("Nodes (N)")
    ax.set_ylabel("Throughput (MB/s)")
    ax.set_xticks([1, 2, 3, 4])
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, ncol=2, fontsize=7)
    save(fig, name)


# 5 -- speedup -------------------------------------------------------------
def fig_speedup():
    fig, ax = plt.subplots(figsize=(5.2, 3.1))
    ns = [1, 2, 3, 4]
    ax.plot(ns, ns, linestyle=":", color=C["ideal"], linewidth=1.0,
            label="Ideal (S = N)")
    series = [
        ("v2.3.0", 1, "Centralized, K = 1", C["centralized"], "o", "-"),
        ("v4.1.0", 1, "Decentralized, K = 1", C["decentralized"], "s", "-"),
        ("v4.1.0", 4, "Decentralized, K = 4", C["decentralized2"], "^", "--"),
        ("v4.1.0", 8, "Decentralized, K = 8", C["decentralized3"], "D", "--"),
    ]
    for engine, k, label, color, marker, style in series:
        ys = []
        for n in ns:
            base = agg(5120, engine, "sequential", 1, 1, 70)[0]
            ys.append(agg(5120, engine, "strong", n, k, 70)[0] / base)
        ax.plot(ns, ys, marker=marker, color=color, linestyle=style,
                linewidth=1.3, markersize=4, label=label)
    ax.set_xlabel("Nodes (N)")
    ax.set_ylabel("Speedup relative to own sequential baseline")
    ax.set_xticks(ns)
    ax.set_ylim(0, 12)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    save(fig, "speedup-5gb.png")


# 6 -- communication share -------------------------------------------------
def fig_comm():
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    ns = [1, 2, 3, 4]
    for engine, k, label, color, marker, style in [
        ("v2.3.0", 1, "Centralized, K = 1", C["centralized"], "o", "-"),
        ("v4.1.0", 1, "Decentralized, K = 1", C["decentralized"], "s", "-"),
        ("v4.1.0", 4, "Decentralized, K = 4", C["decentralized2"], "^", "--"),
    ]:
        ys = [comm_pct(5120, engine, "strong", n, k, 70) for n in ns]
        ax.plot(ns, ys, marker=marker, color=color, linestyle=style,
                linewidth=1.3, markersize=4, label=label)
    ax.set_xlabel("Nodes (N)")
    ax.set_ylabel("Communication share of runtime (%)")
    ax.set_xticks(ns)
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=7)
    save(fig, "comm-overhead.png")


# 7 -- dataset-size sensitivity -------------------------------------------
def fig_size():
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    for engine, k, label, color, marker, style in [
        ("v2.3.0", 4, "Centralized, N=4, K=4", C["centralized"], "o", "-"),
        ("v4.1.0", 1, "Decentralized, N=4, K=1", C["decentralized"], "s", "-"),
        ("v4.1.0", 4, "Decentralized, N=4, K=4", C["decentralized2"], "^", "--"),
        ("v4.1.0", 8, "Decentralized, N=4, K=8", C["decentralized3"], "D", "--"),
    ]:
        ys = [agg(s, engine, "strong", 4, k, 70)[0] for s in SIZES]
        ax.plot(SIZES, ys, marker=marker, color=color, linestyle=style,
                linewidth=1.3, markersize=4, label=label)
    ax.set_xscale("log")
    ax.set_xticks(SIZES)
    ax.set_xticklabels([str(s) for s in SIZES])
    ax.set_xlabel("Dataset size (MB, log scale)")
    ax.set_ylabel("Throughput (MB/s)")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    save(fig, "size-sensitivity.png")


# 8 -- weak scaling --------------------------------------------------------
WEAK_SIZES = [(100, "100 MB"), (500, "500 MB"), (1024, "1 GB"),
              (3072, "3 GB"), (5120, "5 GB")]


def fig_weak():
    # One series per dataset size, one panel per engine: the coverage limit
    # (1 GB reaches four nodes, 3 GB two, 5 GB one) must be visible as such.
    fig, axes = plt.subplots(1, 2, figsize=(5.8, 2.6), sharey=True)
    shades = plt.cm.viridis([0.15, 0.35, 0.55, 0.75, 0.95])
    for ax, engine, title in ((axes[0], "v2.3.0", "Centralized"),
                              (axes[1], "v4.1.0", "Decentralized")):
        for i, (size, label) in enumerate(WEAK_SIZES):
            ns = sorted({r["n"] for r in rows
                         if r["size"] == size and r["engine"] == engine
                         and r["test"] == "weak" and r["dup"] == 70 and r["k"] == 1})
            ys = [agg(size, engine, "weak", n, 1, 70)[0] / n for n in ns]
            ax.plot(ns, ys, marker=["o", "s", "^", "D", "v"][i], linewidth=0.9,
                    markersize=3.6,
                    color=shades[i], label=label)
        ax.set_title(title, fontsize=8.5)
        ax.set_xlabel("Nodes (N)")
        ax.set_xticks([1, 2, 3, 4])
        ax.set_xlim(0.7, 4.3)
        ax.set_yscale("log")
        ax.set_ylim(4, 600)
    axes[0].set_ylabel("Per-node throughput (MB/s, log scale)")
    axes[1].legend(frameon=False, fontsize=6.5, loc="lower left", title="Dataset",
                   title_fontsize=6.5)
    save(fig, "weak-scaling.png")


# 9 -- throughput heatmap --------------------------------------------------
def fig_heatmap():
    ns = [1, 2, 3, 4]
    ks = [1, 2, 4, 8]
    grid = [[agg(5120, "v4.1.0", "strong", n, k, 70)[0] for n in ns] for k in ks]
    fig, ax = plt.subplots(figsize=(4.6, 2.9))
    im = ax.imshow(grid, cmap="Blues", aspect="auto")
    ax.set_xticks(range(len(ns)))
    ax.set_xticklabels([f"N={n}" for n in ns])
    ax.set_yticks(range(len(ks)))
    ax.set_yticklabels([f"K={k}" for k in ks])
    ax.grid(False)
    for i in range(len(ks)):
        for j in range(len(ns)):
            val = grid[i][j]
            ax.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if val > 2000 else "black")
    ax.set_xlabel("Nodes")
    ax.set_ylabel("Threads per node")
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, label="MB/s")
    save(fig, "heatmap-5gb.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_mpi_only()
    fig_strong("v2.3.0", "strong-centralized.png", 70)
    fig_strong("v4.1.0", "strong-decentralized.png", 70)
    fig_speedup()
    fig_comm()
    fig_size()
    fig_weak()
    fig_heatmap()
    print("figures written to", os.path.relpath(OUT, ROOT))
