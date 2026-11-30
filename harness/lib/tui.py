import asyncio
import json
import re
import os
import shutil
import subprocess
import time
from pathlib import Path

from lib.common import ALL_NODES, NODE_NAMES, detect_live_nodes, THESIS_DATA_DIR

from lib.config import (
    ENGINES, TEST_TYPES, TEST_TYPE_ALIASES,
    DEFAULT_DATASET_SIZES_MB, DEFAULT_N_VALUES, DEFAULT_K_VALUES,
    DEFAULT_DUP_LEVELS, DEFAULT_DUP_PCTS, DEFAULT_REPS,
    FAIR_DIR, HISTORY_FILE, PATHS_FILE, PROFILES_FILE, TMUX_SESSION,
)
from lib.styles import (
    render_wordmark, HEADER_LINE, SUBHEADER_LINE,
    cyan, cyan_bold, green, green_bold, red, red_bold,
    yellow, blue, white, dim, bold, tick, cross, warn,
)
from lib.actions import (
    BenchmarkRunner, build_plan, clean_tmp, paths_report, status_report,
    preflight_report, reconcile_checkpoint, scan_results,
)
from lib.commands import tui_commands

from prompt_toolkit.application import Application, get_app
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.document import Document
from prompt_toolkit.filters import Condition, has_completions, has_focus, is_done
from prompt_toolkit.formatted_text import ANSI
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.containers import ConditionalContainer, Float, FloatContainer, HSplit, Window, WindowAlign
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.layout.menus import CompletionsMenuControl
from prompt_toolkit.layout.processors import Processor, Transformation, TransformationInput
from prompt_toolkit.styles import Style
from prompt_toolkit.widgets import TextArea


_ANSI_STYLES = {
    "0": "",
    "1": "bold",
    "90": "fg:#666666",
    "91": "fg:#d75f5f",
    "92": "fg:#5faf5f",
    "93": "fg:#d7af5f",
    "94": "fg:#5f87d7",
    "96": "fg:#5fafaf",
    "48;5;235": "bg:#262626",
    "48;5;238": "bg:#444444",
}


def _merge_ansi_code(code: str, into: set[str]) -> None:
    if code == "0":
        into.clear()
        return
    s = _ANSI_STYLES.get(code)
    if s:
        if s:
            into.add(s)
            return
    for p in code.split(";"):
        s = _ANSI_STYLES.get(p)
        if s:
            into.add(s)


class ANSIProcessor(Processor):
    def apply_transformation(self, ti: TransformationInput) -> Transformation:
        new_frags: list[tuple[str, str]] = []
        active: set[str] = set()
        for style, text in ti.fragments:
            if "\x1b" not in text:
                new_frags.append((style, text))
                continue
            i = 0
            while i < len(text):
                if text[i] == "\x1b":
                    j = text.find("m", i)
                    if j == -1:
                        new_frags.append((style, text[i:]))
                        break
                    _merge_ansi_code(text[i + 2 : j], active)
                    i = j + 1
                else:
                    s = i
                    while i < len(text) and text[i] != "\x1b":
                        i += 1
                    seg = text[s:i]
                    if seg:
                        combined = " ".join(sorted(active))
                        if style and combined:
                            final = f"{style} {combined}"
                        else:
                            final = style or combined
                        new_frags.append((final, seg))
        return Transformation(new_frags)


COMMANDS = tui_commands()

COMMAND_FLAGS = {
    "/run": ["-d", "--dataset", "-e", "--engines", "-m", "--methods",
             "-t", "--tests", "-n", "--nodes", "-k", "--threads",
             "--dup", "--dup-pct", "--reps", "--smoke", "--resume",
                 "--scope", "--start", "--profile", "--save-profile",
                 "--list-profiles", "-s", "-r", "--best", "--force", "--pool",
                 "--pin"],
    "/list": ["nodes", "engines", "config", "diff"],
    "/set_dir": ["-n", "--name", "-p", "--path"],
    "/clean": ["--dry-run", "--yes", "--node", "--all-nodes"],
    "/clean_node": ["-n", "--node"],
    "/resume": ["--dry-run", "--failed", "--pending", "--reconcile", "--yes"],
    "/plan": ["-d", "--dataset", "-e", "--engines", "-m", "--methods",
              "-t", "--tests", "-n", "--n-values", "-k", "--threads",
              "--dup", "--dup-pct", "--reps", "--json"],
    "/preflight": ["--json"],
    "/paths": ["--json"],
}

COMMAND_FLAG_VALUES = {
    "/run": {
        "--dataset": [str(s) for s in DEFAULT_DATASET_SIZES_MB]
                     + ["10,100,500", "10,100,500,1024,3072,5120"],
        "--engines": list(ENGINES.keys()) + ["all"],
        "--methods": ["scp", "minio", "both"],
        "--tests": list(TEST_TYPES.keys()) + ["all", "seq,mpi,hybrid",
                                               "seq,mpi,hybrid,strong,weak"],
        "--nodes": ["1,2,3,4", "1,2,3", "1,2", "1"],
        "--threads": ["1,2,4,8", "1,2,4", "1,2", "1"],
        "--dup": ["low", "high", "both"],
        "--dup-pct": [],
        "--reps": ["1", "3", "5"],
        "--scope": ["strong", "weak"],
        "--best": [str(i) for i in range(1, 10)],
        "--pin": NODE_NAMES,
    },
    "/clean": {
        "--node": NODE_NAMES,
    },
    "/clean_node": {
        "--node": NODE_NAMES,
    },
}

_DUP_ALIAS = {"low": ["30"], "high": ["70"], "both": ["30", "70"]}

# Alias map: short → canonical for /run (used for value lookup normalization)
_ALIASES = {
    "-d": "--dataset", "-e": "--engines", "-m": "--methods",
    "-t": "--tests", "-n": "--nodes", "-k": "--threads",
    "-r": "--reps", "-s": "--smoke",
}


class BenchmarkCompleter(Completer):
    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        words = text.split()
        if not words:
            return
        if text.endswith(" "):
            prefix = ""
            current = ""
        else:
            current = words[-1]
            prefix = current

        # First word → complete command names
        if len(words) == 1 and not text.endswith(" "):
            for cmd, desc in COMMANDS.items():
                if cmd.startswith(current):
                    yield Completion(cmd, start_position=-len(current), display_meta=desc)
            return

        cmd = words[0]
        flags = COMMAND_FLAGS.get(cmd)
        if flags is None:
            return

        if text.endswith(" "):
            prev = words[-1] if words else ""
        else:
            prev = words[-2] if len(words) >= 2 else ""

        # Try per-command values, then fall back to alias resolution
        values = []
        vals = COMMAND_FLAG_VALUES.get(cmd, {})
        if prev in vals:
            values = vals[prev]
        else:
            canonical = _ALIASES.get(prev, prev)
            if canonical in vals:
                values = vals[canonical]

        for v in values:
            if v.startswith(prefix):
                yield Completion(v, start_position=-len(prefix))

        # Only suggest flags when prev is not itself a flag (user is starting a new arg)
        if prev not in flags and prev not in _ALIASES:
            for flag in sorted(flags):
                if flag.startswith(prefix) and flag not in words:
                    yield Completion(flag, start_position=-len(prefix))


