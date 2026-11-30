"""Command-line interface for the fair benchmark.

Every subcommand calls the same functions in lib.actions that the TUI uses.
"""

import argparse
import json
import sys
from pathlib import Path

from lib.actions import (
    BenchmarkRunner, build_plan, clean_tmp, paths_report, preflight_report,
    status_report,
)
from lib.commands import CORE_COMMANDS
from lib.config import (
    ENGINES, TEST_TYPES, TEST_TYPE_ALIASES, FAIR_DIR,
    DEFAULT_DATASET_SIZES_MB, DEFAULT_N_VALUES, DEFAULT_K_VALUES,
    DEFAULT_DUP_LEVELS, DEFAULT_REPS,
)
from lib.common import ALL_NODES, THESIS_DATA_DIR


def _csv_ints(value: str) -> list[int]:
    return [int(item) for item in value.split(",") if item.strip()]


def _csv_strings(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _test_types(value: str) -> list[str]:
    if value == "all":
        return list(TEST_TYPES.keys())
    return [TEST_TYPE_ALIASES.get(item, item) for item in _csv_strings(value)]


def _dup_levels(value: str) -> list[str]:
    mapping = {"low": ["30"], "high": ["70"], "both": ["30", "70"]}
    if value in mapping:
        return mapping[value]
    return _csv_strings(value)


def _default_output_dir(sizes: list[int]) -> Path:
    if len(sizes) == 1:
        size = sizes[0]
        label = f"{size // 1024}gb" if size >= 1024 and size % 1024 == 0 else f"{size}mb"
        return THESIS_DATA_DIR / "revision" / f"fair_benchmarks_{label}"
    return FAIR_DIR


def _has_results(output_dir: Path) -> bool:
    if (output_dir / "checkpoint.json").exists():
        return True
    return any(output_dir.glob("*/*/*MB/*/result.json"))


def _add_run_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dataset", default=",".join(str(s) for s in DEFAULT_DATASET_SIZES_MB))
    parser.add_argument("--engines", default=",".join(ENGINES.keys()))
    parser.add_argument("--methods", default="scp")
    parser.add_argument("--tests", default="all")
    parser.add_argument("--n-values", default=",".join(str(n) for n in DEFAULT_N_VALUES))
    parser.add_argument("--k-values", default=",".join(str(k) for k in DEFAULT_K_VALUES))
    parser.add_argument("--dup", default="both")
    parser.add_argument("--reps", type=int, default=DEFAULT_REPS)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument(
        "--nodes", default="",
        help="pinned comma-separated node names (default: all healthy nodes)")
    parser.add_argument("--yes", action="store_true", help="confirm a long or destructive action")


def _run_kwargs(args) -> dict:
    return {
        "dataset_sizes": _csv_ints(args.dataset),
        "engines": _csv_strings(args.engines),
        "methods": _csv_strings(args.methods),
        "test_types": _test_types(args.tests),
        "n_values": _csv_ints(args.n_values),
        "k_values": _csv_ints(args.k_values),
        "dup_levels": _dup_levels(args.dup),
        "reps": args.reps,
    }


def _print_json(data) -> None:
    print(json.dumps(data, indent=2))


def cmd_paths(args) -> int:
    data = paths_report(args.output_dir)
    if args.json:
        _print_json(data)
    else:
        print(f"Project:   {data['project_root']}")
        print(f"Results:   {data['output_dir']}")
        print(f"Checkpoint:{data['checkpoint']}")
        print(f"Log:       {data['log']}")
        print(f"Ledger:    {data['ledger']}")
        print(f"Temp data: {data['temp_root']} (temporary; both engines use the same bytes)")
        print(f"Results pattern: {data['results_pattern']}")
    return 0


def cmd_plan(args) -> int:
    sizes = _csv_ints(args.dataset)
    output_dir = Path(args.output_dir) if args.output_dir else _default_output_dir(sizes)
    plan = build_plan(
        output_dir,
        sizes, _csv_strings(args.engines), _csv_strings(args.methods),
        _test_types(args.tests), _csv_ints(args.n_values), _csv_ints(args.k_values),
        _dup_levels(args.dup), args.reps)
    if args.json:
        _print_json(plan)
        return 0
    print(f"Output:    {plan['output_dir']}")
    print(f"Total runs:{plan['total_runs']}")
    print(f"Datasets:  {', '.join(str(s) + ' MB' for s in plan['dataset_sizes'])}")
    print(f"Engines:   {', '.join(plan['engines'])}")
    print(f"Methods:   {', '.join(plan['methods'])}")
    print(f"Tests:     {', '.join(plan['test_types'])}")
    print(f"N values:  {plan['n_values']}")
    print(f"K values:  {plan['k_values']}")
    print(f"Dup:       {plan['dup_levels']}")
    print(f"Reps:      {plan['reps']}")
    if plan.get("estimated_hours") is not None:
        print(f"ETA:       ~{plan['estimated_hours']:.1f} h at {plan['avg_run_time_sec']:.1f}s/run")
    else:
        print("ETA:       unknown until the first runs complete")
    peak_gb = max(plan["dataset_sizes"]) * max(plan["n_values"]) * 3 / 1024
    print(f"Storage warning: weak centralized peak is about {peak_gb:.1f} GB on the controller.")
    print("Note: every decentralized v4.1.0 workload must have an identical v2.3.0 run.")
    return 0


def cmd_preflight(args) -> int:
    required_gb = max(_csv_ints(args.dataset)) / 1024 + 2
    report = preflight_report(required_gb=required_gb)
    if args.json:
        _print_json(report)
        return 0 if all(n.get("ok") for n in report["nodes"]) else 1
    print("Nodes:")
    for node in report["nodes"]:
        mark = "OK  " if node.get("ok") else "FAIL"
        print(f"  {mark} {node['node']:10} {node.get('ip', ''):15} "
              f"{node.get('free_gb', '?')} GB free")
    print("Engines:")
    for name, cfg in report["engines"].items():
        mark = "OK  " if cfg.get("exists") else "MISSING"
        print(f"  {mark} {name:10} {cfg['path']} methods={','.join(cfg['methods'])}")
    check = report.get("dataset_check") or {}
    print(f"Dataset determinism: {'OK' if check.get('match') else 'FAIL'} "
          f"{check.get('sha256', check.get('error', ''))}")
    return 0 if all(n.get("ok") for n in report["nodes"]) and check.get("match") else 1


def cmd_run(args) -> int:
    sizes = _csv_ints(args.dataset)
    output_dir = Path(args.output_dir) if args.output_dir else _default_output_dir(sizes)
    if _has_results(output_dir) and not args.resume:
        print(f"Refusing to run: {output_dir} already contains a checkpoint or results.")
        print("Use 'benchmark run --resume' to add a matrix, 'benchmark resume' to retry, "
              "or choose a new --output-dir.")
        return 2
    kwargs = _run_kwargs(args)
    kwargs["dataset_sizes"] = sizes
    plan = build_plan(output_dir, kwargs["dataset_sizes"], kwargs["engines"],
                      kwargs["methods"], kwargs["test_types"], kwargs["n_values"],
                      kwargs["k_values"], kwargs["dup_levels"], kwargs["reps"])
    if not args.yes:
        print(f"Would run {plan['total_runs']} runs into {output_dir}.")
        print("Add --yes to start. Use 'benchmark plan' for the full matrix.")
        return 2
    runner = BenchmarkRunner(output_dir=output_dir)
    runner.run(
        resume=args.resume,
        pinned_nodes=_csv_strings(args.nodes) if args.nodes else None,
        **kwargs)
    return 0


def cmd_resume(args) -> int:
    output_dir = Path(args.output_dir)
    runner = BenchmarkRunner(output_dir=output_dir)
    if not runner.checkpoint_file.exists():
        print(f"No checkpoint at {runner.checkpoint_file}")
        return 2
    stats = runner.reconcile(dry_run=args.dry_run)
    print(f"Reconciled: {stats['results']} valid results, {stats['added']} newly completed, "
          f"{stats['completed']} completed, {stats['failed']} unresolved failures.")
    if args.json:
        _print_json(stats)
    if args.dry_run:
        print("Dry run only; no runs started.")
        return 0
    if not args.yes:
        print("Add --yes to retry the missing runs.")
        return 2
    if args.failed:
        runner.resume_failed()
        return 0
    config = runner.checkpoint.get("config", {})
    if not config:
        print("Checkpoint has no run configuration. Use 'benchmark run' with a new output dir.")
        return 2
    runner.run(
        dataset_sizes=config.get("dataset_sizes", DEFAULT_DATASET_SIZES_MB),
        engines=config.get("engines", list(ENGINES.keys())),
        methods=config.get("methods", ["scp"]),
        test_types=config.get("test_types", list(TEST_TYPES.keys())),
        n_values=config.get("n_values", DEFAULT_N_VALUES),
        k_values=config.get("k_values", DEFAULT_K_VALUES),
        dup_levels=config.get("dup_levels", DEFAULT_DUP_LEVELS),
        reps=config.get("reps", DEFAULT_REPS),
        resume=True,
        best_nodes=config.get("best_nodes"),
        pinned_nodes=config.get("pinned_nodes") or None,
    )
    return 0


def cmd_clean(args) -> int:
    nodes = None
    if args.node:
        nodes = [args.node]
    elif not args.all_nodes:
        nodes = None
    execute = bool(args.yes and not args.dry_run)
    report = clean_tmp(nodes=nodes, dry_run=not execute)
    if args.json:
        _print_json(report)
        return 0
    print(f"Target: {report['target']}  dry_run={report['dry_run']}")
    for item in report["nodes"]:
        if item.get("error"):
            print(f"  FAIL {item['node']}: {item['error']}")
        else:
            print(f"  OK   {item['node']:10} "
                  f"{item.get('before_bytes', 0) / (1024**3):.2f} GB -> "
                  f"{item.get('after_bytes', 0) / (1024**3):.2f} GB")
    if not execute:
        print("Dry run only. Add --yes to remove /tmp/fair. Results are never touched.")
    return 0


def cmd_status(args) -> int:
    data = status_report(args.output_dir)
    if args.json:
        _print_json(data)
    else:
        print(f"Output:   {data['output_dir']}")
        print(f"Session:  {'active' if data['active'] else 'inactive'}")
        print(f"Runs:     {data['completed']}/{data['total_runs']} completed, "
              f"{data['permanent_failures']} failed, {data['errors']} errors")
        print(f"Results:  {data['result_files']} files")
        for engine, count in sorted(data.get("by_engine", {}).items()):
            print(f"  {engine}: {count}")
        print(f"Pairs:    {data['paired_cells']} complete, "
              f"{data['unpaired_cells']} unpaired, "
              f"{data['pair_mismatches']} mismatched, {data['invalid_cells']} invalid")
        if data.get("disk_free_gb") is not None:
            print(f"Disk free: {data['disk_free_gb']} GB")
    return 0


def cmd_stop(args) -> int:
    signal = Path("/tmp/fair_stop.signal")
    signal.write_text("stop\n")
    print(f"Stop requested: {signal}. The runner exits after the current attempt.")
    return 0


def cmd_help(args, parser: argparse.ArgumentParser) -> int:
    target = getattr(args, "help_command", None)
    if target and target in CORE_COMMANDS:
        spec = CORE_COMMANDS[target]
        print(f"{spec['cli']}: {spec['desc']}")
        print(f"Usage: {spec['usage']}")
        return 0
    for name, spec in CORE_COMMANDS.items():
        print(f"  {name:10} {spec['desc']}")
    print("\nRun 'benchmark <command> --help' for options.")
    return 0


def cmd_tui(args) -> int:
    from lib.tui import FairBenchTUI
    FairBenchTUI().run()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="benchmark",
        description="Fair benchmark CLI and TUI for v2.3.0 (centralized) vs v4.1.0 (decentralized).",
    )
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("tui", help="Open the interactive TUI")
    p.set_defaults(func=cmd_tui)

    p = sub.add_parser("paths", help="Show dataset and result paths")
    p.add_argument("--json", action="store_true")
    p.add_argument("--output-dir", default=str(FAIR_DIR))
    p.set_defaults(func=cmd_paths)

    p = sub.add_parser("plan", help="Preview the run matrix and ETA")
    _add_run_args(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("preflight", help="Check nodes, disk, engines, and dataset determinism")
    p.add_argument("--dataset", default="5120", help="largest dataset size in MB")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_preflight)

    p = sub.add_parser("run", help="Run a clean benchmark matrix")
    _add_run_args(p)
    p.add_argument("--resume", action="store_true",
                   help="append this matrix to an existing checkpoint")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("resume", help="Reconcile results and retry pending or failed runs")
    p.add_argument("--output-dir", default=str(FAIR_DIR))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--failed", action="store_true", help="retry only permanent failures")
    p.add_argument("--pending", action="store_true", help="retry missing runs (default)")
    p.add_argument("--reconcile", action="store_true", help="reconcile before retrying (default)")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_resume)

    p = sub.add_parser("clean", help="Remove only /tmp/fair (dry-run by default)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--yes", action="store_true", help="actually delete /tmp/fair")
    p.add_argument("--all-nodes", action="store_true", help="all live nodes (default)")
    p.add_argument("--node", default="", help="one node name")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_clean)

    p = sub.add_parser("status", help="Show progress and failures")
    p.add_argument("--output-dir", default=str(FAIR_DIR))
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("stop", help="Stop after the current run")
    p.set_defaults(func=cmd_stop)

    p = sub.add_parser("help", help="Show command help")
    p.add_argument("help_command", nargs="?")
    p.set_defaults(func=lambda args: cmd_help(args, parser))
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        return cmd_tui(args)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
