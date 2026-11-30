import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lib import actions
from lib.common import (
    assert_safe_cleanup_target, redact_secrets, TEMP_ROOT, PROJECT_ROOT,
)
from lib.dataset import ensure_canonical_dataset
from lib.cli import build_parser
from lib.commands import CORE_COMMANDS, tui_commands


def write_result(root: Path, key_parts: dict, throughput: float = 42.0) -> Path:
    run_dir = (
        root / f"{key_parts['engine']}_{key_parts['method']}" / key_parts["test_type"]
        / f"{key_parts['size_mb']}MB"
        / f"n{key_parts['n']}_k{key_parts['k']}_{key_parts['dup']}_rep{key_parts['rep']}"
    )
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "result.json").write_text(json.dumps({
        "throughput_mbps": throughput,
        "total_seconds": 1.0,
        "timestamp": "2026-11-18T00:00:00Z",
    }))
    (run_dir / "metadata.json").write_text(json.dumps(key_parts))
    return run_dir / "result.json"


class PathAndSecretTests(unittest.TestCase):
    def test_cleanup_target_allows_tmp_fair(self):
        self.assertEqual(
            assert_safe_cleanup_target(TEMP_ROOT),
            TEMP_ROOT.resolve(strict=False),
        )

    def test_cleanup_target_refuses_project(self):
        with self.assertRaises(ValueError):
            assert_safe_cleanup_target(PROJECT_ROOT)

    def test_cleanup_target_refuses_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "link"
            link.symlink_to(PROJECT_ROOT)
            with self.assertRaises(ValueError):
                assert_safe_cleanup_target(link)

    def test_redacts_sshpass_and_minio(self):
        text = "sshpass -p 'server14' scp x y\nmc alias set m http://x u secret"
        redacted = redact_secrets(text)
        self.assertNotIn("server14", redacted)
        self.assertNotIn("secret", redacted)
        self.assertIn("***", redacted)


