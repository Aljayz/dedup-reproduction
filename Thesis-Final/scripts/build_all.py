#!/usr/bin/env python3
"""Rebuild every data artifact the thesis prints, from the raw ledger, in one go.

    python3 Thesis-Final/scripts/build_all.py             # reuse the project venv
    python3 Thesis-Final/scripts/build_all.py --clean     # delete generated files first
    python3 Thesis-Final/scripts/build_all.py --venv /tmp/fresh

Steps:

1. ensure the project-local virtual environment (``<root>/.tools/venv``) exists
   and holds exactly the versions pinned in ``scripts/requirements.txt``;
2. run ``scripts/build_dataset.py`` -> ``thesis-data/runs.csv`` and the 22
   aggregated table CSVs that Chapter 6 and Appendix B include (17 mean/SD
   tables plus five per-cell CV companion grids);
3. run ``scripts/build_figures.py`` -> the 8 Chapter 6 data charts;
4. run ``scripts/build_diagrams.py`` -> the 14 authored Graphviz ``.dot``
   sources and the SVG each one renders to (the ``dot`` binary must be on PATH);
5. verify that every table, chart and diagram the manuscript includes is present
   and was written by this run, that no retired campaign label or number survives
   in a generated artifact, and print the anchor values the plan quoted, flagging
   every disagreement rather than forcing the numbers to match.

Exit status is 0 when all hard checks pass.  Anchor disagreements are reported
as warnings (the plan's figures are the suspect ones), and ``--strict-anchors``
turns them into a failure for use in CI.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import statistics as st
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
THESIS = HERE.parent
ROOT = THESIS.parent
DATA = ROOT / "data"
OUT = THESIS / "thesis-data"
TABLES = OUT / "tables"
RUNS = OUT / "runs.csv"
CH06 = THESIS / "chapter" / "06"
FIGURES = CH06 / "figures"
REQUIREMENTS = HERE / "requirements.txt"

TABLES_EXPECTED = [
    "centralized-strong-5gb.csv",
    "comm-5gb.csv",
    "coverage.csv",
    "decentralized-strong-5gb.csv",
    "dedup-ratio.csv",
    "engine-ratio-5gb.csv",
    "mpi-only-baseline.csv",
    "sequential-baseline.csv",
    "size-sensitivity.csv",
    "speedup-5gb.csv",
    "strong-100mb.csv",
    "strong-1gb.csv",
    "strong-3gb.csv",
    "strong-500mb.csv",
    "weak-scaling.csv",
    "welch-tests.csv",
    "working-set.csv",
    "centralized-strong-5gb-cv.csv",
    "decentralized-strong-5gb-cv.csv",
    "engine-ratio-5gb-cv.csv",
    "size-sensitivity-cv.csv",
    "weak-scaling-cv.csv",
]

RETIRED = [
    # Scoped case-sensitivity: the retired labels were capitalised ("Test A"),
    # so ordinary prose such as "and test a different proposition" must not trip
    # the check.
    (r"(?-i:\bPhase\s+[A-E]\b)", "Phase A-E label"),
    (r"(?-i:\bTests?\s+[A-E]\b)", "Test A-E label"),
    (r"statistically\s+significant", "significance phrasing"),
    (r"\b175\.9\b", "retired 175.9x gain"),
    (r"\b156\s*[x\u00d7]\b", "retired 156x reduction"),
    (r"655,?360\s+seeks", "retired 655,360 seeks"),
    (r"\b10\s*GB\b", "retired 10 GB dataset"),
    (r"\bN\s*=\s*9\b", "retired N = 9"),
    (r"dual[-\s]orchestrator", "retired dual-orchestrator"),
    (r"random[-\s]read", "retired random-read variant"),
    (r"\bv4\.0\b|\bv400\b", "retired engine version 4.0/400"),
]

failures: list[str] = []
warnings: list[str] = []


def say(text: str = "") -> None:
    print(text, flush=True)


def fail(msg: str) -> None:
    failures.append(msg)
    say(f"FAIL  {msg}")


def ok(msg: str) -> None:
    say(f"ok    {msg}")


def warn(msg: str) -> None:
    warnings.append(msg)
    say(f"WARN  {msg}")


# ---------------------------------------------------------------- environment
def venv_python(venv: Path) -> Path | None:
    for rel in ("bin/python", "Scripts/python.exe"):
        candidate = venv / rel
        if candidate.exists():
            return candidate
    return None


def pinned() -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, version = line.partition("==")
        pins[name.strip()] = version.strip()
    return pins


def installed(python: Path, names: list[str]) -> dict[str, str] | None:
    probe = (
        "import json, importlib.metadata as m\n"
        f"names = {names!r}\n"
        "try:\n"
        "    print(json.dumps({n: m.version(n) for n in names}))\n"
        "except Exception:\n"
        "    raise SystemExit(1)\n"
    )
    res = subprocess.run([str(python), "-c", probe], capture_output=True, text=True)
    if res.returncode != 0:
        return None
    import json

    return json.loads(res.stdout)


def ensure_venv(venv: Path) -> Path:
    python = venv_python(venv)
    if python is None:
        say(f"[venv] creating {venv.relative_to(ROOT) if venv.is_relative_to(ROOT) else venv}")
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        python = venv_python(venv)
        if python is None:
            raise SystemExit(f"could not create a virtual environment at {venv}")

    pins = pinned()
    have = installed(python, sorted(pins))
    if have == pins:
        ok(f"venv {python} holds the pinned versions in scripts/requirements.txt")
        return python

    missing = {
        name: (have or {}).get(name, "absent") for name, version in pins.items()
        if (have or {}).get(name) != version
    }
    say(f"[venv] installing pinned requirements ({len(missing)} to change)")
    res = subprocess.run(
        [str(python), "-m", "pip", "install", "--disable-pip-version-check",
         "--no-input", "--quiet", "-r", str(REQUIREMENTS)],
    )
    if res.returncode != 0:
        fail("pip could not install scripts/requirements.txt; the pipeline needs "
             "network access once, or a pre-populated venv")
        raise SystemExit(1)
    have = installed(python, sorted(pins))
    if have != pins:
        fail(f"venv does not match the pins: {sorted(set(pins) - set(have or {}))}")
        raise SystemExit(1)
    ok("venv populated from scripts/requirements.txt")
    return python


# ---------------------------------------------------------------- generation
def run_script(python: Path, script: Path) -> None:
    say(f"[run] {script.relative_to(ROOT)}")
    started = time.time()
    res = subprocess.run([str(python), str(script)], cwd=str(ROOT), text=True)
    if res.returncode != 0:
        fail(f"{script.name} exited {res.returncode}")
        raise SystemExit(1)
    ok(f"{script.name} finished in {time.time() - started:.1f}s")


def diagram_pairs() -> list[tuple[Path, Path]]:
    """Every authored ``.dot`` with the SVG it renders to (sibling ``figures/``)."""
    return [(dot, dot.parent.parent / "figures" / (dot.stem + ".svg"))
            for dot in sorted(THESIS.rglob("*.dot"))]


def clean() -> None:
    removed = 0
    for path in [RUNS, *TABLES.glob("*.csv"), *FIGURES.glob("*.png"),
                 *(svg for _, svg in diagram_pairs())]:
        if path.exists():
            path.unlink()
            removed += 1
    say(f"[clean] removed {removed} generated files")


# ---------------------------------------------------------------- verification
def read_runs() -> list[dict[str, str]]:
    with RUNS.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def manuscript_tables() -> set[str]:
    names: set[str] = set()
    for path in THESIS.rglob("*.typ"):
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r'(?:datatable|sizetable)\("([^"]+)"', text):
            names.add(Path(name).name)
    return names


def manuscript_charts() -> set[str]:
    names: set[str] = set()
    for path in CH06.rglob("*.typ"):
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r'image\("figures/([^"\s]+)"', text):
            if name.lower().endswith(".png"):
                names.add(name)
    return names


def manuscript_diagrams() -> set[str]:
    """Basenames of every SVG the manuscript includes from any chapter."""
    names: set[str] = set()
    for path in THESIS.rglob("*.typ"):
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r'image\("figures/([^"\s]+)"', text):
            if name.lower().endswith(".svg"):
                names.add(Path(name).name)
    return names


def scan_retired() -> None:
    hits: list[str] = []
    for path in sorted(TABLES.glob("*.csv")):
        text = path.read_text(encoding="utf-8")
        for pattern, label in RETIRED:
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(f"{path.name}: {label}")
    for path in (HERE / "build_dataset.py", HERE / "build_figures.py"):
        text = path.read_text(encoding="utf-8")
        for pattern, label in RETIRED:
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(f"{path.name}: {label}")
    # The manuscript itself: a retired number cannot hide in a paragraph while
    # the generated tables are clean.
    for path in sorted(THESIS.rglob("*.typ")):
        text = path.read_text(encoding="utf-8")
        for pattern, label in RETIRED:
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(f"{path.relative_to(THESIS)}: {label}")
    if hits:
        fail("retired campaign text in generated artifacts: " + "; ".join(hits))
    else:
        ok("no Phase A-E label, retired number, or significance phrasing in the "
           "manuscript, the generated tables, or the scripts that write them")


def table_integrity() -> None:
    cols = {
        "weak-scaling.csv": 9,
        "coverage.csv": 8,
        "welch-tests.csv": 9,
    }
    for name in TABLES_EXPECTED:
        path = TABLES / name
        if not path.exists():
            fail(f"missing table {name}")
            continue
        with path.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        if not rows:
            fail(f"empty table {name}")
            continue
        width = cols.get(name, len(rows[0]))
        bad = [i for i, row in enumerate(rows[1:], start=2) if len(row) != width]
        if bad:
            fail(f"{name}: {len(bad)} row(s) do not have {width} columns "
                 f"(first at line {bad[0]})")
    if len([p for p in TABLES.glob("*.csv")]) != len(TABLES_EXPECTED):
        fail("the tables directory holds files the pipeline does not define")
    ok(f"{len(TABLES_EXPECTED)} tables present and rectangular")


REP_DIR = re.compile(r"n(\d+)_k(\d+)_(\d+)_rep(\d+)$")
FAMILIES = ("weak", "strong", "hybrid", "mpi_only", "sequential")


def raw_replicate_report(rows: list[dict[str, str]]) -> None:
    """Count replicates from the per-run result.json files, not from the ledger.

    The ledger is itself generated from these files, so an assertion that reads
    only runs.csv cannot detect a stale or truncated ledger. This walks data/
    directly, groups by (family, engine, size, N, K, dup) and requires the exact
    replicate set {1, 2, 3} in every cell. It also derives the weak-scaling node
    coverage from the same files, so the manuscript's coverage statement is
    checked against the tree rather than restated.
    """
    cells: dict[tuple, set[int]] = defaultdict(set)
    for path in DATA.glob("fair_benchmarks_*/**/*/*/result.json"):
        parts = path.parts
        family = next((p for p in parts if p in FAMILIES), None)
        size_dir = next((p for p in parts if re.fullmatch(r"\d+MB", p)), None)
        engine = next((p for p in parts if p.startswith("v")), None)
        match = REP_DIR.match(path.parent.name)
        if not (family and size_dir and engine and match):
            continue
        nodes, threads, dup, rep = map(int, match.groups())
        size = int(size_dir[:-2])
        cells[(family, engine, size, nodes, threads, dup)].add(rep)

    incomplete = {k: sorted(v) for k, v in cells.items() if v != {1, 2, 3}}
    if incomplete:
        sample = "; ".join(f"{k}: {v}" for k, v in list(incomplete.items())[:5])
        fail(f"{len(incomplete)} raw cell(s) do not hold replicates 1-3 ({sample})")
    else:
        ok(f"raw data: all {len(cells)} cells hold exactly 3 replicates (reps 1-3)")

    weak = {k: v for k, v in cells.items() if k[0] == "weak"}
    raw_weak_runs = sum(len(v) for v in weak.values())
    ledger_weak_runs = sum(1 for r in rows if r["test"] == "weak")
    if raw_weak_runs != ledger_weak_runs:
        fail(f"weak-scaling raw files hold {raw_weak_runs} runs but runs.csv holds "
             f"{ledger_weak_runs}")
    else:
        ok(f"weak-scaling raw files and runs.csv agree on {raw_weak_runs} runs")

    coverage: dict[int, set[int]] = defaultdict(set)
    for (_, _, size, nodes, threads, _dup) in weak:
        if threads == 1:
            coverage[size].add(nodes)
    expected = {100: {1, 2, 3, 4}, 500: {1, 2, 3, 4}, 1024: {1, 2, 3, 4},
                3072: {1, 2}, 5120: {1}}
    if dict(coverage) != expected:
        fail(f"weak-scaling node coverage {dict(coverage)} differs from {expected}")
    say("      raw weak-scaling coverage (tabulated cells run at K = 1):")
    for size in sorted(coverage):
        nodes = sorted(coverage[size])
        tab = [k for k in weak if k[2] == size and k[4] == 1]
        say(f"        {size:>4} MB  N = {', '.join(map(str, nodes)):<9}"
            f"  cells {len(tab):>3}  runs {sum(len(weak[k]) for k in tab):>3}"
            f"  replicates {min(len(weak[k]) for k in tab)}")
    say("      every retained node count carries all thread and duplication cells,"
        " each with three replicates; the limit is node breadth")


def coverage_report(rows: list[dict[str, str]]) -> None:
    reps: dict[tuple, int] = defaultdict(int)
    for row in rows:
        key = (row["dataset_mb"], row["engine"], row["test"], row["nodes"],
               row["threads"], row["dup_pct"])
        reps[key] += 1
    short = {k: v for k, v in reps.items() if v < 3}
    if short:
        warn(f"{len(short)} cell(s) have fewer than 3 replicates and are printed "
             "n-limited with no SD or CV")
    else:
        ok("every one of the 1,230 engine cells holds its 3 replicates")

    weak = defaultdict(set)
    for row in rows:
        if row["test"] == "weak":
            weak[int(row["dataset_mb"])].add(int(row["nodes"]))
    limits = ", ".join(
        f"{size} MB: N = {min(ns)}" + ("" if len(ns) == 1 else f"-{max(ns)}")
        for size, ns in sorted(weak.items())
    )
    say(f"      weak-scaling node coverage  {limits}")
    say("      the coverage limit is node breadth, not replication: the 5 GB and")
    say("      3 GB rows carry measured SD/CV from their three runs and state the")
    say("      node counts in the 'Nodes available' column of weak-scaling.csv")


def anchor_values(rows: list[dict[str, str]]) -> dict[str, tuple[float, float]]:
    tp: dict[tuple, list[float]] = defaultdict(list)
    comm: dict[tuple, list[float]] = defaultdict(list)
    for row in rows:
        key = (int(row["dataset_mb"]), row["engine"], row["test"],
               int(row["nodes"]), int(row["threads"]), int(row["dup_pct"]))
        tp[key].append(float(row["throughput_mbps"]))
        total = float(row["total_seconds"])
        comm[key].append(float(row["comm_seconds"]) / total * 100 if total else 0.0)

    def mean(key):
        return st.mean(tp[key])

    def cv(key):
        vals = tp[key]
        return st.stdev(vals) / st.mean(vals) * 100 if len(vals) > 1 and st.mean(vals) else 0.0

    sizes = (100, 500, 1024, 3072, 5120)
    speedup, efficiency = [], []
    for size in sizes:
        for dup in (30, 70):
            sp = mean((size, "v4.1.0", "strong", 4, 1, dup)) / mean(
                (size, "v4.1.0", "sequential", 1, 1, dup))
            speedup.append((size, dup, sp))
            efficiency.append((size, dup, sp / 4 * 100))

    ratio = []
    for size in sizes:
        for dup in (30, 70):
            ratio.append((
                size, dup,
                mean((size, "v4.1.0", "strong", 4, 4, dup))
                / mean((size, "v2.3.0", "strong", 4, 4, dup)),
            ))

    v2_tp, v2_comm = [], []
    for row in rows:
        if (row["engine"] == "v2.3.0" and row["test"] == "strong"
                and int(row["nodes"]) >= 2):
            v2_tp.append(float(row["throughput_mbps"]))
            total = float(row["total_seconds"])
            v2_comm.append(float(row["comm_seconds"]) / total * 100)
    # The 5 GB scoped claims in 6.4/7.1 are means per configuration, matching
    # the tables; the all-size claim in 6.4 is explicitly about every run.
    v2_tp_5gb_34 = [mean(k) for k in tp
                    if k[0] == 5120 and k[1] == "v2.3.0"
                    and k[2] == "strong" and k[3] >= 3]
    v2_comm_5gb_2 = [st.mean(comm[k]) for k in comm
                     if k[0] == 5120 and k[1] == "v2.3.0"
                     and k[2] == "strong" and k[3] >= 2]

    cvs = []
    for engine in ("v2.3.0", "v4.1.0"):
        for k in (1, 2, 4, 8):
            for dup in (30, 70):
                cvs.append(cv((5120, engine, "strong", 4, k, dup)))

    big = [row for row in speedup if row[0] >= 500]
    big_eff = [row for row in efficiency if row[0] >= 500]
    return {
        "speedup": (min(x[2] for x in big), max(x[2] for x in big)),
        "speedup_5gb": (min(x[2] for x in speedup if x[0] == 5120),
                        max(x[2] for x in speedup if x[0] == 5120)),
        "efficiency": (min(x[2] for x in big_eff), max(x[2] for x in big_eff)),
        "efficiency_5gb": (min(x[2] for x in efficiency if x[0] == 5120),
                           max(x[2] for x in efficiency if x[0] == 5120)),
        "ratio": (min(x[2] for x in ratio), max(x[2] for x in ratio)),
        "ratio_5gb": (min(x[2] for x in ratio if x[0] == 5120),
                      max(x[2] for x in ratio if x[0] == 5120)),
        "v2_tp": (min(v2_tp), max(v2_tp)),
        "v2_comm": (min(v2_comm), max(v2_comm)),
        "v2_tp_5gb_34": (min(v2_tp_5gb_34), max(v2_tp_5gb_34)),
        "v2_comm_5gb_2": (min(v2_comm_5gb_2), max(v2_comm_5gb_2)),
        "cv_max": (min(cvs), max(cvs)),
        "speedup_rows": speedup,
        "efficiency_rows": efficiency,
    }


def ratio_check(rows: list[dict[str, str]]) -> tuple[int, set[str]]:
    """Verify every cross-engine ratio against a same-K pair of measured cells.

    The registry below is the manuscript's complete set of cross-engine ratio
    claims outside the generated tables: every entry names the file, the exact
    printed token, and the two same-K cells from which it is computed.  The
    table-level checks cover every ratio printed in engine-ratio-5gb.csv and
    the Gain column of size-sensitivity.csv.  Payload-volume ratios (5,120 MB
    against 6.9-12.8 MB) are not cell ratios and have no K; they are excluded
    deliberately and are identified in the inventory.
    """
    def mean_tp(size: int, engine: str, nodes: int, k: int, dup: int,
                test: str = "strong") -> float:
        vals = [float(r["throughput_mbps"]) for r in rows
                if int(r["dataset_mb"]) == size and r["engine"] == engine
                and r["test"] == test and int(r["nodes"]) == nodes
                and int(r["threads"]) == k and int(r["dup_pct"]) == dup]
        if len(vals) != 3:
            fail(f"ratio cell {size}/{engine}/N{nodes}/K{k}/{dup} has "
                 f"{len(vals)} replicates")
            return 0.0
        return st.mean(vals)

    def ratio(size: int, nodes: int, k: int, dup: int,
              test: str = "strong") -> float:
        return (mean_tp(size, "v4.1.0", nodes, k, dup, test)
                / mean_tp(size, "v2.3.0", nodes, k, dup, test))

    def inv_ratio(size: int, nodes: int, k: int, dup: int) -> float:
        """Centralized over decentralized, for the single-node reversal."""
        return 1.0 / ratio(size, nodes, k, dup)

    def rng(size: int, nodes: int, k: int) -> str:
        vals = [ratio(size, nodes, k, d) for d in (30, 70)]
        return f"{min(vals):.1f}–{max(vals):.1f}"

    texts: dict[str, str] = {}

    def body(rel: str) -> str:
        if rel not in texts:
            path = THESIS / rel
            texts[rel] = path.read_text(encoding="utf-8") if path.exists() else ""
        return texts[rel]

    problems: list[str] = []
    checked = 0
    covered: set[str] = set()

    def claim(rel: str, token: str, expected: str) -> None:
        nonlocal checked
        checked += 1
        covered.add(token)
        if not body(rel):
            problems.append(f"{rel}: missing file")
            return
        if token not in body(rel):
            problems.append(f"{rel}: printed ratio `{token}` not found")
        if token != expected:
            problems.append(
                f"{rel}: printed `{token}` but same-K cells give `{expected}`")

    # Abstract: the two-node and four-node ends of the cross-engine range.
    claim("Title-to-Abstract/abstract.typ", "20.9–21.9", rng(5120, 2, 1))
    claim("Title-to-Abstract/abstract.typ", "128.2–139.7", rng(5120, 4, 8))

    # The sequential-binary gap is a cross-engine relative difference, not a
    # parallel-cell ratio; verify it separately against the two K = 1 baselines.
    gap = [(ratio(5120, 1, 1, d, "sequential") - 1) * 100 for d in (30, 70)]
    gap_str = f"{min(gap):.0f}–{max(gap):.0f}%"
    for rel in ("chapter/06/6.1.typ", "chapter/06/6.2.typ", "chapter/06/6.6.typ"):
        claim(rel, "39–45%", gap_str)

    # 6.3: the MPI-only comparison at four nodes, both engines at K = 1.
    claim("chapter/06/6.3.typ", "ratio of 47",
          f"ratio of {ratio(5120, 4, 1, 70):.0f}")

    # 6.4/6.5: the single-node reversal, both engines at K = 4.
    claim("chapter/06/6.5.typ", "factor of 2.2",
          f"factor of {inv_ratio(5120, 1, 4, 70):.1f}")

    # 6.6: every prose ratio, each against its own same-K pair.
    claim("chapter/06/6.6.typ", "1.1", f"{ratio(5120, 1, 1, 70):.1f}")
    claim("chapter/06/6.6.typ", "2.4×", f"{inv_ratio(5120, 1, 4, 30):.1f}×")
    claim("chapter/06/6.6.typ", "1.8×", f"{inv_ratio(5120, 1, 8, 30):.1f}×")
    claim("chapter/06/6.6.typ", "2.2×", f"{inv_ratio(5120, 1, 4, 70):.1f}×")
    claim("chapter/06/6.6.typ", "1.7×", f"{inv_ratio(5120, 1, 8, 70):.1f}×")
    claim("chapter/06/6.6.typ", "20.9–21.9", rng(5120, 2, 1))
    claim("chapter/06/6.6.typ", "29.4–41.2", rng(5120, 3, 1))
    claim("chapter/06/6.6.typ", "46.7–57.0", rng(5120, 4, 1))
    claim("chapter/06/6.6.typ", "136.1", f"{ratio(5120, 4, 4, 30):.1f}")
    claim("chapter/06/6.6.typ", "115.5", f"{ratio(5120, 4, 4, 70):.1f}")
    claim("chapter/06/6.6.typ", "139.7", f"{ratio(5120, 4, 8, 30):.1f}")
    claim("chapter/06/6.6.typ", "128.2", f"{ratio(5120, 4, 8, 70):.1f}")
    all_k4 = [ratio(s, 4, 4, d) for s in (100, 500, 1024, 3072, 5120)
              for d in (30, 70)]
    claim("chapter/06/6.6.typ", "27.0–139.5",
          f"{min(all_k4):.1f}–{max(all_k4):.1f}")
    min_n2 = min(ratio(s, n, 1, d, "mpi_only")
                 for s in (100, 500, 1024, 3072, 5120)
                 for n in (2, 3, 4) for d in (30, 70))
    claim("chapter/06/6.6.typ", "13.8", f"{min_n2:.1f}")

    # 6.7: the rounded two-size sentence above the table.
    claim("chapter/06/6.7.typ", "26.2× and 48.5×",
          f"{ratio(100, 4, 8, 30):.1f}× and {ratio(100, 4, 8, 70):.1f}×")

    # 7.1: the same claims restated in the conclusion.
    k1_n4 = [ratio(5120, 4, 1, d) for d in (30, 70)]
    claim("chapter/07/7.1.typ", "46.7 to 57.0",
          f"{min(k1_n4):.1f} to {max(k1_n4):.1f}")
    claim("chapter/07/7.1.typ", "139.7", f"{ratio(5120, 4, 8, 30):.1f}")
    claim("chapter/07/7.1.typ", "2.4×", f"{inv_ratio(5120, 1, 4, 30):.1f}×")
    claim("chapter/07/7.1.typ", "20.9–21.9", rng(5120, 2, 1))
    claim("chapter/07/7.1.typ", "46.7–57.0", rng(5120, 4, 1))

    # Table 6.6 / B.5.2: every printed ratio is dec K / central K.
    for r in csv.DictReader((TABLES / "engine-ratio-5gb.csv").open(encoding="utf-8")):
        dup, nodes = int(r["Dup (%)"]), int(r["Nodes"])
        for k in (1, 4, 8):
            checked += 1
            want = f"{ratio(5120, nodes, k, dup):.2f}"
            got = r[f"Ratio K = {k}"]
            # runs.csv carries six decimals; the table is generated from the
            # unrounded result.json means, so allow a half-cent rounding tick.
            if abs(float(got) - float(want)) > 0.011:
                problems.append(
                    f"engine-ratio 5 GB {dup}% N{nodes} K{k}: {got} != {want}")

    # Table 6.7 / B.6: Gain K=8 is decentralized K8 / centralized K8.
    for r in list(csv.reader((TABLES / "size-sensitivity.csv").open(encoding="utf-8")))[1:]:
        size, dup = int(r[0]), int(r[1])
        checked += 1
        want = f"{ratio(size, 4, 8, dup):.1f}"
        if r[10] != want:
            problems.append(f"size-sensitivity {size}/{dup}: gain {r[10]} != {want}")

    if problems:
        for p in problems:
            fail(p)
    else:
        ok(f"ratio check: {checked} printed cross-engine ratios are same-K quotients")
    return checked, covered


def anchor_check(rows: list[dict[str, str]]) -> int:
    anchors = anchor_values(rows)

    def line(label: str, expected: str, value: str, inside: bool,
             extra: str = "") -> int:
        flag = "PASS" if inside else "WARN"
        say(f"  {flag}  {label:<44} expected {expected:<17} computed {value}"
            + (f"   {extra}" if extra else ""))
        return 0 if inside else 1

    def within(pair, lo, hi, tol=0.005):
        return lo - tol <= pair[0] and pair[1] <= hi + tol

    # The plan summary used rounded, partly 5 GB-only figures.  The rebuilt text
    # prints the scope it actually measured: "sizes >= 500 MB" includes 500 MB
    # at the lower bound, and N=4 K=4 spans all five sizes, so 28-136x was the
    # 5 GB band projected onto a wider scope.  These expectations are the
    # data-scoped values printed in chapters 5-7, not relaxations of the claim.
    misses = 0
    say()
    say("ANCHOR CHECK  (expectations are the scopes the manuscript prints)")

    sp = anchors["speedup"]
    misses += line("v4.1.0 N=4 K=1 speedup, sizes >= 500 MB",
                   "2.74-3.29x", f"{sp[0]:.2f}-{sp[1]:.2f}x",
                   within(sp, 2.74, 3.29))
    sp5 = anchors["speedup_5gb"]
    line("  ... at 5 GB only", "3.04-3.29x", f"{sp5[0]:.2f}-{sp5[1]:.2f}x",
         within(sp5, 3.04, 3.29, 0.05))

    eff = anchors["efficiency"]
    misses += line("v4.1.0 N=4 K=1 efficiency, sizes >= 500 MB",
                   "68.4-82.2%", f"{eff[0]:.1f}-{eff[1]:.1f}%",
                   within(eff, 68.4, 82.2, 0.05))
    eff5 = anchors["efficiency_5gb"]
    line("  ... at 5 GB only", "76.1-82.2%", f"{eff5[0]:.1f}-{eff5[1]:.1f}%",
         within(eff5, 76.1, 82.2, 0.5))

    ratio = anchors["ratio"]
    misses += line("v4.1.0 / v2.3.0 throughput, N=4 K=4, all sizes",
                   "27.0-139.5x", f"{ratio[0]:.1f}-{ratio[1]:.1f}x",
                   within(ratio, 27.0, 139.5, 0.05))
    r5 = anchors["ratio_5gb"]
    line("  ... at 5 GB only", "115.5-136.1x", f"{r5[0]:.1f}-{r5[1]:.1f}x",
         within(r5, 115.5, 136.1, 0.5))

    v2 = anchors["v2_tp"]
    misses += line("v2.3.0 throughput, N >= 2, all sizes",
                   "13.8-46.0 MB/s", f"{v2[0]:.1f}-{v2[1]:.1f} MB/s",
                   within(v2, 13.8, 46.0, 0.05))
    v2b = anchors["v2_tp_5gb_34"]
    line("  ... 5 GB, N = 3-4", "19.9-36.1 MB/s",
         f"{v2b[0]:.1f}-{v2b[1]:.1f} MB/s", within(v2b, 19.9, 36.1, 0.05))
    comm = anchors["v2_comm"]
    misses += line("v2.3.0 communication share, N >= 2, all sizes",
                   "90.9-98.7%", f"{comm[0]:.1f}-{comm[1]:.1f}%",
                   within(comm, 90.9, 98.7, 0.05))
    comm5 = anchors["v2_comm_5gb_2"]
    line("  ... 5 GB, N >= 2", "94.4-98.7%",
         f"{comm5[0]:.1f}-{comm5[1]:.1f}%", within(comm5, 94.4, 98.7, 0.05))

    cv = anchors["cv_max"]
    misses += line("largest replicate CV, 5 GB N=4 strong grid",
                   "8.3%", f"{cv[1]:.2f}%", within((cv[1], cv[1]), 8.3, 8.3, 0.05))

    say()
    if misses:
        say(f"      {misses} anchor range(s) disagree with the ledger.")
        say("      The scope-specific expectation is printed above; the generated")
        say("      tables keep the measured values.")
    else:
        say("      every data-scoped anchor range agrees with the ledger.")
    return misses


# ------------------------------------------------------- prose figures
# Scopes where a data figure is typed by hand rather than printed by a
# generated table: the abstract, the objectives, Chapter 6's narrative and the
# conclusion.  Anything with a data unit in these files must trace back to
# thesis-data/, or be declared below as a scenario constant.
PROSE_SCOPES = [
    "Title-to-Abstract/abstract.typ",
    "chapter/01/1.3.typ",
    *[f"chapter/06/6.{i}.typ" for i in range(1, 12)],
    "chapter/07/7.1.typ",
]


# Figures in the prose that are not a cell of any generated table but are
# computed from the ledger.  The key is the exact printed token; a value is a
# single expectation, a pair is an inclusive range.
#
# Printed scenario constants: rates that describe a counterfactual link or a
# byte arithmetic, never a measurement.  Each must still be printed, so a stale
# entry is reported rather than silently accepted.
PROSE_DECLARED = {
    "350 MB/s": "counterfactual denominator from the ~350 MB/s sequential "
                "band; the 5 GB baselines are 269.9-392.6 MB/s",
    "112 MB/s": "one-gigabit payload rate after framing (link constant)",
    "1,120 MB/s": "ten-gigabit payload rate, ten times the one-gigabit rate",
    "2.8 GB/s": "link rate at which transfer matches the hashing term",
    "1.75–2 times": "heap-to-payload arithmetic, 56/32 and 64/32 bytes per "
                    "element",
}


def prose_check(rows: list[dict[str, str]],
                covered: set[str] | None = None) -> tuple[int, int, int]:
    """Compare every hand-typed data figure in the prose with thesis-data/.

    Three tiers, strongest first: a registered derivation computed from the
    ledger, a declared scenario constant, or a literal match against a cell of
    a generated table at the precision the prose prints.  A figure that fits
    none of the three has drifted from the ledger and is reported as a hard
    failure.
    """
    tp: dict[tuple, list[float]] = defaultdict(list)
    comm_rows: list[tuple[tuple, float]] = []
    cells: dict[tuple, set[str]] = defaultdict(set)
    for row in rows:
        key = (int(row["dataset_mb"]), row["engine"], row["test"],
               int(row["nodes"]), int(row["threads"]), int(row["dup_pct"]))
        tp[key].append(float(row["throughput_mbps"]))
        total = float(row["total_seconds"])
        if total:
            comm_rows.append((key, float(row["comm_seconds"]) / total * 100))
        cells[(key[0], key[2], key[3], key[4], key[5])].add(key[1])

    def mean(*key) -> float:
        return st.mean(tp[key])

    def eff(size: int, dup: int) -> float:
        """N=4 K=1 speedup over the engine's own sequential mean, as a %."""
        return mean(size, "v4.1.0", "strong", 4, 1, dup) / mean(
            size, "v4.1.0", "sequential", 1, 1, dup) / 4 * 100

    def weak_per_node(size: int, dup: int) -> float:
        # weak-scaling.csv reports the single-thread aggregate at each node count
        vals = [v for k, vs in tp.items()
                if k[0] == size and k[1] == "v4.1.0" and k[2] == "weak"
                and k[3] == 4 and k[4] == 1 and k[5] == dup for v in vs]
        return st.mean(vals) / 4

    def comm_range(engine: str, nodes_min: int = 2) -> tuple[float, float]:
        vals = [c for k, c in comm_rows
                if k[1] == engine and k[2] == "strong" and k[3] >= nodes_min]
        return min(vals), max(vals)

    local = [c for k, c in comm_rows
             if k[0] == 5120 and k[1] == "v4.1.0" and k[2] == "strong"
             and k[3] == 4 and k[4] == 1]
    paired_n2 = sum(1 for k, engines in cells.items()
                    if len(engines) == 2 and k[2] >= 2)
    hash_seconds = 5120 / mean(5120, "v4.1.0", "strong", 4, 8, 70)
    gain = (mean(5120, "v2.3.0", "strong", 1, 4, 70)
            / mean(5120, "v2.3.0", "strong", 1, 1, 70))
    big = [eff(s, d) for s in (500, 1024, 3072, 5120) for d in (30, 70)]

    derived: dict[str, float | tuple[float, float]] = {
        "2,460 runs": len(rows),
        "1,230 pairs": len(rows) // 2,
        "1,230 engine pairs": len(rows) // 2,
        "320 paired": paired_n2,
        "68.4%": eff(500, 30),
        "74.4%": eff(500, 70),
        "75.6%": eff(3072, 30),
        "78.2%": eff(3072, 70),
        "76.1%": eff(5120, 30),
        "82.2%": eff(5120, 70),
        "72.2–75.3%": (eff(1024, 30), eff(1024, 70)),
        "72.2–78.2%": (eff(1024, 30), eff(3072, 70)),
        "68.4–82.2%": (min(big), max(big)),
        "2.81 times": gain,
        "2.81×": gain,
        "90.9–98.7%": comm_range("v2.3.0"),
        "77–88%": (100 - max(local), 100 - min(local)),
        "211.2 MB/s": weak_per_node(100, 30),
        "318.5 MB/s": weak_per_node(1024, 70),
        "96%": 35 / (35 + hash_seconds) * 100,
        "71%": 3.5 / (3.5 + hash_seconds) * 100,
    }

    # Every number printed anywhere in a generated table, for the fallback tier.
    numbers: set[float] = set()
    for path in sorted(TABLES.glob("*.csv")):
        for record in csv.reader(path.open(encoding="utf-8")):
            for cell in record:
                for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", cell):
                    numbers.add(float(m.group(0).replace(",", "")))

    range_re = re.compile(
        r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(?:–|—|-|to)\s*"
        r"(\d[\d,]*(?:\.\d+)?)\s*(×|%|times|MB/s|GB/s)")
    single_re = re.compile(
        r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(×|%|times|MB/s|GB/s)")
    count_re = re.compile(
        r"(?<![\w.])(\d[\d,]*)\s*(runs|paired|pairs|engine pairs)")

    def number(text: str) -> float:
        return float(text.replace(",", ""))

    def tick(text: str) -> float:
        decimals = len(text.split(".")[1]) if "." in text else 0
        return 0.5 * 10 ** -decimals + (0.5 if decimals == 0 else 0.0)

    def scaled(value: float, unit: str) -> float:
        # Table throughput cells are MB/s; a GB/s figure is 1024 MB/s.
        return value * 1024 if unit == "GB/s" else value

    def fits(expected, printed: float, text: str, unit: str,
             high: bool = False) -> bool:
        if isinstance(expected, tuple):
            expected = expected[1] if high else expected[0]
        return abs(scaled(printed, unit) - expected) <= tick(text)

    def literal(printed: float, text: str, unit: str) -> bool:
        value = scaled(printed, unit)
        return any(abs(cell - value) <= tick(text) for cell in numbers)

    def printed_tokens(text: str):
        """(printed token, unit, low, low literal, high, high literal)."""
        found, spans = [], []
        for m in range_re.finditer(text):
            spans.append(m.span())
            found.append((" ".join(m.group(0).split()), m.group(3),
                          number(m.group(1)), m.group(1),
                          number(m.group(2)), m.group(2)))
        for m in single_re.finditer(text):
            if any(start <= m.start() < end for start, end in spans):
                continue
            found.append((" ".join(m.group(0).split()), m.group(2),
                          number(m.group(1)), m.group(1), None, None))
        for m in count_re.finditer(text):
            found.append((" ".join(m.group(0).split()), "count",
                          number(m.group(1)), m.group(1), None, None))
        return found

    def strip_unit(token: str) -> str:
        for suffix in (" times", "×", "%", " MB/s", " GB/s"):
            if token.endswith(suffix):
                return token[:-len(suffix)]
        return token

    problems: list[str] = []
    seen: set[str] = set()
    tiers = {"table": 0, "derived": 0, "ratio": 0}
    declared_hits = 0
    per_scope: list[tuple[str, int]] = []
    say()
    say("PROSE FIGURE CHECK  (hand-typed figures in abstract, 1.3, ch. 6, 7.1)")
    for rel in PROSE_SCOPES:
        path = THESIS / rel
        if not path.exists():
            problems.append(f"{rel}: missing file")
            continue
        text = path.read_text(encoding="utf-8")
        count = 0
        for token, unit, low, low_text, high, high_text in printed_tokens(text):
            seen.add(token)
            count += 1
            if covered and (token in covered or strip_unit(token) in covered):
                # Already verified against a same-K pair by the ratio registry.
                tiers["ratio"] += 1
            elif token in derived:
                expected = derived[token]
                ok_token = fits(expected, low, low_text, unit) and (
                    high is None
                    or fits(expected, high, high_text, unit, high=True))
                if not ok_token:
                    problems.append(
                        f"{rel}: printed `{token}` but the ledger gives "
                        f"`{expected if not isinstance(expected, tuple) else expected}`")
                else:
                    tiers["derived"] += 1
            elif token in PROSE_DECLARED:
                declared_hits += 1
            elif literal(low, low_text, unit) and (
                    high is None or literal(high, high_text, unit)):
                tiers["table"] += 1
            else:
                problems.append(
                    f"{rel}: printed `{token}` appears in no generated table "
                    f"and has no registered derivation")
        per_scope.append((rel, count))

    total = sum(n for _, n in per_scope)
    for rel, n in per_scope:
        say(f"  {rel:<34} {n:>3} figure(s)")

    for token in sorted((set(derived) | set(PROSE_DECLARED)) - seen):
        problems.append(f"registered figure `{token}` is no longer printed")

    if problems:
        for problem in problems:
            fail(problem)
        say(f"  {len(problems)} printed figure(s) do not trace to the ledger")
    else:
        ok(f"prose check: {total} hand-typed figures ({tiers['table']} table "
           f"cells, {tiers['derived']} derived, {tiers['ratio']} same-K "
           f"ratios), {declared_hits} declared scenario constants, "
           f"0 unverified")
    return total, len(problems), declared_hits


FRONT_MATTER = {
    "title": "Title-to-Abstract/title-page.typ",
    "abstract": "Title-to-Abstract/abstract.typ",
    "acknowledgements": "Title-to-Abstract/acknowledgements.typ",
    "resource": "Title-to-Abstract/resource-person.typ",
    "layout": "config/layout.typ",
    "cv": "separate-documents/curriculum-vitae/index.typ",
    "matrix": "../transcribed/compliance_matrix.typ",
}

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
         6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


def front_matter_check(rows: list[dict[str, str]]) -> tuple[int, int]:
    """Check the front matter against the body and the ledger.

    The title page, abstract and resource-person page sit outside every other
    check: nothing regenerates them, yet the abstract carries the campaign's
    headline numbers and the compliance matrix answers the panel at the
    abstract's printed page.  Three groups are checked here: the identifying
    strings agree wherever they are repeated, the abstract's description of
    the campaign is derived from the ledger, and the abstract's printed folio
    is the page the compliance matrix cites.
    """
    def text(rel: str) -> str:
        path = THESIS / rel
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def norm(value: str) -> str:
        return " ".join(re.sub(r"[^a-z0-9 ]", " ", value.lower()).split())

    problems: list[str] = []
    checks = 0
    say()
    say("FRONT MATTER CHECK  (title page, abstract, resource person)")

    title_page = text(FRONT_MATTER["title"])
    layout = text(FRONT_MATTER["layout"])
    cv = text(FRONT_MATTER["cv"])
    ack = text(FRONT_MATTER["acknowledgements"])
    resource = text(FRONT_MATTER["resource"])
    abstract = text(FRONT_MATTER["abstract"])
    for rel in FRONT_MATTER.values():
        if not text(rel):
            problems.append(f"missing front-matter file: {rel}")

    def agrees(label: str, needle: str, *haystacks: tuple[str, str]) -> None:
        nonlocal checks
        checks += 1
        for rel, body in haystacks:
            if norm(needle) not in norm(body):
                problems.append(f"{label}: `{needle}` missing from {rel}")
                return
        say(f"  PASS  {label}")

    # 1. Degree: the title page states it, the metadata repeats it, and the CV
    #    records the same programme.
    degree = re.search(r'for the Degree\\n([^"\\]+)', title_page)
    if not degree:
        problems.append("title page: no degree line after 'for the Degree'")
    else:
        agrees(f"degree on the title page matches the metadata and the CV "
               f"({degree.group(1).strip()})", degree.group(1).strip(),
               ("config/layout.typ", layout),
               ("separate-documents/curriculum-vitae/index.typ", cv))

    # 2. Researcher and advisers: one spelling each, wherever they appear.
    names = re.findall(r'strong\("([^"]+)"\)', title_page)
    author = re.search(r'author:\s*"([^"]+)"', layout)
    if not names or not author:
        problems.append("title page or layout: researcher name not found")
    else:
        checks += 1
        if norm(names[0]) != norm(author.group(1)):
            problems.append(f"researcher: title page `{names[0]}` != metadata "
                            f"`{author.group(1)}`")
        else:
            say(f"  PASS  researcher name is the same on the title page and in "
                f"the metadata ({names[0].title()})")
    for entry in names[1:]:
        name, _, degree = entry.rpartition(",")
        name, degree = name.strip(), degree.strip()
        if not name:
            problems.append(f"title page: adviser line `{entry}` has no degree")
            continue
        agrees(f"adviser {name.title()} ({degree}) matches the acknowledgements "
               f"and the resource-person table", name,
               ("Title-to-Abstract/acknowledgements.typ", ack),
               ("Title-to-Abstract/resource-person.typ", resource))
        agrees(f"adviser degree {degree} for {name.title()}", degree,
               ("Title-to-Abstract/acknowledgements.typ", ack),
               ("Title-to-Abstract/resource-person.typ", resource))

    # 3. The abstract must describe the campaign the ledger holds.  Each
    #    expectation is derived from runs.csv, so a rebuild after a change of
    #    scope either still matches or reports which phrase is stale.
    sizes = sorted({int(row["dataset_mb"]) for row in rows})
    nodes = max(int(row["nodes"]) for row in rows)
    threads = sorted({int(row["threads"]) for row in rows})
    dups = sorted({int(row["dup_pct"]) for row in rows})
    per_cell: dict[tuple, int] = defaultdict(int)
    for row in rows:
        per_cell[(int(row["dataset_mb"]), row["engine"], row["test"],
                  int(row["nodes"]), int(row["threads"]),
                  int(row["dup_pct"]))] += 1
    replicates = sorted(set(per_cell.values()))
    flat = " ".join(abstract.split())
    claims = [
        (rf"\b{WORDS[len(sizes)]}\s+datasets",
         f"{len(sizes)} dataset sizes"),
        (rf"\b{sizes[0]}\s*MB\s+to\s+{sizes[-1] // 1024}\s*GB",
         f"{sizes[0]} MB to {sizes[-1] // 1024} GB"),
        (rf"\b{WORDS[nodes]}-node", f"{nodes} nodes"),
        (rf"\b{WORDS[threads[0]]}\s+to\s+{WORDS[threads[-1]]}\s+threads",
         f"{threads[0]}-{threads[-1]} threads per node"),
        (rf"\b{WORDS[replicates[0]]}\s+replicates",
         f"{replicates[0]} replicates" if len(replicates) == 1
         else f"replicates {replicates}"),
        (rf"\b{WORDS[len(dups)]}\s+duplication levels",
         f"{len(dups)} duplication levels"),
        (rf"\b{len(rows):,}\s+runs", f"{len(rows):,} runs"),
        (rf"\b{len(rows) // 2:,}\s+paired", f"{len(rows) // 2:,} paired cells"),
    ]
    for pattern, expected in claims:
        checks += 1
        if re.search(pattern, flat):
            say(f"  PASS  abstract describes {expected}, as the ledger holds")
        else:
            problems.append(
                f"abstract: no phrase matching /{pattern}/ (the ledger gives "
                f"{expected})")

    # 4. The abstract's printed folio: the compliance matrix answers the panel
    #    at "p. v", so a front-matter page added ahead of it breaks that answer.
    matrix = text(FRONT_MATTER["matrix"])
    cited = re.search(r"abstract is\s*//\s*p\.\s*([ivxl]+)", matrix)
    main = next((p for p in THESIS.glob("*.typ")
                 if "Title-to-Abstract/index.typ" in p.read_text(encoding="utf-8")),
                None)
    if main is None:
        problems.append("no root .typ includes Title-to-Abstract/index.typ")
    elif cited is None:
        problems.append("compliance matrix: no `abstract is p. <roman>` claim")
    else:
        checks += 1
        typst = shutil.which("typst")
        if typst is None:
            problems.append("typst is not on PATH: the abstract's folio cannot "
                            "be checked")
        else:
            done = subprocess.run(
                [typst, "eval", "counter(page).at(<abstract>).first()",
                 "--in", str(main)],
                capture_output=True, text=True, cwd=THESIS)
            got = done.stdout.strip()
            if not got.isdigit():
                problems.append(f"abstract folio: typst eval failed: "
                                f"{done.stderr.strip()[:120]}")
            else:
                printed = roman(int(got))
                if printed != cited.group(1).lower():
                    problems.append(
                        f"abstract sits on folio {printed} (page {got}) but the "
                        f"compliance matrix cites p. {cited.group(1)}")
                else:
                    say(f"  PASS  abstract sits on folio {printed}, the page the "
                        f"compliance matrix cites")

    if problems:
        for problem in problems:
            fail(problem)
        say(f"  {len(problems)} front-matter check(s) failed")
    else:
        ok(f"front matter: {checks} checks, every string, claim and folio agrees")
    return checks, len(problems)


def notation_check() -> tuple[int, int]:
    """Appendix A.3 must stay in step with the equations and fit on one page.

    The notation table is the only place that enumerates the symbols of the
    numbered equations, so it breaks silently in two ways.  An equation added,
    removed or relabelled leaves the table covering the wrong set of equations;
    and the table is a non-breakable block, so growth pushes it past the page
    box where Typst clips it without failing the compile.  Both are checked:
    coverage from the Typst sources, and placement from a fresh compile of the
    thesis (the shipped PDF may be older than the sources it must reflect).
    """
    problems: list[str] = []
    checks = 0
    say()
    say("APPENDIX A.3 CHECK  (equation coverage, one-page table, no clipping)")

    def check(condition: bool, label: str, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if condition:
            say(f"  PASS  {label}")
        else:
            problems.append(f"appendix A.3: {label}" + (f" ({detail})" if detail else ""))

    # ---- 1. The equations the manuscript defines, and their labels.
    #      Equation bodies contain nested parentheses (S(N), (1 + sigma (N - 1))),
    #      so the calls are counted rather than parsed: one `<eq-...>` label is
    #      written after each call, and the two counts must agree.
    equations: dict[str, str] = {}   # label -> file that defines it
    calls = 0
    for source in sorted(THESIS.glob("chapter/**/*.typ")):
        text = source.read_text(encoding="utf-8")
        calls += len(re.findall(r"#eq\(", text))
        for label in re.findall(r"<(eq-[\w-]+)>", text):
            equations[label] = str(source.relative_to(THESIS))
    check(bool(equations), f"{calls} numbered equations carry a label in the sources")
    check(calls == len(equations),
          "every #eq() call is labelled, so the notation table can cite it",
          f"{calls} calls, {len(equations)} labels")

    # ---- 2. The notation rows and the equations they name.
    appendix = (THESIS / "appendices" / "appendix-A" / "index.typ").read_text(encoding="utf-8")
    marker = appendix.find("== A.3 Notation")
    check(marker >= 0, "Appendix A carries an A.3 Notation section")
    block = appendix[marker:] if marker >= 0 else ""
    rows = [chunk for chunk in re.split(r"\n\s*\[\$", block)[1:]]
    cited: set[str] = set()
    for row in rows:
        for label in re.findall(r"@(eq-[\w-]+)", row):
            cited.add(label)
    check(len(rows) >= 20, f"the table lists {len(rows)} symbols")

    def norm(value: str) -> str:
        """Fold Typst's typographic punctuation back to ASCII before comparing:
        the source writes `engine's` and the page sets `engine’s`."""
        for fancy, plain in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'),
                             ("–", "-"), ("—", "-")):
            value = value.replace(fancy, plain)
        return " ".join(value.split())
    missing = sorted(set(equations) - cited)
    extra = sorted(cited - set(equations))
    check(not missing, "every numbered equation is named by at least one row",
          "uncovered: " + ", ".join(missing))
    check(not extra, "no row cites an equation that does not exist",
          "unknown: " + ", ".join(extra))
    check(len(cited) == len(equations),
          f"the table covers all {len(equations)} equations",
          f"cites {len(cited)}")

    # ---- 3. Placement, from a fresh compile.
    typst = shutil.which("typst")
    pdftotext = shutil.which("pdftotext")
    main = next((p for p in THESIS.glob("*.typ")
                 if "Title-to-Abstract/index.typ" in p.read_text(encoding="utf-8")), None)
    if typst is None or pdftotext is None or main is None:
        problems.append("appendix A.3: typst, pdftotext and the root .typ are needed "
                        "to check the table's placement")
        for item in problems:
            fail(item)
        return checks, len(problems)

    #      The shipped PDF is not used: it may predate the sources it must
    #      reflect, so a private compile is made and thrown away.
    with tempfile.TemporaryDirectory() as tmp:
        built = Path(tmp) / "thesis.pdf"
        done = subprocess.run([typst, "compile", main.name, str(built)],
                              capture_output=True, text=True, cwd=THESIS)
        if not built.exists():
            problems.append(f"appendix A.3: typst compile failed: {done.stderr.strip()[:160]}")
            for item in problems:
                fail(item)
            return checks, len(problems)
        pages = subprocess.run([pdftotext, "-layout", str(built), "-"],
                               capture_output=True, text=True).stdout.split("\f")
        if pages and not pages[-1].strip():
            pages.pop()
        heading_page = next((i for i, page in enumerate(pages)
                             if any(line.strip() == "A.3 Notation" for line in page.splitlines())),
                            None)
        header = [i for i, page in enumerate(pages)
                  if "Symbol" in page and "Quantity and unit" in page]
        table_page = header[0] if len(header) == 1 else None
        box = ""
        if table_page is not None:
            box = subprocess.run([pdftotext, "-bbox-layout", "-f", str(table_page + 1),
                                  "-l", str(table_page + 1), str(built), "-"],
                                 capture_output=True, text=True).stdout

    check(heading_page is not None, "the A.3 heading sets on a page")
    check(len(header) == 1, "the table header sets exactly once, on one page",
          f"found on {len(header)} pages")
    if heading_page is None or table_page is None:
        for item in problems:
            fail(item)
        return checks, len(problems)

    first_row = "Throughput, the volume of data deduplicated"
    last_row = "Number of runs per engine in the test-matrix count"
    row_pages = [i for i, page in enumerate(pages)
                 if first_row in " ".join(page.split())]
    check(row_pages == [table_page], "all rows set on the header's page, none split off",
          f"rows on pages {[p + 1 for p in row_pages]}")
    flat_table = norm(pages[table_page])
    check(last_row in flat_table, "the last row of the table is present on that page")
    check(first_row in flat_table, "the first row of the table is present on that page")
    #    An over-full non-breakable block is not clipped in place: Typst drops the
    #    overflow, so rows would disappear from the PDF with no compile error.
    #    Every row starts at the left edge with its symbol, while continuation
    #    lines are indented to the description column, so counting the flush-left
    #    lines counts the rows that actually set (minus the header).
    flush = [line for line in pages[table_page].splitlines()
             if line.strip() and not line.startswith(" ")]
    visible = sum(1 for line in flush if not line.lstrip().startswith("Symbol"))
    check(visible == len(rows),
          f"all {len(rows)} rows set on that page, none dropped as overflow",
          f"{visible} symbols counted, {len(flush) - visible} non-row lines")

    # ---- 4. The numbers the table prints are the numbers the equations carry.
    printed = [(m.group(1), i) for i, page in enumerate(pages)
               for m in re.finditer(r"\(eq\. ([0-9]+\.[0-9]+\.[0-9]+)\)", page)]
    tags = {number for number, _ in printed}
    where = {number: i + 1 - 14 for number, i in printed}   # tag -> printed folio
    shown = set(re.findall(r"\(Eq\. ([0-9]+(?:\.[0-9]+)+)\)", flat_table))
    check(tags == shown, "the table names exactly the equation numbers the body prints",
          f"body {sorted(tags)} vs table {sorted(shown)}")
    check(all(n.count(".") == 2 for n in shown),
          "every equation number is chapter.section.index")
    check(len(printed) == len(tags) == len(equations),
          "every equation prints a number of its own, none repeated",
          f"{len(printed)} tags, {len(tags)} distinct, {len(equations)} equations")

    #    The index is the section's own serial (the counter restarts at every
    #    level-2 heading in config/format.typ), not the chapter's: a lost reset
    #    still gives unique, internally consistent numbers, but the third
    #    component would run past the section (3.4.11 in a section with one
    #    equation).
    per_section: dict[str, list[int]] = defaultdict(list)
    for number, _ in printed:
        chapter, section, index = number.split(".")
        per_section[f"{chapter}.{section}"].append(int(index))
    gaps = {key: sorted(values) for key, values in per_section.items()
            if sorted(values) != list(range(1, len(values) + 1))}
    check(not gaps, "each section's equation index runs 1, 2, 3, … from the reset",
          f"does not restart: {gaps}")

    #    A reference is only as good as the number it resolves to: none may name a
    #    number no equation prints (the rule in config/format.typ prints the
    #    target's number, so a reference cannot inherit its own section's).
    refs = {m.group(1) for page in pages
            for m in re.finditer(r"\(Eq\. ([0-9]+\.[0-9]+\.[0-9]+)\)", page)}
    check(refs <= tags, "every (Eq. x.y.z) reference names an equation that exists",
          f"unmatched: {sorted(refs - tags)}")

    #    The List of Equations is generated separately from the tags, so it is where
    #    a numbering change would first disagree with the body: each entry must
    #    carry a body number and the folio the tag actually prints on.
    loe = next((i for i, page in enumerate(pages)
                if page.splitlines() and page.splitlines()[0].strip() == "LIST OF EQUATIONS"), None)
    if loe is None:
        problems.append("appendix A.3: no LIST OF EQUATIONS page to check")
    else:
        text = ""
        for page in pages[loe:loe + 3]:
            if "Equation " not in page:
                break
            text += " " + " ".join(page.split())
        entries = dict(re.findall(r"Equation ([0-9]+\.[0-9]+\.[0-9]+) .*?\.{2,}\s*(\d+)", text))
        check(set(entries) == tags, "the List of Equations lists exactly the body's numbers",
              f"list {sorted(entries)} vs body {sorted(tags)}")
        wrong = {n: (int(entries[n]), where[n]) for n in entries
                 if n in where and int(entries[n]) != where[n]}
        check(not wrong, "every list entry's page is the page its tag prints on",
              f"mismatched: {wrong}")

    # ---- 5. Nothing on that page leaves the page box (Typst clips silently).
    dims = re.search(r'<page width="([0-9.]+)" height="([0-9.]+)"', box)
    words = [(float(a), float(b), float(c), float(d))
             for a, b, c, d in re.findall(
                 r'<word xMin="([0-9.-]+)" yMin="([0-9.-]+)" xMax="([0-9.-]+)" yMax="([0-9.-]+)"', box)]
    if dims is None or not words:
        problems.append("appendix A.3: the table page has no word boxes to check")
    else:
        width, height = float(dims.group(1)), float(dims.group(2))
        outside = [w for w in words if w[0] < -0.5 or w[1] < -0.5
                   or w[2] > width + 0.5 or w[3] > height + 0.5]
        check(not outside, "no word on the table page leaves the page box",
              f"{len(outside)} outside {width:.0f}x{height:.0f}")
        check(max(w[3] for w in words) <= height - 20,
              "the table ends above the page edge, as a non-clipped block does",
              f"lowest ink at {max(w[3] for w in words):.1f} of {height:.0f}")

    for item in problems:
        fail(item)
    if not problems:
        ok(f"appendix A.3: {len(rows)} rows cover all {len(equations)} equations "
           f"on one page, nothing clipped")
    return checks, len(problems)


def roman(value: int) -> str:
    numerals = ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))
    out = ""
    for number, glyph in numerals:
        while value >= number:
            out += glyph
            value -= number
    return out


