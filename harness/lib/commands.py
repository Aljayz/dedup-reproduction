"""Canonical command descriptions shared by the CLI and TUI."""

CORE_COMMANDS = {
    "run": {
        "tui": "/run",
        "cli": "run",
        "desc": "Run a paired benchmark after preflight checks",
        "usage": "benchmark run --dataset 5120 --nodes server1,server3 --yes",
    },
    "paths": {
        "tui": "/paths",
        "cli": "paths",
        "desc": "Show where datasets and results are stored",
        "usage": "benchmark paths [--json]",
    },
    "plan": {
        "tui": "/plan",
        "cli": "plan",
        "desc": "Preview matrix, run count, ETA, and output paths",
        "usage": "benchmark plan --dataset 5120 --engines v2.3.0,v4.1.0",
    },
    "preflight": {
        "tui": "/preflight",
        "cli": "preflight",
        "desc": "Check nodes, disk, engines, and dataset determinism",
        "usage": "benchmark preflight [--json]",
    },
    "resume": {
        "tui": "/resume",
        "cli": "resume",
        "desc": "Reconcile results and retry pending or failed runs",
        "usage": "benchmark resume [--dry-run] [--failed|--pending] [--yes]",
    },
    "clean": {
        "tui": "/clean",
        "cli": "clean",
        "desc": "Safely remove only /tmp/fair; results are never touched",
        "usage": "benchmark clean [--dry-run] [--yes] [--all-nodes|--node NAME]",
    },
    "status": {
        "tui": "/status",
        "cli": "status",
        "desc": "Show per-engine progress, failures, and session state",
        "usage": "benchmark status [--json]",
    },
    "stop": {
        "tui": "/stop",
        "cli": "stop",
        "desc": "Stop gracefully after the current run",
        "usage": "benchmark stop",
    },
    "help": {
        "tui": "/help",
        "cli": "help",
        "desc": "Show command help",
        "usage": "benchmark help [command]",
    },
    "tui": {
        "tui": None,
        "cli": "tui",
        "desc": "Open the interactive TUI",
        "usage": "benchmark tui",
    },
}

# Commands that remain TUI-only because they are interactive views.
TUI_ONLY_COMMANDS = {
    "/list": "Show nodes/engines/config",
    "/follow": "Live tail log (arrows scroll, q quit)",
    "/attach": "Attach to running tmux session",
    "/kill": "Kill running benchmark",
    "/export": "Generate thesis_ledger.json",
    "/validate": "Validate all result files",
    "/clear": "Clear screen",
    "/set_dir": "Save named dir (-n name) [-p path]",
    "/details": "Show system details",
    "/dashboard": "Show detailed benchmark report",
    "/quit": "Exit",
    "/purge": "Legacy destructive purge; use /clean for temp data",
    "/clean_node": "Deprecated alias for /clean",
    "/resume_failed": "Deprecated alias for /resume --failed",
}


def tui_commands() -> dict[str, str]:
    commands = {
        spec["tui"]: spec["desc"]
        for spec in CORE_COMMANDS.values()
        if spec.get("tui")
    }
    commands.update(TUI_ONLY_COMMANDS)
    return commands