class FairBenchTUI:
    def __init__(self):
        self._output_dir = self._resolve_output_dir()
        self.runner = BenchmarkRunner(output_dir=self._output_dir)
        self.follow_enabled = False
        self._output_buffer = Buffer()
        self._confirm_callback = None
        self._last_log_size = 0
        self._info_text = ""
        self._browse_mode = False
        self._browse_path = None
        self._browse_entries: list[tuple[str, Path | None]] = []
        self._browse_idx = 0
        self._set_dir_name = ""
        self._run_config: dict[str, any] = {}
        self._wizard_steps: list[tuple] = []
        self._wizard_idx = 0

    def _resolve_output_dir(self):
        try:
            paths = json.loads(PATHS_FILE.read_text()) if PATHS_FILE.exists() else {}
            for name in ("output", "fair_benchmarks", "benchmarks"):
                if name in paths:
                    return Path(paths[name])
        except Exception:
            pass
        return FAIR_DIR

    def _refresh_output_dir(self):
        self._output_dir = self._resolve_output_dir()
        self.runner = BenchmarkRunner(output_dir=self._output_dir)

    # --- Output helpers ---

    def _append_output(self, text):
        doc = self._output_buffer.document
        new_text = (doc.text + "\n" + text).strip()
        self._output_buffer.set_document(Document(
            text=new_text,
            cursor_position=len(new_text),
        ))

    def _set_output(self, text):
        self._output_buffer.set_document(Document(
            text=text,
            cursor_position=len(text),
        ))

    def _clear_output(self):
        self._output_buffer.set_document(Document(text="", cursor_position=0))

    # --- Info bar ---

    async def _refresh_info(self):
        loop = asyncio.get_event_loop()
        try:
            live = await loop.run_in_executor(None, detect_live_nodes, 9)
            live_count = len(live)
        except Exception:
            live_count = "?"
        try:
            cp = await loop.run_in_executor(
                None, lambda: json.loads((self._output_dir / "checkpoint.json").read_text()))
            done = len(cp.get("completed", []))
        except Exception:
            done = 0
        try:
            r = await loop.run_in_executor(
                None, lambda: subprocess.run(
                    f"tmux has-session -t {TMUX_SESSION} 2>/dev/null",
                    shell=True, capture_output=True, timeout=3))
            active = "ACTIVE" if r.returncode == 0 else "inactive"
        except Exception:
            active = "?"
        self._info_text = (
            f"  {white(bold('FAIR BENCHMARK'))}  |  "
            f"{white(bold('v1.0'))}  |  "
            f"{white(bold('Nodes:'))} {live_count}/9  "
            f"{white(bold('Done:'))} {done}  "
            f"{white(bold('Session:'))} {active}"
        )
        try:
            get_app().invalidate()
        except Exception:
            pass

    # --- Layout ---

    def _build_layout(self):
        wordmark_lines = render_wordmark()
        wordmark_window = Window(
            content=FormattedTextControl(lambda: ANSI(wordmark_lines)),
            height=len(wordmark_lines.splitlines()),
            align=WindowAlign.CENTER,
        )

        self._info_text = (
            f"  {white(bold('FAIR BENCHMARK'))}  |  "
            f"{white(bold('v1.0'))}  |  "
            f"{dim('detecting...')}"
        )
        info_window = Window(
            content=FormattedTextControl(lambda: ANSI(self._info_text)),
            height=1,
            style="bg:#222222",
        )

        sep = Window(height=1, char="\u2500", style="class:sep")

        output_window = Window(
            content=BufferControl(
                buffer=self._output_buffer,
                input_processors=[ANSIProcessor()],
            ),
            wrap_lines=True,
            always_hide_cursor=True,
        )
        self._output_window = output_window

        self._input = TextArea(
            height=1,
            prompt=ANSI(cyan("> ")),
            multiline=False,
            wrap_lines=False,
            style="class:input",
            accept_handler=self._on_submit,
            completer=BenchmarkCompleter(),
            complete_while_typing=True,
            history=FileHistory(HISTORY_FILE),
        )

        status_window = Window(
            content=FormattedTextControl(self._get_status_lines),
            height=1,
            style="bg:#333333",
        )

        cols = shutil.get_terminal_size().columns
        root = FloatContainer(
            content=HSplit([
                wordmark_window,
                sep,
                info_window,
                output_window,
                sep,
                self._input,
                status_window,
            ]),
            floats=[
                Float(
                    content=ConditionalContainer(
                        content=Window(
                            content=CompletionsMenuControl(),
                            height=Dimension(min=1),
                            style="class:completion-menu",
                        ),
                        filter=has_completions & ~is_done,
                    ),
                    xcursor=True,
                    width=cols,
                    bottom=3,
                    attach_to_window=self._input.window,
                ),
            ],
        )

        return Layout(root, focused_element=self._input)

    def _get_status_lines(self):
        if self.follow_enabled:
            return [("", "  \u2191\u2193 scroll  PgUp/PgDn page  q stop follow  Tab focus")]

        return [("", "  \u2191\u2193 scroll  PgUp/PgDn page  Tab focus  /cmd  Ctrl+C quit")]

    # --- Command submission ---

    def _on_submit(self, buffer):
        if self._confirm_callback:
            cb = self._confirm_callback
            self._confirm_callback = None
            cb(buffer)
            return

        if self._browse_mode:
            self._browse_accept()
            return

        text = buffer.text.strip()
        if not text:
            return

        buffer.append_to_history()
        self._append_output(f"> {text}")
        buffer.text = ""
        self._handle_command(text)
        get_app().invalidate()

    def _on_confirm(self, buffer):
        text = buffer.text.strip().lower()
        buffer.text = ""
        if text == "y":
            self._spawn_background()
        else:
            self._append_output("  Cancelled")
        get_app().layout.focus(self._input.window)
        get_app().invalidate()

    # --- Command dispatch ---

    def _handle_command(self, text):
        parts = text.split()
        cmd = parts[0]
        args = parts[1:]

        if cmd in ("/quit", "/q", "/exit"):
            get_app().exit()
        elif cmd in ("/help", "/h"):
            self._cmd_help()
        elif cmd in ("/run", "/r"):
            self._cmd_run(args)
        elif cmd in ("/list", "/ls"):
            self._cmd_list(args)
        elif cmd in ("/status", "/s"):
            self._cmd_status()
        elif cmd in ("/follow", "/f", "/tail"):
            self._cmd_follow()
        elif cmd == "/attach":
            self._cmd_attach()
        elif cmd == "/kill":
            self._cmd_kill()
        elif cmd == "/export":
            self._cmd_export()
        elif cmd == "/validate":
            self._cmd_validate()
        elif cmd == "/resume":
            self._cmd_resume(args)
        elif cmd == "/resume_failed":
            self._cmd_resume_failed()
        elif cmd == "/paths":
            self._cmd_paths(args)
        elif cmd == "/plan":
            self._cmd_plan(args)
        elif cmd == "/preflight":
            self._cmd_preflight(args)
        elif cmd == "/clean":
            self._cmd_clean(args)
        elif cmd == "/dashboard":
            self._cmd_dashboard()
        elif cmd == "/stop":
            self._cmd_stop()
        elif cmd == "/clear":
            self._cmd_clear()
        elif cmd == "/set_dir":
            self._cmd_set_dir(args)
        elif cmd == "/purge":
            self._cmd_purge(args)
        elif cmd == "/clean_node":
            self._cmd_clean_node(args)
        elif cmd == "/details":
            self._cmd_details()
        else:
            self._append_output(f"  Unknown: {text}")

    # --- Command implementations ---

    def _cmd_help(self):
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  Commands:")
        for cmd, desc in COMMANDS.items():
            self._append_output(f"    {cmd:18} {desc}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  Test types:")
        self._append_output(f"    seq       N=1, K=1            Single-process")
        self._append_output(f"    mpi       N>1, K=1            MPI-only")
        self._append_output(f"    hybrid    N>1, K>1            MPI+Pthreads")
        self._append_output(f"    strong    all N,K             Fixed dataset")
        self._append_output(f"    weak      all N,K             Per-node scaled")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  Quick start:")
        self._append_output(f"    /paths                 Show dataset/result paths")
        self._append_output(f"    /preflight             Check nodes, disk, engines, dataset hash")
        self._append_output(f"    /plan                  Preview matrix and ETA")
        self._append_output(f"    /run --dataset 5120 --engines v2.3.0,v4.1.0")
        self._append_output(f"    /run --start           Launch the configured matrix")
        self._append_output(f"    /resume --dry-run      Reconcile results before retrying")
        self._append_output(f"    /clean                 Dry-run /tmp/fair cleanup")
        self._append_output(f"  CLI: benchmark help | benchmark paths | benchmark preflight")

    def _cmd_run(self, args):
        if not args:
            self._start_wizard()
            return

        i = 0
        has_start = False
        has_smoke = False
        while i < len(args):
            a = args[i]
            if a in ("-d", "--dataset"):
                i += 1
                if i < len(args):
                    self._run_config["dataset_sizes"] = [int(x) for x in args[i].split(",")]
            elif a in ("-e", "--engines"):
                i += 1
                if i < len(args):
                    v = args[i]
                    self._run_config["engines"] = list(ENGINES.keys()) if v == "all" else v.split(",")
            elif a in ("-m", "--methods"):
                i += 1
                if i < len(args):
                    v = args[i]
                    self._run_config["methods"] = ["scp", "minio"] if v == "both" else v.split(",")
            elif a in ("-t", "--tests"):
                i += 1
                if i < len(args):
                    v = args[i]
                    if v == "all":
                        self._run_config["test_types"] = list(TEST_TYPES.keys())
                    else:
                        types = [TEST_TYPE_ALIASES.get(t, t) for t in v.split(",")]
                        self._run_config["test_types"] = types
            elif a in ("-n", "--nodes"):
                i += 1
                if i < len(args):
                    self._run_config["n_values"] = [int(x) for x in args[i].split(",")]
            elif a in ("-k", "--threads"):
                i += 1
                if i < len(args):
                    self._run_config["k_values"] = [int(x) for x in args[i].split(",")]
            elif a == "--dup":
                i += 1
                if i < len(args):
                    v = args[i]
                    pcts = _DUP_ALIAS.get(v, [v])
                    self._run_config["dup_pcts"] = [int(x) for x in pcts]
            elif a == "--dup-pct":
                i += 1
                if i < len(args):
                    self._run_config["dup_pcts"] = [int(x) for x in args[i].split(",")]
            elif a in ("-r", "--reps"):
                i += 1
                if i < len(args):
                    self._run_config["reps"] = int(args[i])
            elif a in ("-s", "--smoke"):
                has_smoke = True
            elif a == "--resume":
                self._run_config["resume"] = True
            elif a == "--scope":
                i += 1
                if i < len(args):
                    self._run_config["scope"] = args[i]
            elif a == "--best":
                i += 1
                if i < len(args):
                    self._run_config["best_nodes"] = int(args[i])
            elif a == "--force":
                self._run_config["force"] = True
            elif a == "--pool":
                i += 1
                if i < len(args):
                    self._run_config["node_pool"] = args[i].split(",")
            elif a == "--pin":
                i += 1
                if i < len(args):
                    self._run_config["pinned_nodes"] = args[i].split(",")
            elif a == "--start":
                has_start = True
            elif a == "--profile":
                i += 1
                if i < len(args):
                    self._load_profile(args[i])
            elif a == "--save-profile":
                i += 1
                if i < len(args):
                    self._save_profile(args[i])
            elif a == "--list-profiles":
                self._list_profiles()
                return
            i += 1

        if has_smoke:
            self._append_output(f"  Running smoke test...")
            ok = self.runner.smoke_test()
            if ok:
                self._append_output(f"  {tick()} Smoke test passed")
            else:
                self._append_output(f"  {cross()} Smoke test failed")
            return

        if has_start:
            self._run_execute()
        else:
            self._run_show_config()

    def _load_profile(self, name):
        if not PROFILES_FILE.exists():
            self._append_output(f"  {cross()} No saved profiles")
            return
        profiles = json.loads(PROFILES_FILE.read_text())
        if name not in profiles:
            self._append_output(f"  {cross()} Profile '{name}' not found")
            return
        self._run_config.update(profiles[name])
        self._append_output(f"  {tick()} Loaded profile: {name}")

    def _save_profile(self, name):
        if not self._run_config:
            self._append_output(f"  {cross()} No config to save")
            return
        profiles = json.loads(PROFILES_FILE.read_text()) if PROFILES_FILE.exists() else {}
        profiles[name] = dict(self._run_config)
        PROFILES_FILE.parent.mkdir(parents=True, exist_ok=True)
        PROFILES_FILE.write_text(json.dumps(profiles, indent=2))
        self._append_output(f"  {tick()} Saved profile: {name}")
        get_app().invalidate()

    def _list_profiles(self):
        if not PROFILES_FILE.exists():
            self._append_output(f"  No saved profiles")
            return
        profiles = json.loads(PROFILES_FILE.read_text())
        if not profiles:
            self._append_output(f"  No saved profiles")
            return
        self._append_output(f"  Saved profiles:")
        for name, cfg in sorted(profiles.items()):
            keys = ", ".join(cfg.keys())
            self._append_output(f"    {name}: {keys}")

    def _run_get_config(self):
        ds = self._run_config.get("dataset_sizes", DEFAULT_DATASET_SIZES_MB)
        en = self._run_config.get("engines", list(ENGINES.keys()))
        mt = self._run_config.get("methods", ["scp", "minio"])
        tt = self._run_config.get("test_types", list(TEST_TYPES.keys()))
        nv = self._run_config.get("n_values", DEFAULT_N_VALUES)
        kv = self._run_config.get("k_values", DEFAULT_K_VALUES)
        dp = self._run_config.get("dup_pcts", DEFAULT_DUP_PCTS)
        rp = self._run_config.get("reps", DEFAULT_REPS)
        scope = self._run_config.get("scope")
        if scope:
            tt = [t for t in tt if t not in ("strong", "weak")]
            tt.append(scope)
        return ds, en, mt, tt, nv, kv, dp, rp

    def _run_show_config(self):
        ds, en, mt, tt, nv, kv, dp, rp = self._run_get_config()
        total = self._compute_total(ds, en, mt, tt, nv, kv, dp, rp)
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  {bold('Current config:')}")
        self._append_output(f"    Engines: {', '.join(en)}")
        self._append_output(f"    Methods: {', '.join(mt)}")
        self._append_output(f"    Tests:   {', '.join(TEST_TYPES[t]['label'] for t in tt)}")
        self._append_output(f"    Dataset: {', '.join(f'{s} MB' for s in ds)}")
        self._append_output(f"    Nodes:   {', '.join(str(x) for x in nv)}")
        self._append_output(f"    Threads: {', '.join(str(x) for x in kv)}")
        self._append_output(f"    Dup %:   {', '.join(str(x) for x in dp)}")
        self._append_output(f"    Reps:    {rp}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"    Total runs: {total}")
        self._append_output(f"  {HEADER_LINE}")
        best = self._run_config.get("best_nodes")
        if best:
            self._append_output(f"    Best:    {best} nodes (storage-optimized)")
        pinned = self._run_config.get("pinned_nodes")
        if pinned:
            self._append_output(f"    Pinned:  {', '.join(pinned)}")
        self._append_output(f"  Use /run --start to run, or set parameters with /run --param value")
        get_app().invalidate()

    def _run_execute(self):
        ds, en, mt, tt, nv, kv, dp, rp = self._run_get_config()
        total = self._compute_total(ds, en, mt, tt, nv, kv, dp, rp)
        if total == 0:
            self._append_output(f"  {warn()} No runs match filter")
            return
        is_force = self._run_config.get("force", False)
        resume = self._run_config.get("resume", False)
        if not resume and not is_force:
            cp_file = self._output_dir / "checkpoint.json"
            if cp_file.exists():
                try:
                    cp = json.loads(cp_file.read_text())
                    done = len(cp.get("completed", []))
                    total_existing = cp.get("total_runs", 0)
                except Exception:
                    done = 0
                if done > 0:
                    self._append_output(
                        f"  {warn()} Checkpoint exists: {done}/{total_existing} runs done ({total} new)")
                    self._append_output(f"  Use --resume to continue or --force to overwrite")
                    return
        dup_levels = [str(x) for x in dp]

        tmp_cfg = Path("/tmp/fair_bench_config.json")
        cfg_data = {
            "dataset_sizes": ds, "engines": en, "methods": mt,
            "test_types": tt, "n_values": nv, "k_values": kv,
            "dup_levels": dup_levels, "reps": rp,
            "output_dir": str(self._output_dir),
            "resume": self._run_config.get("resume", False),
            "best_nodes": self._run_config.get("best_nodes"),
            "node_pool": self._run_config.get("node_pool"),
            "pinned_nodes": self._run_config.get("pinned_nodes"),
        }
        tmp_cfg.write_text(json.dumps(cfg_data))
        script_path = Path(__file__).resolve().parent.parent / "run.py"
        cmd = f"python3 {script_path} --batch {tmp_cfg}"
        tmux_cmd = f"tmux new-session -d -s {TMUX_SESSION} '{cmd}'"
        r = subprocess.run(tmux_cmd, shell=True, capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            subprocess.run(
                f"tmux set -t {TMUX_SESSION} status-format[0] '#[fg=cyan]Ctrl+b then d to detach'",
                shell=True, capture_output=True, timeout=3)
            self._append_output(f"  {tick()} Benchmark started ({total} runs, session: {TMUX_SESSION})")
            self._append_output(f"  Use /status for progress, /attach to view output")
            self._append_output(f"  Detach: Ctrl+b then d")
        else:
            self._append_output(f"  {cross()} Failed: {r.stderr}")

    def _compute_total(self, ds, en, mt, tt, nv, kv, dp, rp):
        total = 0
        for s in ds:
            for e in en:
                cfg = ENGINES[e]
                for m in mt:
                    if m not in cfg["methods"]:
                        continue
                    for tk in tt:
                        fn = TEST_TYPES[tk]["filter"]
                        for n in nv:
                            for k in kv:
                                if not fn(n, k):
                                    continue
                                total += len(dp) * rp
        return total

    # --- Configuration wizard ---

    def _start_wizard(self):
        self._wizard_steps = [
            ("dataset_sizes",
             f"Dataset sizes  [{', '.join(str(s) for s in self._run_config.get('dataset_sizes', DEFAULT_DATASET_SIZES_MB))}]: ",
             lambda v: [int(x) for x in v.split(",")] if v else DEFAULT_DATASET_SIZES_MB),
            ("engines",
             f"Engines  [{', '.join(self._run_config.get('engines', list(ENGINES.keys())))}]  (all): ",
             lambda v: list(ENGINES.keys()) if v == "all" else (v.split(",") if v else list(ENGINES.keys()))),
            ("methods",
             f"Methods  [{', '.join(self._run_config.get('methods', ['scp', 'minio']))}]  (both): ",
             lambda v: ["scp", "minio"] if v == "both" else (v.split(",") if v else ["scp", "minio"])),
            ("test_types",
             f"Test types  [{', '.join(self._run_config.get('test_types', list(TEST_TYPES.keys())))}]  (all): ",
             lambda v: list(TEST_TYPES.keys()) if v == "all" else (
                 [TEST_TYPE_ALIASES.get(t, t) for t in v.split(",")] if v else list(TEST_TYPES.keys()))),
            ("n_values",
             f"Node values  [{', '.join(str(x) for x in self._run_config.get('n_values', DEFAULT_N_VALUES))}]: ",
             lambda v: [int(x) for x in v.split(",")] if v else DEFAULT_N_VALUES),
            ("k_values",
             f"Thread values  [{', '.join(str(x) for x in self._run_config.get('k_values', DEFAULT_K_VALUES))}]: ",
             lambda v: [int(x) for x in v.split(",")] if v else DEFAULT_K_VALUES),
            ("dup_pcts",
             f"Duplication %  [{', '.join(str(x) for x in self._run_config.get('dup_pcts', DEFAULT_DUP_PCTS))}]: ",
             lambda v: [int(x) for x in v.split(",")] if v else DEFAULT_DUP_PCTS),
            ("reps",
             f"Replications  [{str(self._run_config.get('reps', DEFAULT_REPS))}]: ",
             lambda v: int(v) if v else DEFAULT_REPS),
            ("smoke",
             "Smoke test first? (y/N): ",
             lambda v: v.lower() == "y" if v else False),
        ]
        self._wizard_smoke = False
        self._wizard_idx = 0
        self._wizard_next()

    def _wizard_next(self):
        if self._wizard_idx >= len(self._wizard_steps):
            self._wizard_summary()
            return
        key, prompt_text, parser = self._wizard_steps[self._wizard_idx]
        self._append_output(f"  {prompt_text}")
        self._confirm_callback = lambda buf: self._wizard_handle(buf, key, parser)
        self._input.buffer.text = ""
        get_app().invalidate()

    def _wizard_handle(self, buffer, key, parser):
        text = buffer.text.strip()
        buffer.text = ""
        try:
            value = parser(text)
            if key == "smoke":
                self._wizard_smoke = value
            else:
                self._run_config[key] = value
            self._wizard_idx += 1
            self._wizard_next()
        except Exception as e:
            self._append_output(f"  {cross()} Invalid: {e}")
            self._confirm_callback = lambda buf: self._wizard_handle(buf, key, parser)
            get_app().invalidate()

    def _wizard_summary(self):
        ds, en, mt, tt, nv, kv, dp, rp = self._run_get_config()
        total = self._compute_total(ds, en, mt, tt, nv, kv, dp, rp)
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  {bold('Configuration:')}")
        self._append_output(f"    Dataset: {', '.join(f'{s} MB' for s in ds)}")
        self._append_output(f"    Engines: {', '.join(en)}")
        self._append_output(f"    Methods: {', '.join(mt)}")
        self._append_output(f"    Tests:   {', '.join(TEST_TYPES[t]['label'] for t in tt)}")
        self._append_output(f"    Nodes:   {', '.join(str(x) for x in nv)}")
        self._append_output(f"    Threads: {', '.join(str(x) for x in kv)}")
        self._append_output(f"    Dup %:   {', '.join(str(x) for x in dp)}")
        self._append_output(f"    Reps:    {rp}")
        self._append_output(f"    Smoke:   {'yes' if self._wizard_smoke else 'no'}")
        self._append_output(f"    Total runs: {total}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  Start benchmark? (y/N): ")
        self._confirm_callback = self._wizard_confirm

    def _wizard_confirm(self, buffer):
        text = buffer.text.strip().lower()
        buffer.text = ""
        if text == "y":
            if self._wizard_smoke:
                self._append_output(f"  Running smoke test...")
                ok = self.runner.smoke_test()
                if not ok:
                    self._append_output(f"  {cross()} Smoke test failed — aborting")
                    get_app().layout.focus(self._input.window)
                    get_app().invalidate()
                    return
                self._append_output(f"  {tick()} Smoke test passed")
            self._run_execute()
        else:
            self._append_output(f"  Cancelled")
        get_app().layout.focus(self._input.window)
        get_app().invalidate()

    def _cmd_list(self, args):
        what = args[0] if args else "help"
        if what == "nodes":
            live = detect_live_nodes(9)
            self._append_output(f"  Nodes: {len(live)}/9 online")
            for name in NODE_NAMES:
                ip = ALL_NODES[name]
                found = next(((ln, lip, lms) for ln, lip, lms in live if ln == name), None)
                if found:
                    self._append_output(f"    {name:10} ({ip:15})  {tick()} {found[2]}")
                else:
                    self._append_output(f"    {name:10} ({ip:15})  {cross()} timeout")
        elif what == "engines":
            self._append_output(f"  Engines:")
            for name, cfg in ENGINES.items():
                methods = ", ".join(cfg["methods"])
                exists = "\u2713" if Path(cfg["path"]).exists() else "\u2717"
                self._append_output(f"    {name:12} {cfg['label']:35} {methods:12} {exists}")
        elif what == "config":
            self._append_output(f"  Defaults:")
            self._append_output(f"    Dataset: {', '.join(str(s)+' MB' for s in DEFAULT_DATASET_SIZES_MB)}")
            self._append_output(f"    Nodes:   {', '.join(str(x) for x in DEFAULT_N_VALUES)}")
            self._append_output(f"    Threads: {', '.join(str(x) for x in DEFAULT_K_VALUES)}")
            self._append_output(f"    Dup:     {', '.join(DEFAULT_DUP_LEVELS)}")
            self._append_output(f"    Reps:    {DEFAULT_REPS}")
            self._append_output(f"    Output:  {FAIR_DIR}")
        elif what == "diff":
            from lib.report import BenchmarkReport
            report = BenchmarkReport(self._output_dir)
            diffs = report.diff()
            if not diffs:
                self._append_output(f"  {warn()} No comparison data — need both v2.3.0 and v4.1.0 runs")
                return
            self._append_output(f"  {HEADER_LINE}")
            self._append_output(f"  {bold('v2.3.0 vs v4.1.0 — Throughput Comparison')}")
            self._append_output(f"  {'─' * 72}")
            self._append_output(f"    {'Test':22} {'v2.3.0':>10} {'v4.1.0':>10} {'Δ%':>7} {'Best':>10}")
            self._append_output(f"    {'─' * 62}")
            for d in diffs:
                label = f"{d['method']} {d['test_type']} n{d['n']} k{d['k']}"
                delta_str = f"+{d['delta_pct']}%" if d['delta_pct'] > 0 else f"{d['delta_pct']}%"
                self._append_output(
                    f"    {label:22} {d['v23_avg']:>8.1f}  {d['v41_avg']:>8.1f}  "
                    f"{delta_str:>7}  {d['faster']:>10}")
            self._append_output(f"  {HEADER_LINE}")
        else:
            self._append_output("  Usage: /list nodes|engines|config|diff")

    def _cmd_status(self):
        data = status_report(self._output_dir)
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(
            f"  Status: session {TMUX_SESSION} "
            f"{'active' if data['active'] else 'inactive'}")
        self._append_output(f"  Output: {data['output_dir']}")
        total = data.get("total_runs") or 0
        done = data.get("completed", 0)
        if total:
            self._append_output(
                f"  Progress: {done}/{total} done, {data['permanent_failures']} failed, "
                f"{data['errors']} errors, {data['result_files']} result files")
            for engine, count in sorted(data.get("by_engine", {}).items()):
                self._append_output(f"    {engine}: {count}")
            avg = data.get("avg_run_time_sec")
            remaining = max(total - done, 0)
            if avg and remaining:
                eta_h = remaining * avg / 3600
                if eta_h >= 1:
                    self._append_output(f"  ETA: ~{eta_h:.1f} h ({remaining} runs × {avg:.1f}s avg)")
                else:
                    self._append_output(f"  ETA: ~{eta_h * 60:.0f} min ({remaining} runs × {avg:.1f}s avg)")
        else:
            self._append_output(
                f"  Progress: {done} done, {data['permanent_failures']} failed, "
                f"{data['errors']} errors, {data['result_files']} result files")
        if data.get("disk_free_gb") is not None:
            self._append_output(f"  Disk free: {data['disk_free_gb']} GB")
        self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_follow(self):
        lg_file = self._output_dir / "fair_benchmark.log"
        if not lg_file.exists():
            self._append_output(f"  {warn()} Log file not found yet")
            return
        self.follow_enabled = not self.follow_enabled
        if self.follow_enabled:
            self._saved_output = self._output_buffer.document.text
            text = lg_file.read_text()
            self._set_output(text)
            self._last_log_size = len(text.encode())
        else:
            if hasattr(self, "_saved_output") and self._saved_output:
                saved = self._saved_output
                self._saved_output = ""
                self._set_output(saved)
            self._append_output("  Follow mode OFF")
        get_app().invalidate()

    def _cmd_attach(self):
        r = subprocess.run(
            f"tmux has-session -t {TMUX_SESSION} 2>/dev/null",
            shell=True, capture_output=True, timeout=3)
        if r.returncode != 0:
            self._append_output(f"  {cross()} No active session")
            return
        get_app().exit()
        os.system(f"tmux attach-session -t {TMUX_SESSION}")

    def _cmd_kill(self):
        r = subprocess.run(
            f"tmux has-session -t {TMUX_SESSION} 2>/dev/null",
            shell=True, capture_output=True, timeout=3)
        if r.returncode == 0:
            subprocess.run(f"tmux kill-session -t {TMUX_SESSION}", shell=True, timeout=5)
            self._append_output(f"  {tick()} Benchmark terminated")
        else:
            self._append_output(f"  No active session")

    def _cmd_stop(self):
        Path("/tmp/fair_stop.signal").touch()
        self._append_output(f"  {tick()} Stop signal sent — will stop after current run")

    def _cmd_dashboard(self):
        from lib.report import BenchmarkReport
        report = BenchmarkReport(self._output_dir)
        overview = report.overview()
        if not overview or overview["total_runs"] == 0:
            self._append_output(f"  {warn()} No result files found in {self._output_dir}")
            return

        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  {bold('FAIR BENCHMARK DASHBOARD')}")
        self._append_output(f"  {HEADER_LINE}")

        self._append_output(f"  {bold('1. OVERVIEW')}")
        self._append_output(f"  {'─' * 50}")
        self._append_output(f"    Total runs:  {overview['total_runs']}")
        self._append_output(f"    Engines:     {', '.join(overview['engines'])}")
        self._append_output(f"    Methods:     {', '.join(overview['methods'])}")
        self._append_output(f"    Tests:       {', '.join(overview['test_types'])}")
        self._append_output(f"    Nodes:       {', '.join(str(n) for n in overview['n_values'])}")
        self._append_output(f"    Threads:     {', '.join(str(k) for k in overview['k_values'])}")
        self._append_output(f"    Datasets:    {', '.join(f'{s} MB' for s in overview['dataset_sizes'])}")
        self._append_output(f"    Wall time:   {overview['total_wall_hours']} h")

        diffs = report.diff()
        if diffs:
            self._append_output(f"  {bold('2. THROUGHPUT COMPARISON — v2.3.0 vs v4.1.0')}")
            self._append_output(f"  {'─' * 60}")
            self._append_output(f"    {'Test':20} {'Method':8} {'n':3} {'k':3} {'v2.3.0':10} {'v4.1.0':10} {'Δ%':8} {'Best':10}")
            self._append_output(f"    {'─' * 72}")
            for d in diffs:
                delta_str = f"+{d['delta_pct']}%" if d['delta_pct'] > 0 else f"{d['delta_pct']}%"
                label = d["test_type"]
                if d["k"] == 1 and d["test_type"] in ("strong", "weak"):
                    label = d["method"]
                elif d["k"] > 1:
                    label = f"hybrid_k{d['k']}"
                self._append_output(
                    f"    {d['method']+' '+d['test_type']:20} {d['method']:8} "
                    f"{d['n']:3} {d['k']:3} "
                    f"{d['v23_avg']:>8.1f}  {d['v41_avg']:>8.1f}  "
                    f"{delta_str:>7}  {d['faster']:10}")

        breakdown = report.timing_breakdown()
        if breakdown:
            self._append_output(f"  {bold('3. TIMING BREAKDOWN (all runs)')}")
            self._append_output(f"  {'─' * 40}")
            for phase, data in breakdown.items():
                self._append_output(f"    {phase:8}  avg {data['avg']:.4f}s  {data['pct']:.1f}%")

        dedup = report.dedup_analysis()
        if dedup:
            self._append_output(f"  {bold('4. DEDUP RATIO')}")
            self._append_output(f"  {'─' * 40}")
            for (engine, dup), data in sorted(dedup.items()):
                self._append_output(f"    {engine:10} dup={dup:4}  avg {data['avg']:.2f}x  ({data['count']} runs)")

        top = report.top_runs(5)
        if top:
            self._append_output(f"  {bold('5. TOP 5 FASTEST RUNS')}")
            self._append_output(f"  {'─' * 60}")
            for i, r in enumerate(top, 1):
                self._append_output(
                    f"    {i}. {r['engine']} {r['method']} {r['test_type']} "
                    f"n{r['n']}_k{r['k']}_{r['dup']}  "
                    f"{r['throughput_mbps']:.1f} MB/s")

        self._append_output(f"  {HEADER_LINE}")

    def _cmd_export(self):
        from lib.ledger import ThesisLedger
        ledger = ThesisLedger()
        count = 0
        lg_file = self._output_dir / "thesis_ledger.json"
        for engine_dir in self._output_dir.iterdir():
            if not engine_dir.is_dir() or engine_dir.name.startswith("."):
                continue
            for test_dir in engine_dir.iterdir():
                if not test_dir.is_dir():
                    continue
                for size_dir in test_dir.iterdir():
                    if not size_dir.is_dir():
                        continue
                    for run_dir in size_dir.iterdir():
                        res_file = run_dir / "result.json"
                        meta_file = run_dir / "metadata.json"
                        if res_file.exists():
                            try:
                                result = json.loads(res_file.read_text())
                                meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
                                ledger.add_run({
                                    "engine": meta.get("engine", engine_dir.name.split("_")[0]),
                                    "method": meta.get("method", ""),
                                    "size_mb": meta.get("size_mb", 0),
                                    "actual_size_mb": meta.get("actual_size_mb", 0),
                                    "test_type": meta.get("test_type", test_dir.name),
                                    "n": meta.get("n", 0), "k": meta.get("k", 0),
                                    "dup": meta.get("dup", ""), "rep": meta.get("rep", 0),
                                    "result": result,
                                    "total_wall_seconds": meta.get("total_wall_seconds", 0),
                                    "output_dir": str(run_dir.relative_to(self._output_dir)),
                                })
                                count += 1
                            except Exception:
                                pass
        n = ledger.export(lg_file)
        self._append_output(f"  {tick()} Exported {n} runs to {lg_file}")

    def _cmd_validate(self):
        from lib.ledger import ThesisLedger
        ledger = ThesisLedger()
        v = ledger.validate(self._output_dir / "thesis_ledger.json")
        if v["status"] == "not_found":
            self._append_output(f"  {warn()} Ledger not found. Use /export first")
            return
        self._append_output(
            f"  Validation: {v['total_runs']} runs, "
            f"{v['errors']} errors, {v['invalid_throughput']} invalid"
        )

    def _cmd_paths(self, args):
        data = paths_report(self._output_dir)
        if "--json" in args:
            self._append_output(json.dumps(data, indent=2))
        else:
            self._append_output(f"  {HEADER_LINE}")
            self._append_output(f"  {bold('Data paths')}")
            for key, value in data.items():
                if isinstance(value, list):
                    self._append_output(f"    {key}:")
                    for item in value:
                        self._append_output(f"      {item}")
                else:
                    self._append_output(f"    {key}: {value}")
            self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_plan(self, args):
        ds, en, mt, tt, nv, kv, dp, rp = self._run_get_config()
        plan = build_plan(
            self._output_dir, ds, en, mt, tt, nv, kv,
            [str(x) for x in dp], rp)
        if "--json" in args:
            self._append_output(json.dumps(plan, indent=2))
        else:
            self._append_output(f"  {HEADER_LINE}")
            self._append_output(f"  {bold('Run plan')}")
            self._append_output(f"    Output:      {plan['output_dir']}")
            self._append_output(f"    Total runs:  {plan['total_runs']}")
            self._append_output(f"    Datasets:    {', '.join(str(s) + ' MB' for s in ds)}")
            self._append_output(f"    Engines:     {', '.join(en)}")
            self._append_output(f"    Methods:     {', '.join(mt)}")
            self._append_output(f"    Tests:       {', '.join(tt)}")
            self._append_output(f"    Nodes:       {', '.join(str(x) for x in nv)}")
            self._append_output(f"    Threads:     {', '.join(str(x) for x in kv)}")
            self._append_output(f"    Dup:         {', '.join(str(x) for x in dp)}")
            self._append_output(f"    Reps:        {rp}")
            if plan.get("estimated_hours") is not None:
                self._append_output(f"    ETA:         ~{plan['estimated_hours']:.1f} h")
            self._append_output(f"  {SUBHEADER_LINE}")
            self._append_output(f"  Use /run --start to launch this plan")
            self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_preflight(self, args):
        ds, _, _, _, _, _, _, _ = self._run_get_config()
        report = preflight_report(required_gb=max(ds) / 1024 + 2)
        if "--json" in args:
            self._append_output(json.dumps(report, indent=2))
        else:
            self._append_output(f"  {HEADER_LINE}")
            self._append_output(f"  {bold('Preflight')}")
            for node in report["nodes"]:
                state = tick() if node.get("ok") else cross()
                self._append_output(
                    f"    {state} {node['node']:10} {node.get('ip', ''):15} "
                    f"{node.get('free_gb', '?')} GB free")
            for name, cfg in report["engines"].items():
                state = tick() if cfg.get("exists") else cross()
                self._append_output(
                    f"    {state} {name:10} {cfg.get('path')} methods={','.join(cfg.get('methods', []))}")
            check = report.get("dataset_check") or {}
            if check:
                state = tick() if check.get("match") else cross()
                self._append_output(
                    f"    {state} dataset determinism: {check.get('sha256', '?')}")
            self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_clean(self, args):
        nodes = None
        node = None
        i = 0
        while i < len(args):
            if args[i] in ("--node", "-n") and i + 1 < len(args):
                node = args[i + 1]
                i += 2
            else:
                i += 1
        if node:
            nodes = [node]
        execute = "--yes" in args
        report = clean_tmp(nodes=nodes, dry_run=not execute)
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  {bold('Clean')} target={report['target']} dry_run={report['dry_run']}")
        for item in report["nodes"]:
            if item.get("error"):
                self._append_output(f"    {cross()} {item['node']}: {item['error']}")
            else:
                before = item.get("before_bytes", 0) / (1024**3)
                after = item.get("after_bytes", 0) / (1024**3)
                self._append_output(
                    f"    {tick()} {item['node']:10} {before:.2f} GB -> {after:.2f} GB")
        if not execute:
            self._append_output("  Dry run only. Use /clean --yes to remove /tmp/fair.")
        self._append_output(f"  Results under THESIS_DATA are never touched.")
        self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_resume(self, args):
        cp_file = self._output_dir / "checkpoint.json"
        if not cp_file.exists():
            self._append_output(f"  {warn()} No checkpoint found")
            return
        if "--failed" in args:
            self._cmd_resume_failed()
            return
        runner = BenchmarkRunner(output_dir=self._output_dir)
        stats = runner.reconcile(dry_run="--dry-run" in args)
        self._append_output(
            f"  Reconciled: {stats['results']} results, {stats['added']} newly completed, "
            f"{stats['failed']} unresolved failures")
        if "--dry-run" in args:
            self._append_output("  Dry run only. Use /resume --yes to start retrying.")
            return
        self._run_config["resume"] = True
        self._append_output(f"  Resuming...")
        self._run_execute()

    def _cmd_resume_failed(self):
        cp_file = self._output_dir / "checkpoint.json"
        if not cp_file.exists():
            self._append_output(f"  {warn()} No checkpoint found")
            return
        self._append_output(f"  Retrying failed runs...")
        script_path = Path(__file__).resolve().parent.parent / "run.py"
        cmd = f"python3 {script_path} --resume-failed --output-dir {self._output_dir}"
        retry_session = f"{TMUX_SESSION}-retry"
        tmux_cmd = f"tmux new-session -d -s {retry_session} '{cmd}'"
        r = subprocess.run(tmux_cmd, shell=True, capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            self._append_output(f"  {tick()} Retrying failed runs (session: {retry_session})")
        else:
            self._append_output(f"  {cross()} Failed: {r.stderr}")

    def _cmd_clear(self):
        self._clear_output()
        get_app().invalidate()

    def _cmd_details(self):
        self._append_output(f"  {HEADER_LINE}")
        self._append_output(f"  {bold('System Details')}")
        self._append_output(f"  {HEADER_LINE}")
        live = detect_live_nodes(9)
        self._append_output(f"  {bold('Nodes:')} {len(live)}/9 online")
        for name in NODE_NAMES:
            ip = ALL_NODES[name]
            found = next(((ln,) for ln, _, _ in live if ln == name), None)
            self._append_output(f"    {name:10} ({ip:15})  {tick() if found else cross()}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  {bold('Engines:')}")
        for name, cfg in ENGINES.items():
            methods = ", ".join(cfg["methods"])
            exists = "\u2713" if Path(cfg["path"]).exists() else "\u2717"
            self._append_output(f"    {name:12} {cfg['label']:35} {methods:12} {exists}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  {bold('Config:')}")
        self._append_output(f"    Dataset sizes: {', '.join(str(s)+' MB' for s in DEFAULT_DATASET_SIZES_MB)}")
        self._append_output(f"    Nodes:         {', '.join(str(x) for x in DEFAULT_N_VALUES)}")
        self._append_output(f"    Threads:       {', '.join(str(x) for x in DEFAULT_K_VALUES)}")
        self._append_output(f"    Dup:           {', '.join(DEFAULT_DUP_LEVELS)}")
        self._append_output(f"    Reps:          {DEFAULT_REPS}")
        self._append_output(f"  {SUBHEADER_LINE}")
        self._append_output(f"  {bold('Output paths:')}")
        for label, p in [
            ("THESIS_DATA", THESIS_DATA_DIR),
            ("Output", self._output_dir),
        ]:
            fpath = Path(p)
            exists = "\u2713" if fpath.exists() else "\u2717"
            self._append_output(f"    {label:12} {p}  {exists}")
        self._append_output(f"  {SUBHEADER_LINE}")
        r = subprocess.run(
            f"tmux has-session -t {TMUX_SESSION} 2>/dev/null",
            shell=True, capture_output=True, timeout=3)
        active = r.returncode == 0
        cp_file = self._output_dir / "checkpoint.json"
        try:
            cp = json.loads(cp_file.read_text()) if cp_file.exists() else {}
            done = len(cp.get("completed", []))
            errors = len(cp.get("errors", []))
        except Exception:
            done = 0
            errors = 0
        self._append_output(f"  {bold('Benchmark:')} session {TMUX_SESSION} {'\u25cf active' if active else '\u25cb inactive'}")
        self._append_output(f"    Progress: {done} done, {errors} errors")
        self._append_output(f"    Output:   {self._output_dir}")
        lg_file = self._output_dir / "fair_benchmark.log"
        self._append_output(f"    Log:      {lg_file}")
        if lg_file.exists():
            lines = lg_file.read_text().splitlines()
            tail = lines[-5:] if len(lines) > 5 else lines
            self._append_output(f"  {SUBHEADER_LINE}")
            self._append_output(f"  Log (last {len(tail)} of {len(lines)} lines):")
            for line in tail:
                self._append_output(f"    {line}")
        self._append_output(f"  {HEADER_LINE}")
        get_app().invalidate()

    def _cmd_set_dir(self, args):
        name = None
        path = None
        i = 0
        while i < len(args):
            if args[i] in ("-n", "--name") and i + 1 < len(args):
                name = args[i + 1]
                i += 2
            elif args[i] in ("-p", "--path") and i + 1 < len(args):
                path = " ".join(args[i + 1:])
                i = len(args)
            else:
                i += 1

        if name and path:
            resolved = str(Path(path).expanduser().resolve())
            paths = json.loads(PATHS_FILE.read_text()) if PATHS_FILE.exists() else {}
            paths[name] = resolved
            PATHS_FILE.parent.mkdir(parents=True, exist_ok=True)
            PATHS_FILE.write_text(json.dumps(paths, indent=2))
            self._append_output(f"  {tick()} Saved: {name} → {resolved}")
            self._refresh_output_dir()
            get_app().invalidate()
            return

        if name:
            self._start_browse(name)
            return

        if path:
            resolved = str(Path(path).expanduser().resolve())
            saved = json.loads(PATHS_FILE.read_text()) if PATHS_FILE.exists() else {}
            if not saved:
                self._append_output(f"  {cross()} No saved directories. Use -n <name> -p <path>")
                get_app().invalidate()
                return
            if len(saved) == 1:
                name = list(saved.keys())[0]
                saved[name] = resolved
                PATHS_FILE.write_text(json.dumps(saved, indent=2))
                self._append_output(f"  {tick()} Updated: {name} → {resolved}")
                self._refresh_output_dir()
                get_app().invalidate()
                return
            self._append_output(f"  Which directory to update?")
            for n, p in sorted(saved.items()):
                self._append_output(f"    {n}: {p}")
            self._append_output(f"  Usage: /set_dir -n <name> -p <path>")
            self._append_output(f"  Enter name:")
            self._confirm_callback = lambda buf: self._cmd_set_dir(["-n", buf.text.strip(), "-p", resolved])
            self._input.buffer.text = ""
            get_app().invalidate()
            return

        self._append_output(f"  Enter a name for this directory:")
        self._confirm_callback = lambda buf: self._start_browse(buf.text.strip())
        self._input.buffer.text = ""
        get_app().invalidate()

    # --- File browser ---

    def _start_browse(self, name):
        if not name:
            self._append_output(f"  Cancelled")
            return
        self._browse_mode = True
        self._set_dir_name = name
        self._browse_path = THESIS_DATA_DIR
        self._browse_refresh()
        self._input.prompt = ANSI(cyan("path> "))
        self._input.buffer.text = ""
        get_app().invalidate()

    def _browse_refresh(self, path=None):
        if path is not None:
            self._browse_path = Path(path).expanduser().resolve()
        try:
            entries = list(self._browse_path.iterdir())
        except PermissionError:
            entries = []
        dirs = sorted([p for p in entries if p.is_dir()], key=lambda p: p.name.lower())
        files = sorted([p for p in entries if p.is_file()], key=lambda p: p.name.lower())
        self._browse_entries = []
        self._browse_entries.append(("__select__", None))
        if self._browse_path.parent != self._browse_path:
            self._browse_entries.append(("..", self._browse_path.parent))
        for d in dirs:
            self._browse_entries.append((d.name + "/", d))
        for f in files:
            self._browse_entries.append((f.name, f))
        self._browse_idx = 0
        self._browse_render()

    def _browse_render(self):
        self._clear_output()
        lines = [
            f"  {bold('Select directory for')} \"{self._set_dir_name}\"",
            f"  {cyan(str(self._browse_path))}/",
            f"  {HEADER_LINE}",
        ]
        for i, (label, path) in enumerate(self._browse_entries):
            marker = "► " if i == self._browse_idx else "  "
            if label == "__select__":
                lines.append(f"  {marker}{green(bold('[Select this directory]'))}")
            else:
                lines.append(f"  {marker}{label}")
        lines.append(f"  {SUBHEADER_LINE}")
        lines.append(f"  {dim('↑↓ navigate  → enter dir  ← back  Enter confirm  Esc cancel  type/paste path')}")
        self._set_output("\n".join(lines))

    def _browse_accept(self):
        text = self._input.buffer.text.strip()
        self._input.buffer.text = ""

        if text:
            p = Path(text).expanduser().resolve()
            if p.is_dir():
                self._browse_refresh(p)
            elif p.parent.is_dir():
                self._browse_refresh(p.parent)
            else:
                self._append_output(f"  {cross()} Invalid path: {text}")
                get_app().invalidate()
            return

        if not self._browse_entries:
            return
        label, p = self._browse_entries[self._browse_idx]
        if label == "__select__":
            self._browse_confirm()
        elif label == "..":
            self._browse_refresh(p)
        elif p and p.is_dir():
            self._browse_refresh(p)

    def _browse_confirm(self):
        selected = self._browse_path
        name = self._set_dir_name
        paths = json.loads(PATHS_FILE.read_text()) if PATHS_FILE.exists() else {}
        paths[name] = str(selected)
        PATHS_FILE.parent.mkdir(parents=True, exist_ok=True)
        PATHS_FILE.write_text(json.dumps(paths, indent=2))
        self._browse_mode = False
        self._input.prompt = ANSI(cyan("> "))
        self._append_output(f"  {tick()} Saved: {name} → {selected}")
        self._refresh_output_dir()
        get_app().invalidate()

    def _cmd_purge(self, args):
        out_dir = self._output_dir
        targets = [
            out_dir / "checkpoint.json",
            out_dir / "fair_benchmark.log",
            out_dir / "thesis_ledger.json",
        ]
        rm_dirs = sorted([p for p in out_dir.iterdir()
                          if p.is_dir() and not p.name.startswith(".")])
        self._append_output(f"  {warn()} /purge deletes result files under {out_dir}")
        for p in targets:
            self._append_output(f"    {p}")
        for d in rm_dirs:
            self._append_output(f"    {d}/")
        if "--yes" not in args:
            self._append_output("  Refusing: add --yes to confirm. Use /clean for temporary data only.")
            get_app().invalidate()
            return
        for p in targets:
            p.unlink(missing_ok=True)
        for d in rm_dirs:
            shutil.rmtree(d, ignore_errors=True)
        self._refresh_output_dir()
        self._append_output(f"  {tick()} Purged: {out_dir}")
        get_app().invalidate()

    def _cmd_clean_node(self, args):
        self._append_output("  /clean_node is deprecated; using /clean (dry-run by default).")
        self._cmd_clean(args)

    def _browse_cancel(self):
        self._browse_mode = False
        self._input.prompt = ANSI(cyan("> "))
        self._clear_output()
        self._append_output(f"  Cancelled")
        get_app().invalidate()

    # --- Background tasks ---

    async def _poll_log(self):
        while True:
            try:
                lg_file = self._output_dir / "fair_benchmark.log"
                if self.follow_enabled and lg_file.exists():
                    current_size = lg_file.stat().st_size
                    if current_size > self._last_log_size:
                        with open(lg_file) as f:
                            f.seek(self._last_log_size)
                            new_data = f.read()
                        if new_data:
                            self._append_output(new_data.strip())
                        self._last_log_size = current_size
            except Exception:
                pass
            await asyncio.sleep(1)

    async def _refresh_info_loop(self):
        await asyncio.sleep(2)
        while True:
            try:
                await self._refresh_info()
            except Exception:
                pass
            await asyncio.sleep(10)

    # --- Key bindings ---

    def _build_key_bindings(self):
        kb = KeyBindings()
        _browsing = Condition(lambda: self._browse_mode)
        _not_browsing = Condition(lambda: not self._browse_mode)
        _input_has_text = Condition(lambda: len(self._input.buffer.text) > 0)

        @kb.add("c-c", eager=True)
        def exit_(event):
            event.app.exit()

        @kb.add("/", filter=has_focus(self._input.window) & _not_browsing)
        def slash_complete(event):
            event.current_buffer.insert_text("/")
            event.current_buffer.start_completion(select_first=False)

        @kb.add("tab", filter=has_focus(self._input.window) & _not_browsing & ~_input_has_text)
        def focus_output(event):
            event.app.layout.focus(self._output_window)

        @kb.add("tab", filter=has_focus(self._input.window) & _not_browsing & _input_has_text & has_completions)
        def complete_next(event):
            event.current_buffer.complete_next()

        @kb.add("tab", filter=has_focus(self._input.window) & _not_browsing & _input_has_text & ~has_completions)
        def complete_start(event):
            event.current_buffer.start_completion(select_first=True)

        @kb.add("tab", filter=has_focus(self._output_window))
        def focus_input(event):
            event.app.layout.focus(self._input)

        @kb.add("c-t", eager=True)
        def focus_output(event):
            event.app.layout.focus(self._output_window)

        @kb.add("pageup", filter=has_focus(self._output_window))
        def page_up(event):
            try:
                h = os.get_terminal_size().lines - 8
            except Exception:
                h = 20
            self._output_buffer.cursor_up(h)

        @kb.add("pagedown", filter=has_focus(self._output_window))
        def page_down(event):
            try:
                h = os.get_terminal_size().lines - 8
            except Exception:
                h = 20
            self._output_buffer.cursor_down(h)

        @kb.add("up", filter=has_focus(self._output_window))
        def up(event):
            self._output_buffer.cursor_up(1)

        @kb.add("down", filter=has_focus(self._output_window))
        def down(event):
            self._output_buffer.cursor_down(1)

        @kb.add("up", filter=has_focus(self._input.window) & _browsing)
        def browse_up(event):
            if self._browse_idx > 0:
                self._browse_idx -= 1
                self._browse_render()
                event.app.invalidate()

        @kb.add("down", filter=has_focus(self._input.window) & _browsing)
        def browse_down(event):
            if self._browse_idx < len(self._browse_entries) - 1:
                self._browse_idx += 1
                self._browse_render()
                event.app.invalidate()

        @kb.add("backspace", filter=has_focus(self._input.window) & _browsing & ~_input_has_text)
        def browse_back(event):
            if self._browse_path.parent != self._browse_path:
                self._browse_refresh(self._browse_path.parent)
                event.app.invalidate()

        @kb.add("left", filter=has_focus(self._input.window) & _browsing & ~_input_has_text)
        def browse_left(event):
            if self._browse_path.parent != self._browse_path:
                self._browse_refresh(self._browse_path.parent)
                event.app.invalidate()

        @kb.add("right", filter=has_focus(self._input.window) & _browsing & ~_input_has_text)
        def browse_right(event):
            if not self._browse_entries:
                return
            _, p = self._browse_entries[self._browse_idx]
            if p and p.is_dir() and p != self._browse_path.parent:
                self._browse_refresh(p)
                event.app.invalidate()

        @kb.add("escape", filter=has_focus(self._input.window) & _browsing)
        def browse_esc(event):
            self._browse_cancel()

        @kb.add("q", filter=Condition(lambda: self.follow_enabled))
        def q_stop_follow(event):
            self.follow_enabled = False
            if hasattr(self, "_saved_output") and self._saved_output:
                saved = self._saved_output
                self._saved_output = ""
                self._set_output(saved)
            self._append_output("  Follow mode OFF")
            event.app.invalidate()

        return kb

    # --- Run ---

    def run(self):
        layout = self._build_layout()
        kb = self._build_key_bindings()

        style = Style([
            ("sep", "fg:#444444"),
            ("status", "fg:#888888"),
            ("input", "bg:default"),
            ("completion-menu", "bg:#1a1a1a"),
            ("completion-menu.completion", "bg:#1a1a1a fg:#cccccc"),
            ("completion-menu.completion.current", "bg:#333333 fg:#ffffff bold"),
            ("completion-menu.meta.completion", "bg:#1a1a1a fg:#cccccc"),
            ("completion-menu.meta.completion.current", "bg:#333333 fg:#ffffff bold"),
        ])

        app = Application(
            layout=layout,
            key_bindings=kb,
            style=style,
            full_screen=True,
            mouse_support=False,
        )

        def on_start():
            app.create_background_task(self._poll_log())
            app.create_background_task(self._refresh_info_loop())
            app.layout.focus(self._input)

        app.run(pre_run=on_start)