class ReconcileTests(unittest.TestCase):
    def test_scan_and_reconcile_adds_result_and_prunes_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parts = {
                "engine": "v2.3.0", "method": "scp", "size_mb": 100,
                "test_type": "sequential", "n": 1, "k": 1, "dup": "30", "rep": 1,
            }
            write_result(root, parts)
            key = actions.build_checkpoint_key(
                "v2.3.0", "scp", 100, "sequential", 1, 1, "30", 1)
            failure = {"entry": dict(parts, key=key), "error": "old"}
            checkpoint = {"completed": [], "errors": [failure], "permanent_failures": [failure]}
            stats = actions.reconcile_checkpoint(root, checkpoint)
            self.assertEqual(stats["results"], 1)
            self.assertEqual(stats["added"], 1)
            self.assertIn(key, checkpoint["completed"])
            self.assertEqual(checkpoint["permanent_failures"], [])

    def test_reconcile_backs_up_and_writes_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "checkpoint.json").write_text(json.dumps({
                "completed": [], "errors": [], "permanent_failures": [], "total_runs": 5,
            }))
            runner = actions.BenchmarkRunner(output_dir=root)
            runner.reconcile()
            self.assertTrue(list(root.glob("checkpoint.json.pre-reconcile-*.bak")))
            self.assertTrue((root / "checkpoint.json").exists())

    def test_canonical_cache_evicts_previous_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(actions, "TEMP_ROOT", root / "temp"):
                runner = actions.BenchmarkRunner(output_dir=root / "out")
                first = runner._canonical_cache(10, 30, 1)
                (first / "marker").write_text("x")
                second = runner._canonical_cache(10, 30, 2)
                self.assertFalse(first.exists())
                self.assertTrue(second.exists())

    def test_pairing_report_detects_true_and_broken_pairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = {
                "size_mb": 100, "test_type": "sequential", "n": 1,
                "k": 1, "dup": "30", "rep": 1, "method": "scp",
                "actual_size_mb": 100.0,
            }
            write_result(root, dict(base, engine="v2.3.0", node_names=["server1"],
                                    dataset_sha256="abc"), 42)
            write_result(root, dict(base, engine="v4.1.0", node_names=["server1"],
                                    dataset_sha256="abc"), 43)
            good = actions.pairing_report(root)
            self.assertEqual(good["paired"], 1)
            self.assertEqual(good["unpaired"], [])
            self.assertEqual(good["mismatches"], [])

            broken = Path(tmp) / "broken"
            write_result(broken, dict(base, engine="v2.3.0", node_names=["server1"],
                                      dataset_sha256="abc"), 42)
            write_result(broken, dict(base, engine="v4.1.0", node_names=["server3"],
                                      dataset_sha256="def"), 43)
            bad = actions.pairing_report(broken)
            self.assertEqual(bad["paired"], 0)
            self.assertEqual(len(bad["mismatches"]), 1)

    def test_build_matrix_groups_engines_for_same_cell(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = actions.BenchmarkRunner(output_dir=Path(tmp))
            matrix = runner._build_matrix(
                [100], ["v2.3.0", "v4.1.0"], ["scp"], ["seq"],
                [1], [1], ["30"], 1)
            self.assertEqual([m["engine"] for m in matrix], ["v2.3.0", "v4.1.0"])
            self.assertEqual(matrix[0]["key"].split("|", 1)[1],
                             matrix[1]["key"].split("|", 1)[1])

    def test_mark_failed_then_completed_updates_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = actions.BenchmarkRunner(output_dir=root)
            entry = {
                "key": "v4.1.0|scp|100|sequential|1|1|30|1",
                "engine": "v4.1.0", "method": "scp", "size_mb": 100,
                "actual_size_mb": 100, "test_type": "sequential",
                "n": 1, "k": 1, "dup": "30", "rep": 1,
            }
            runner._mark_failed(entry, RuntimeError("sshpass -p 'secret' failed"))
            data = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(len(data["permanent_failures"]), 1)
            self.assertNotIn("secret", json.dumps(data))
            runner._mark_completed(entry["key"])
            data = json.loads((root / "checkpoint.json").read_text())
            self.assertIn(entry["key"], data["completed"])
            self.assertEqual(data["permanent_failures"], [])


class CleanupTests(unittest.TestCase):
    def test_dry_run_does_not_delete(self):
        calls = []

        def fake_ssh(node, cmd, timeout=300):
            calls.append(cmd)
            if "readlink" in cmd:
                return "/tmp/fair", "", 0
            if "du -sb" in cmd:
                return "1073741824", "", 0
            return "", "", 0

        with mock.patch.object(actions, "ssh_exec", side_effect=fake_ssh):
            report = actions.clean_tmp(nodes=["server1"], dry_run=True)
        self.assertTrue(report["dry_run"])
        self.assertFalse(any(cmd.startswith("rm -rf") for cmd in calls))
        self.assertEqual(report["nodes"][0]["before_bytes"], 1073741824)

    def test_execute_deletes_only_tmp_fair(self):
        calls = []

        def fake_ssh(node, cmd, timeout=300):
            calls.append(cmd)
            if "readlink" in cmd:
                return "/tmp/fair", "", 0
            if "du -sb" in cmd:
                return "0", "", 0
            return "", "", 0

        with mock.patch.object(actions, "ssh_exec", side_effect=fake_ssh):
            report = actions.clean_tmp(nodes=["server1"], dry_run=False)
        self.assertIn("rm -rf -- /tmp/fair", calls)
        self.assertFalse(any("THESIS_DATA" in cmd for cmd in calls))
        self.assertFalse(report["dry_run"])

    def test_refuses_symlinked_target(self):
        def fake_ssh(node, cmd, timeout=300):
            if "readlink" in cmd:
                return "/home/server1/Dedup-Thesis", "", 0
            if "du -sb" in cmd:
                return "10", "", 0
            return "", "", 0

        with mock.patch.object(actions, "ssh_exec", side_effect=fake_ssh):
            report = actions.clean_tmp(nodes=["server1"], dry_run=False)
        self.assertIn("refusing unsafe target", report["nodes"][0]["error"])


class CliTests(unittest.TestCase):
    def test_parser_dispatch(self):
        parser = build_parser()
        args = parser.parse_args(["paths", "--json"])
        self.assertEqual(args.command, "paths")
        self.assertTrue(args.json)

    def test_unknown_command_fails(self):
        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["not-a-command"])

    def test_run_accepts_resume(self):
        parser = build_parser()
        args = parser.parse_args(["run", "--resume", "--yes"])
        self.assertTrue(args.resume)
        self.assertTrue(args.yes)

    def test_core_command_lists_match(self):
        tui = tui_commands()
        for name, spec in CORE_COMMANDS.items():
            if spec.get("tui"):
                self.assertIn(spec["tui"], tui)
            self.assertEqual(spec["cli"], name)


class DatasetTests(unittest.TestCase):
    def test_canonical_dataset_is_deterministic_and_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a"
            b = Path(tmp) / "b"
            ma = ensure_canonical_dataset(a, 2, 10, 30)
            mb = ensure_canonical_dataset(b, 2, 10, 30)
            self.assertEqual(ma["sha256"], mb["sha256"])
            self.assertEqual(ma["actual_size_mb"], 10.0)
            before = (a / "manifest.json").stat().st_mtime_ns
            again = ensure_canonical_dataset(a, 2, 10, 30)
            self.assertEqual(again["sha256"], ma["sha256"])
            self.assertEqual((a / "manifest.json").stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
