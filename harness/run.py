#!/usr/bin/env python3
"""
Fair Benchmark Suite — Entry Point

With no arguments this starts the TUI. With a subcommand it runs the CLI:

    benchmark paths
    benchmark plan --dataset 5120
    benchmark preflight
    benchmark run --dataset 5120 --nodes server1,server3 --yes
    benchmark resume --dry-run
    benchmark clean --dry-run
    benchmark status
    benchmark stop
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import ENGINES, TEST_TYPES, FAIR_DIR
from lib.actions import BenchmarkRunner
from lib.styles import cyan, green, red, dim, tick, cross, bold, HEADER_LINE, SUBHEADER_LINE

LEGACY_FLAGS = {
    "--batch", "--smoke", "--deploy", "--resume", "--resume-failed", "--output-dir",
}
CLI_COMMANDS = {
    "tui", "paths", "plan", "preflight", "run", "resume", "clean", "status",
    "stop", "help",
}


def do_fast_deploy():
    """Deploy binaries to all nodes before benchmark."""
    from lib.common import ALL_NODES, detect_live_nodes
    live = detect_live_nodes(9)
    for node_name, _, _ in live:
        ip = ALL_NODES[node_name]
        for ename, ecfg in ENGINES.items():
            src = Path(ecfg["path"])
            if not src.exists():
                print(f"  {cross()} {red(f'{ename}: binary not found at {src}')}")
                continue
            dst = f"/tmp/dedup_{ename}"
            print(f"  {dim('Deploying')} {ename} {dim('→')} {node_name} ({ip})")
            import subprocess
            r = subprocess.run(
                f"scp -o ConnectTimeout=5 {src} {ip}:{dst}",
                shell=True, capture_output=True, text=True, timeout=30)
            if r.returncode != 0:
                print(f"  {cross()} {red(f'Failed to deploy to {node_name}: {r.stderr.strip()}')}")
            else:
                subprocess.run(
                    f"ssh -o ConnectTimeout=5 {ip} 'chmod +x {dst}'",
                    shell=True, capture_output=True, timeout=10)


def legacy_main():
    parser = argparse.ArgumentParser(
        description="Fair Benchmark Suite — legacy non-interactive mode")
    parser.add_argument("--batch", type=str, help="Path to batch config JSON")
    parser.add_argument("--smoke", action="store_true", help="Run smoke test and exit")
    parser.add_argument("--deploy", action="store_true", help="Deploy binaries and exit")
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoint")
    parser.add_argument("--resume-failed", action="store_true",
                        help="Retry permanently failed runs from checkpoint")
    parser.add_argument("--output-dir", type=str, help="Output directory")
    args = parser.parse_args()

    if args.deploy:
        do_fast_deploy()
        return

    if args.smoke:
        runner = BenchmarkRunner()
        ok = runner.smoke_test()
        sys.exit(0 if ok else 1)

    if args.resume_failed:
        output_dir = args.output_dir or str(FAIR_DIR)
        runner = BenchmarkRunner(output_dir=output_dir)
        runner.resume_failed()
        return

    if args.batch:
        print()
        print(cyan(HEADER_LINE))
        print(cyan(bold("  Fair Benchmark — Batch Mode")))
        print(cyan(HEADER_LINE))
        print(f"  {bold('Ctrl+b')} then {bold('d')}  {dim('to detach')}      "
              f"{dim('Leave session running in background')}")
        print(f"  {bold('Ctrl+b')} then {bold('[')}  {dim('to scroll')}     "
              f"{dim('Browse output history (q to quit scroll)')}")
        print(cyan(SUBHEADER_LINE))
        print(f"  {dim('Re-attach:')} {bold('tmux attach -t fair-benchmark')}")
        print(cyan(HEADER_LINE))
        print()
        import time
        time.sleep(3)
        cfg_path = Path(args.batch)
        if not cfg_path.exists():
            print(f"{red('Batch config not found:')} {cfg_path}")
            sys.exit(1)
        cfg = json.loads(cfg_path.read_text())
        output_dir = cfg.get("output_dir")
        runner = BenchmarkRunner(output_dir=output_dir)
        ds = cfg.get("dataset_sizes", [10, 100, 500, 1024, 3072, 5120])
        en = cfg.get("engines", list(ENGINES.keys()))
        mt = cfg.get("methods", ["scp", "minio"])
        tt = cfg.get("test_types", list(TEST_TYPES.keys()))
        nv = cfg.get("n_values", [1, 2, 3, 4])
        kv = cfg.get("k_values", [1, 2, 4, 8])
        dl = cfg.get("dup_levels", ["low", "high"])
        rp = cfg.get("reps", 3)
        resume = cfg.get("resume", False)
        best_nodes = cfg.get("best_nodes")
        node_pool = cfg.get("node_pool")
        pinned_nodes = cfg.get("pinned_nodes")
        runner.run(dataset_sizes=ds, engines=en, methods=mt,
                   test_types=tt, n_values=nv, k_values=kv,
                   dup_levels=dl, reps=rp, resume=resume, best_nodes=best_nodes,
                   node_pool=node_pool, pinned_nodes=pinned_nodes)
        return

    # No batch config and no destructive mode: keep the legacy TUI.
    from lib.tui import FairBenchTUI
    FairBenchTUI().run()


def main():
    argv = sys.argv[1:]
    if not argv:
        from lib.tui import FairBenchTUI
        FairBenchTUI().run()
        return
    if argv[0] in CLI_COMMANDS or argv[0] in ("-h", "--help"):
        from lib.cli import main as cli_main
        sys.exit(cli_main(argv))
    if any(arg in LEGACY_FLAGS for arg in argv):
        legacy_main()
        return
    from lib.cli import main as cli_main
    sys.exit(cli_main(argv))


if __name__ == "__main__":
    main()