def artifact_check(started: float) -> tuple[int, int, int]:
    tables = manuscript_tables()
    charts = manuscript_charts()
    diagrams = manuscript_diagrams()

    missing_tables = sorted(name for name in tables if not (TABLES / name).exists())
    if missing_tables:
        fail("manuscript includes tables that do not exist: " + ", ".join(missing_tables))
    generated = {p.name for p in TABLES.glob("*.csv")}
    orphans = sorted(generated - tables)
    if orphans:
        fail("generated tables no `.typ` includes: " + ", ".join(orphans))
    if not missing_tables and not orphans:
        ok(f"{len(generated)} table CSVs generated, and every one is included")

    missing_charts = sorted(name for name in charts if not (FIGURES / name).exists())
    if missing_charts:
        fail("manuscript includes charts that do not exist: " + ", ".join(missing_charts))
    on_disk = {p.name for p in FIGURES.glob("*.png")}
    stray = sorted(on_disk - charts)
    if stray:
        fail("chart files no `.typ` includes: " + ", ".join(stray))
    if not missing_charts and not stray:
        ok(f"{len(on_disk)} data charts generated, and every one is included")

    # Diagrams: one SVG per authored .dot, every SVG included, none orphaned.
    pairs = diagram_pairs()
    if not pairs:
        fail("no authored .dot diagram sources found")
    unrendered = sorted(str(dot.relative_to(ROOT)) for dot, svg in pairs
                        if not svg.exists() or svg.stat().st_size == 0)
    if unrendered:
        fail("diagrams not rendered to SVG: " + ", ".join(unrendered))
    on_disk_svg = {p.name for p in THESIS.rglob("*.svg")}
    stray_svg = sorted(on_disk_svg - diagrams)
    if stray_svg:
        fail("SVG files no `.typ` includes: " + ", ".join(stray_svg))
    missing_svg = sorted(diagrams - on_disk_svg)
    if missing_svg:
        fail("manuscript includes SVGs that do not exist: " + ", ".join(missing_svg))
    if not (unrendered or stray_svg or missing_svg):
        ok(f"{len(pairs)} Graphviz diagrams rendered from .dot and every one is included")

    stale = [
        str(p.relative_to(ROOT))
        for p in [RUNS, *TABLES.glob("*.csv"), *FIGURES.glob("*.png"),
                  *(svg for _, svg in pairs)]
        if p.stat().st_mtime < started - 1
    ]
    if stale:
        fail("artifacts older than this run (not regenerated): " + ", ".join(stale))
    else:
        ok(f"all {1 + len(generated) + len(on_disk) + len(pairs)} generated files "
           "carry this run's timestamp")

    if len(on_disk) != 8:
        warn(f"the plan names 17 data charts; this manuscript includes {len(on_disk)} "
             "(the rebuilt Chapter 6 has 8 data charts and 17 tables)")
    else:
        say("      note: the plan's '17 data charts' is the table count; the rebuilt")
        say("      Chapter 6 has 8 data charts and 22 table CSVs, all regenerated here")
    return len(generated), len(on_disk), len(pairs)


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clean", action="store_true",
                    help="delete generated CSVs, runs.csv and the Chapter 6 charts first")
    ap.add_argument("--venv", type=Path, default=ROOT / ".tools" / "venv",
                    help="virtual environment to use (default: <root>/.tools/venv)")
    ap.add_argument("--strict-anchors", action="store_true",
                    help="exit non-zero if a plan anchor disagrees with the ledger")
    args = ap.parse_args()

    started = time.time()
    if not DATA.is_dir():
        say(f"missing ledger directory: {DATA}")
        return 1

    say("== environment")
    python = ensure_venv(args.venv.resolve())

    say()
    say("== generate")
    if args.clean:
        clean()
    run_script(python, HERE / "build_dataset.py")
    run_script(python, HERE / "build_figures.py")
    if shutil.which("dot") is None:
        fail("graphviz `dot` is not on PATH: the 13 authored diagrams cannot be rendered")
    else:
        run_script(python, HERE / "build_diagrams.py")

    say()
    say("== verify")
    rows = read_runs()
    if len(rows) != 2460:
        fail(f"ledger holds {len(rows)} runs, expected 2460")
    else:
        ok("ledger holds 2,460 runs (1,230 engine pairs)")
    table_integrity()
    scan_retired()
    raw_replicate_report(rows)
    coverage_report(rows)
    ratio_claims, ratio_tokens = ratio_check(rows)
    n_tables, n_charts, n_diagrams = artifact_check(started)
    misses = anchor_check(rows)
    prose_total, prose_bad, prose_declared = prose_check(rows, ratio_tokens)
    front_checks, front_bad = front_matter_check(rows)
    a3_checks, a3_bad = notation_check()

    say()
    say("== summary")
    say(f"  tables {n_tables}   charts {n_charts}   diagrams {n_diagrams}"
        f"   ratio claims {ratio_claims}   anchors with a disagreement {misses}")
    say(f"  prose figures {prose_total}   declared constants {prose_declared}"
        f"   prose figures unverified {prose_bad}")
    say(f"  front-matter checks {front_checks}   front-matter mismatches {front_bad}")
    say(f"  appendix A.3 checks {a3_checks}   appendix A.3 mismatches {a3_bad}")
    if failures:
        say(f"  FAILED with {len(failures)} hard failure(s):")
        for item in failures:
            say(f"    - {item}")
        return 1
    if warnings:
        for item in warnings:
            say(f"  warning: {item}")
    say("  build_all.py: every generated artifact is reproducible from data/")
    if args.strict_anchors and misses:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
