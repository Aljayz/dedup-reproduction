import copy
import fcntl
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from lib.common import (
    THESIS_DATA_DIR, CHUNK_SIZE, ALL_NODES, NODE_NAMES, NODE_IPS,
    get_password, SSH_OPTS, MPI_INTERFACE, ssh_exec, ensure_engine_on_nodes,
    run_engine, save_result, ensure_remote_dir, detect_live_nodes,
    TEMP_ROOT, PROJECT_ROOT, atomic_write_json, file_lock, redact_secrets,
    sha256_file, sha256_files, assert_safe_cleanup_target, MINIO_ENDPOINT,
)
from lib.dataset import (
    generate_single_dataset, generate_multistream_dataset,
    distribute_single_file, distribute_multistream,
    cleanup_multistream, minio_upload_and_distribute, cleanup_minio_multistream,
    ensure_canonical_dataset, concat_streams,
)
from lib.config import ENGINES, TEST_TYPES, FAIR_DIR
from lib.ledger import ThesisLedger


def log(msg, file=None):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {redact_secrets(msg)}"
    print(line, flush=True)
    if file:
        path = Path(file)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                handle.write(line + "\n")
                handle.flush()
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


def build_checkpoint_key(engine, method, size_mb, test_type, n, k, dup, rep):
    return f"{engine}|{method}|{size_mb}|{test_type}|{n}|{k}|{dup}|{rep}"


def _entry_key(entry: dict) -> str | None:
    try:
        return build_checkpoint_key(
            entry["engine"], entry["method"], entry["size_mb"],
            entry["test_type"], entry["n"], entry["k"], entry["dup"], entry["rep"])
    except (KeyError, TypeError):
        return None


def scan_results(output_dir: str | Path) -> dict[str, str]:
    """Return {checkpoint_key: result.json} for valid saved results."""
    root = Path(output_dir)
    found: dict[str, str] = {}
    if not root.exists():
        return found
    for result_file in root.glob("*/*/*MB/*/result.json"):
        try:
            result = json.loads(result_file.read_text())
            if result.get("throughput_mbps") is None or result.get("throughput_mbps") <= 0:
                continue
            meta_file = result_file.with_name("metadata.json")
            if meta_file.exists():
                meta = json.loads(meta_file.read_text())
                key = _entry_key(meta)
            else:
                parts = result_file.relative_to(root).parts
                engine_method = parts[0]
                test_type = parts[1]
                size_mb = int(parts[2][:-2])
                match = re.match(r"n(\d+)_k(\d+)_(.+)_rep(\d+)$", parts[3])
                if not match:
                    continue
                engine, method = engine_method.rsplit("_", 1)
                key = build_checkpoint_key(
                    engine, method, size_mb, test_type,
                    int(match.group(1)), int(match.group(2)),
                    match.group(3), int(match.group(4)))
            if key:
                found[key] = str(result_file)
        except Exception:
            continue
    return found


def reconcile_checkpoint(output_dir: str | Path, checkpoint: dict) -> dict:
    """Add valid on-disk results to a checkpoint and prune resolved failures."""
    found = scan_results(output_dir)
    completed = set(checkpoint.get("completed", []))
    before = len(completed)
    completed.update(found)
    checkpoint["completed"] = sorted(completed)

    def unresolved(err: dict) -> bool:
        key = _entry_key(err.get("entry", err))
        return key not in completed

    checkpoint["errors"] = [e for e in checkpoint.get("errors", []) if unresolved(e)]
    checkpoint["permanent_failures"] = [
        e for e in checkpoint.get("permanent_failures", []) if unresolved(e)]
    return {
        "results": len(found),
        "added": len(completed) - before,
        "completed": len(completed),
        "errors": len(checkpoint.get("errors", [])),
        "failed": len(checkpoint.get("permanent_failures", [])),
    }


def pairing_report(output_dir) -> dict:
    """Verify that each completed cell has both engines with the same inputs."""
    root = Path(output_dir)
    cells: dict[tuple, dict[str, dict]] = {}
    invalid = []
    for result_file in root.glob("*/*/*MB/*/result.json"):
        try:
            result = json.loads(result_file.read_text())
            meta_file = result_file.with_name("metadata.json")
            meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
            engine = meta.get("engine") or result.get("engine")
            method = meta.get("method") or result.get("method")
            cell = (
                meta.get("size_mb"), meta.get("test_type"), meta.get("n"),
                meta.get("k"), meta.get("dup"), meta.get("rep"), method,
            )
            if not engine or not method:
                raise ValueError("missing engine/method")
            if result.get("throughput_mbps") is None or result.get("throughput_mbps") <= 0:
                invalid.append({"result": str(result_file), "reason": "invalid throughput"})
                continue
            cells.setdefault(cell, {})[engine] = {"meta": meta, "result": result,
                                                    "path": str(result_file)}
        except Exception as exc:
            invalid.append({"result": str(result_file), "reason": redact_secrets(exc)})

    paired = 0
    unpaired = []
    mismatches = []
    for cell, engines in sorted(cells.items(), key=lambda item: str(item[0])):
        if "v2.3.0" not in engines or "v4.1.0" not in engines:
            unpaired.append({"cell": cell, "present": sorted(engines)})
            continue
        left = engines["v2.3.0"]["meta"]
        right = engines["v4.1.0"]["meta"]
        reasons = []
        if left.get("node_names") != right.get("node_names"):
            reasons.append("node set differs")
        if not left.get("dataset_sha256") or left.get("dataset_sha256") != right.get("dataset_sha256"):
            reasons.append("dataset hash differs")
        if left.get("actual_size_mb") != right.get("actual_size_mb"):
            reasons.append("actual size differs")
        if reasons:
            mismatches.append({
                "cell": cell, "reasons": reasons,
                "v2.3.0": {"nodes": left.get("node_names"), "hash": left.get("dataset_sha256")},
                "v4.1.0": {"nodes": right.get("node_names"), "hash": right.get("dataset_sha256")},
            })
        else:
            paired += 1
    return {
        "cells": len(cells),
        "paired": paired,
        "unpaired": unpaired,
        "mismatches": mismatches,
        "invalid": invalid,
    }


def build_plan(output_dir, dataset_sizes, engines, methods, test_types,
               n_values, k_values, dup_levels, reps) -> dict:
    runner = BenchmarkRunner(output_dir=output_dir)
    matrix = runner._build_matrix(
        dataset_sizes, engines, methods, test_types,
        n_values, k_values, dup_levels, reps)
    avg = runner.checkpoint.get("avg_run_time_sec") or 0
    estimated = len(matrix) * avg if avg else None
    return {
        "output_dir": str(Path(output_dir)),
        "total_runs": len(matrix),
        "dataset_sizes": dataset_sizes,
        "engines": engines,
        "methods": methods,
        "test_types": test_types,
        "n_values": n_values,
        "k_values": k_values,
        "dup_levels": dup_levels,
        "reps": reps,
        "avg_run_time_sec": avg,
        "estimated_seconds": estimated,
        "estimated_hours": round(estimated / 3600, 2) if estimated else None,
        "matrix": matrix,
    }


def paths_report(output_dir=None) -> dict:
    out = Path(output_dir) if output_dir else FAIR_DIR
    return {
        "project_root": str(PROJECT_ROOT),
        "thesis_data": str(THESIS_DATA_DIR),
        "temp_root": str(TEMP_ROOT),
        "output_dir": str(out),
        "checkpoint": str(out / "checkpoint.json"),
        "log": str(out / "fair_benchmark.log"),
        "ledger": str(out / "thesis_ledger.json"),
        "results_pattern": str(out / "<engine>_<method>/<test>/<size>MB/n<n>_k<k>_<dup>_rep<rep>/{result.json,metadata.json}"),
        "dataset_patterns": [
            "/tmp/fair/canonical_<size>_<dup>_<n>/stream_XXXX.dat",
            "/tmp/fair/canonical_<size>_<dup>_<n>/single.dat",
            "/tmp/fair/<engine>_<method>_<size>_<test>_n<n>/partition_<rank>.dat",
            "/tmp/fair/<engine>_<method>_<size>_<test>_n<n>_k<k>_<dup>_rep<rep>.dat",
        ],
        "note": "Generated datasets are temporary under /tmp/fair; result.json and metadata.json are persisted under output_dir.",
    }


def status_report(output_dir=None) -> dict:
    out = Path(output_dir) if output_dir else FAIR_DIR
    cp_file = out / "checkpoint.json"
    checkpoint = {}
    try:
        if cp_file.exists():
            checkpoint = json.loads(cp_file.read_text())
    except Exception:
        checkpoint = {}
    found = scan_results(out)
    completed = set(checkpoint.get("completed", [])) | set(found)
    total = checkpoint.get("total_runs", 0)
    by_engine: dict[str, int] = {}
    for key in completed:
        engine = key.split("|", 1)[0]
        by_engine[engine] = by_engine.get(engine, 0) + 1
    active = False
    try:
        from lib.config import TMUX_SESSION
        r = subprocess.run(
            ["tmux", "has-session", "-t", TMUX_SESSION],
            capture_output=True, timeout=3)
        active = r.returncode == 0
    except Exception:
        pass
    try:
        probe = out if out.exists() else out.parent
        disk_free_gb = round(shutil.disk_usage(probe).free / (1024 ** 3), 2)
    except Exception:
        disk_free_gb = None
    pairing = pairing_report(out)
    return {
        "output_dir": str(out),
        "active": active,
        "total_runs": total,
        "completed": len(completed),
        "pending": max(total - len(completed), 0) if total else None,
        "errors": len(checkpoint.get("errors", [])),
        "permanent_failures": len(checkpoint.get("permanent_failures", [])),
        "result_files": len(found),
        "by_engine": by_engine,
        "avg_run_time_sec": checkpoint.get("avg_run_time_sec"),
        "disk_free_gb": disk_free_gb,
        "paired_cells": pairing["paired"],
        "unpaired_cells": len(pairing["unpaired"]),
        "pair_mismatches": len(pairing["mismatches"]),
        "invalid_cells": len(pairing["invalid"]),
        "unpaired_sample": pairing["unpaired"][:10],
        "mismatch_sample": pairing["mismatches"][:5],
    }


def preflight_report(required_gb: float = 2, check_dataset: bool = True) -> dict:
    """Non-destructive node, engine, and dataset-determinism report."""
    live = detect_live_nodes(9)
    nodes = []
    for name, ip, _ in live:
        out, err, rc = ssh_exec(name, "df --output=avail /tmp | tail -1", timeout=15)
        if rc != 0:
            nodes.append({"node": name, "ip": ip, "ok": False, "error": redact_secrets(err)})
            continue
        try:
            free_gb = round(int(out.strip()) / (1024 * 1024), 2)
        except ValueError:
            free_gb = 0.0
        nodes.append({
            "node": name, "ip": ip, "free_gb": free_gb,
            "ok": free_gb >= required_gb,
            "required_gb": required_gb,
        })

    engines = {}
    for name, cfg in ENGINES.items():
        path = Path(cfg["path"])
        engines[name] = {
            "path": str(path),
            "exists": path.exists(),
            "methods": cfg["methods"],
            "data_parallel": cfg["data_parallel"],
        }

    dataset_check = None
    if check_dataset:
        try:
            with tempfile.TemporaryDirectory(prefix="fair_preflight_", dir="/tmp") as tmp:
                a = Path(tmp) / "a"
                b = Path(tmp) / "b"
                ma = ensure_canonical_dataset(a, 2, 10, 30)
                mb = ensure_canonical_dataset(b, 2, 10, 30)
                dataset_check = {
                    "match": ma["sha256"] == mb["sha256"],
                    "sha256": ma["sha256"],
                    "actual_size_mb": ma["actual_size_mb"],
                }
        except Exception as exc:
            dataset_check = {"match": False, "error": redact_secrets(exc)}

    return {
        "nodes": nodes,
        "healthy": [n["node"] for n in nodes if n.get("ok")],
        "engines": engines,
        "dataset_check": dataset_check,
        "minio_health": MINIO_ENDPOINT,
    }


def clean_tmp(nodes=None, dry_run: bool = True) -> dict:
    """Safely remove only /tmp/fair on the selected nodes."""
    assert_safe_cleanup_target(TEMP_ROOT)
    if nodes is None:
        nodes = [name for name, _, _ in detect_live_nodes(9)]
    report = {"target": str(TEMP_ROOT), "dry_run": dry_run, "nodes": [], "total_bytes": 0}
    for name in nodes:
        ip = ALL_NODES.get(name)
        if not ip:
            report["nodes"].append({"node": name, "error": "unknown node"})
            continue
        resolved_out, _, _ = ssh_exec(
            name,
            "if [ -L /tmp/fair ]; then readlink -f /tmp/fair; "
            "elif [ -d /tmp/fair ]; then echo /tmp/fair; else echo MISSING; fi",
            timeout=15)
        resolved = (resolved_out.strip().splitlines() or ["MISSING"])[-1]
        if resolved not in ("MISSING", "/tmp/fair"):
            report["nodes"].append({
                "node": name, "error": f"refusing unsafe target: {resolved}"})
            continue
        before_out, _, _ = ssh_exec(
            name, "du -sb /tmp/fair 2>/dev/null | cut -f1 || echo 0", timeout=30)
        before = int((before_out.strip() or "0").splitlines()[-1])
        freed = 0
        if not dry_run and resolved == "/tmp/fair":
            _, err, rc = ssh_exec(name, "rm -rf -- /tmp/fair", timeout=120)
            if rc != 0:
                report["nodes"].append({"node": name, "error": redact_secrets(err)})
                continue
            freed = before
        after_out, _, _ = ssh_exec(
            name, "du -sb /tmp/fair 2>/dev/null | cut -f1 || echo 0", timeout=30)
        after = int((after_out.strip() or "0").splitlines()[-1])
        report["nodes"].append({
            "node": name, "path": "/tmp/fair", "before_bytes": before,
            "after_bytes": after, "freed_bytes": freed,
        })
        report["total_bytes"] += before
    return report


class BenchmarkRunner:
    def __init__(self, output_dir=None):
        self.output_dir = Path(output_dir) if output_dir else FAIR_DIR
        self.log_file = self.output_dir / "fair_benchmark.log"
        self.checkpoint_file = self.output_dir / "checkpoint.json"
        self.ledger_file = self.output_dir / "thesis_ledger.json"
        self.ledger = ThesisLedger()
        self.checkpoint = self._load_checkpoint()
        self.last_save = time.time()
        self._blacklist: set[str] = set()
        self._preferred_nodes: list[tuple[str, str]] | None = None
        self._pinned_nodes: list[str] = []
        self._node_disk_gb: dict[str, int] = {}
        self._active_cache_key = None
        self._active_cache_dir: Path | None = None
        self._active_data_key = None
        self._active_data_path: str | None = None
        self._active_data_kind: str | None = None
        self._active_data_nodes: list[str] = []

    def _load_checkpoint(self):
        if self.checkpoint_file.exists():
            try:
                cp = json.loads(self.checkpoint_file.read_text())
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    f"checkpoint is not valid JSON: {self.checkpoint_file}: {exc}") from None
            cp.setdefault("total_runs", 0)
            cp.setdefault("permanent_failures", [])
            cp.setdefault("completed", [])
            cp.setdefault("errors", [])
            return cp
        return {"completed": [], "errors": [], "permanent_failures": [], "total_runs": 0}

    def _save_checkpoint(self):
        self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
        with file_lock(self.checkpoint_file):
            atomic_write_json(self.checkpoint_file, self.checkpoint)

    def _backup_checkpoint(self, label: str = "backup") -> Path | None:
        if not self.checkpoint_file.exists():
            return None
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = self.checkpoint_file.with_name(f"checkpoint.json.{label}-{stamp}.bak")
        shutil.copy2(self.checkpoint_file, target)
        return target

    def reconcile(self, dry_run: bool = False) -> dict:
        original = self.checkpoint
        self.checkpoint = copy.deepcopy(original)
        stats = reconcile_checkpoint(self.output_dir, self.checkpoint)
        if dry_run:
            self.checkpoint = original
            return stats
        self._backup_checkpoint("pre-reconcile")
        self._save_checkpoint()
        return stats

    def preflight_checks(self, require_minio: bool = False, required_gb: float = 2):
        healthy = []
        blacklisted = []
        live = detect_live_nodes(9)
        for name, ip, _ in live:
            pw = get_password(name)
            # Temp datasets live under /tmp/fair, so check /tmp, not just /.
            out, _, rc = ssh_exec(name, "df --output=avail /tmp | tail -1")
            if rc != 0:
                log(f"  Preflight: {name} unreachable for df", self.log_file)
                blacklisted.append((name, ip))
                continue
            try:
                avail_gb = int(out.strip()) // (1024 * 1024)
            except ValueError:
                blacklisted.append((name, ip))
                continue
            if avail_gb < required_gb:
                log(f"  Preflight: {name} only {avail_gb} GB free on /tmp (need ≥ {required_gb:g})", self.log_file)
                blacklisted.append((name, ip))
                continue
            # MinIO is required only for MinIO-backed runs.
            if require_minio:
                out, _, rc = ssh_exec(
                    name,
                    "curl -sI http://192.168.0.221:9000/minio/health/live 2>/dev/null | head -1")
                if not out:
                    log(f"  Preflight: {name} cannot reach MinIO", self.log_file)
                    blacklisted.append((name, ip))
                    continue
            self._node_disk_gb[name] = avail_gb
            healthy.append((name, ip))
        return healthy, blacklisted

    def _rank_nodes_by_storage(self, candidates):
        scored = []
        for name, ip in candidates:
            out, _, rc = ssh_exec(name, "df --output=avail / | tail -1")
            if rc != 0:
                continue
            try:
                avail_gb = int(out.strip()) // (1024 * 1024)
            except ValueError:
                avail_gb = 0
            self._node_disk_gb[name] = avail_gb
            scored.append((avail_gb, name, ip))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [(n, i) for _, n, i in scored]

    def _parse_failed_node(self, error):
        err_str = str(error)
        scores: dict[str, int] = {}
        for name, ip in ALL_NODES.items():
            count = err_str.count(name) + err_str.count(ip)
            if count > 0:
                scores[name] = count
        if not scores:
            return None
        max_score = max(scores.values())
        top = [n for n, s in scores.items() if s == max_score]
        if len(top) == 1:
            return top[0], ALL_NODES[top[0]]
        top.sort(key=lambda n: self._node_disk_gb.get(n, 0))
        return top[0], ALL_NODES[top[0]]

    def _cleanup_entry_data(self, entry):
        self._active_data_key = None
        self._active_data_path = None
        self._active_data_kind = None
        self._active_data_nodes = []
        self._active_cache_key = None
        self._active_cache_dir = None
        clean_tmp(dry_run=False)

    def _is_completed(self, key):
        return key in self.checkpoint.get("completed", [])

    def _mark_completed(self, key: str) -> None:
        completed = self.checkpoint.setdefault("completed", [])
        if key not in completed:
            completed.append(key)
        self.checkpoint["completed"] = sorted(set(completed))
        self.checkpoint["errors"] = [
            e for e in self.checkpoint.get("errors", []) if _entry_key(e.get("entry", e)) != key]
        self.checkpoint["permanent_failures"] = [
            e for e in self.checkpoint.get("permanent_failures", [])
            if _entry_key(e.get("entry", e)) != key]
        self._save_checkpoint()

    def _mark_failed(self, entry: dict, error: object) -> None:
        key = entry["key"]
        if key in self.checkpoint.get("completed", []):
            return
        err = {"entry": entry, "error": redact_secrets(str(error))}
        self.checkpoint["permanent_failures"] = [
            e for e in self.checkpoint.get("permanent_failures", [])
            if _entry_key(e.get("entry", e)) != key]
        self.checkpoint["errors"] = [
            e for e in self.checkpoint.get("errors", [])
            if _entry_key(e.get("entry", e)) != key]
        self.checkpoint["permanent_failures"].append(err)
        self.checkpoint["errors"].append(err)
        self.ledger.add_error(err)
        self._save_checkpoint()

    def _build_matrix(self, dataset_sizes, engines, methods, test_types, n_values, k_values, dup_levels, reps):
        """Build the paired matrix.

        Grouping is (size, dup, n, engine): every test/k/rep for one engine at
        one node count uses the same distributed dataset, then the other
        engine runs the same cells. This keeps a true pair close together
        without re-copying a 5 GB dataset for every result.
        """
        keys = []
        for size_mb in dataset_sizes:
            for dup in dup_levels:
                for n in n_values:
                    for engine_name in engines:
                        cfg = ENGINES[engine_name]
                        for method in methods:
                            if method not in cfg["methods"]:
                                continue
                            for test_key in test_types:
                                test_cfg = TEST_TYPES[test_key]
                                test_label = test_cfg["label"]
                                filter_fn = test_cfg["filter"]
                                for k in k_values:
                                    if not filter_fn(n, k):
                                        continue
                                    for rep in range(1, reps + 1):
                                        is_weak = (test_label == "weak")
                                        actual_size = size_mb * n if is_weak else size_mb
                                        key = build_checkpoint_key(
                                            engine_name, method, size_mb, test_label, n, k, dup, rep)
                                        keys.append({
                                            "key": key,
                                            "engine": engine_name,
                                            "method": method,
                                            "size_mb": size_mb,
                                            "actual_size_mb": actual_size,
                                            "test_type": test_label,
                                            "n": n, "k": k,
                                            "dup": dup, "rep": rep,
                                        })
        return keys

    def _get_live_nodes(self, n, preferred=None):
        if self._pinned_nodes:
            candidates = [
                (name, ALL_NODES[name]) for name in self._pinned_nodes
                if name in ALL_NODES and name not in self._blacklist]
        elif preferred:
            candidates = [(name, ip) for name, ip in preferred if name not in self._blacklist]
        else:
            live = detect_live_nodes(9)
            candidates = [(name, ip) for name, ip, _ in live if name not in self._blacklist]
            candidates = self._rank_nodes_by_storage(candidates)
        if len(candidates) < n:
            return None, None, None, None, [c[0] for c in candidates]
        selected = candidates[:n]
        selected_names = [c[0] for c in selected]
        selected_ips = [c[1] for c in selected]
        hosts = ",".join(selected_ips)
        master = selected_names[0]
        master_ip = selected_ips[0]
        return hosts, selected_names, master, master_ip, [c[0] for c in candidates]

    def _deploy_engine(self, engine_cfg, node_names):
        return ensure_engine_on_nodes(
            node_names=node_names,
            engine_path=engine_cfg["path"])

    def _canonical_cache(self, size_mb, dup_pct, n) -> Path:
        """Keep only the current canonical cache so 5 GB runs fit on /tmp."""
        key = (int(size_mb), str(dup_pct), int(n))
        if self._active_cache_key != key:
            if self._active_cache_dir is not None:
                shutil.rmtree(self._active_cache_dir, ignore_errors=True)
            cache_dir = TEMP_ROOT / f"canonical_{size_mb}_{dup_pct}_{n}"
            cache_dir.mkdir(parents=True, exist_ok=True)
            self._active_cache_dir = cache_dir
            self._active_cache_key = key
            log(f"  Dataset cache: {cache_dir.name}", self.log_file)
        return self._active_cache_dir

    def _clear_remote_data(self) -> None:
        """Remove the last distributed dataset from its nodes (never results)."""
        if self._active_data_path:
            for node in self._active_data_nodes:
                if self._active_data_kind == "single":
                    ssh_exec(node, f"rm -f {self._active_data_path} 2>/dev/null", timeout=30)
                else:
                    ssh_exec(node, f"rm -rf {self._active_data_path} 2>/dev/null", timeout=30)
        self._active_data_key = None
        self._active_data_path = None
        self._active_data_kind = None
        self._active_data_nodes = []

    def smoke_test(self):
        log("Running smoke test...", self.log_file)
        live = detect_live_nodes(9)
        live_names = [name for name, _, _ in live]
        if len(live_names) < 2:
            log(f"FAIL: Only {len(live_names)} nodes online, need >= 2", self.log_file)
            return False
        for engine_name, cfg in ENGINES.items():
            log(f"  Testing {engine_name}...", self.log_file)
            smoke_engine_path = self._deploy_engine(cfg, live_names[:2])
            if cfg["data_parallel"]:
                for method in cfg["methods"]:
                    streams_dir = "/tmp/fair_smoke_streams"
                    data_dir = "/tmp/fair_smoke_data"
                    generate_multistream_dataset(streams_dir, 2, 10, 30)
                    try:
                        if method == "minio":
                            minio_upload_and_distribute(2, streams_dir, data_dir, live_names[:2])
                        else:
                            distribute_multistream(2, streams_dir, data_dir, live_names[:2])
                        result = run_engine(
                            n=2, k=1, data_path=data_dir,
                            engine_path=smoke_engine_path,
                            data_parallel=True,
                            hosts=",".join([ALL_NODES[n] for n in live_names[:2]]),
                            master_name=live_names[0],
                            master_ip=ALL_NODES[live_names[0]],
                            pw=get_password(live_names[0]))
                        log(f"    {method}: ✓ {result.get('throughput_mbps', '?')} MB/s", self.log_file)
                    except Exception as e:
                        log(f"    {method}: ✗ {e}", self.log_file)
                        return False
                    finally:
                        if method == "minio":
                            cleanup_minio_multistream(2, data_dir, live_names[:2], streams_dir)
                        else:
                            cleanup_multistream(2, data_dir, live_names[:2], streams_dir)
            else:
                local_file = "/tmp/fair_smoke.dat"
                remote_file = "/tmp/fair_smoke.dat"
                generate_single_dataset(local_file, 10, 30)
                distribute_single_file(2, local_file, remote_file, live_names[:2])
                try:
                    result = run_engine(
                        n=2, k=1, data_path=remote_file,
                        engine_path=smoke_engine_path,
                        data_parallel=False,
                        hosts=",".join([ALL_NODES[n] for n in live_names[:2]]),
                        master_name=live_names[0],
                        master_ip=ALL_NODES[live_names[0]],
                        pw=get_password(live_names[0]))
                    log(f"    scp: ✓ {result.get('throughput_mbps', '?')} MB/s", self.log_file)
                except Exception as e:
                    log(f"    scp: ✗ {e}", self.log_file)
                    return False
                finally:
                    for node in live_names[:2]:
                        ssh_exec = subprocess.run(
                            f"sshpass -p '{get_password(node)}' ssh {SSH_OPTS} {node}@{ALL_NODES[node]} \"rm -f {remote_file} 2>/dev/null\"",
                            shell=True, capture_output=True)
                    Path(local_file).unlink(missing_ok=True)
        log("Smoke test PASSED", self.log_file)
        return True

    def _mpi_connectivity_check(self, hosts, master_name, master_ip):
        pw = get_password(master_name)
        script = (
            "#!/bin/bash\n"
            f"mpirun --allow-run-as-root "
            f"--mca btl_tcp_if_include {MPI_INTERFACE} "
            f"--mca oob_tcp_if_include {MPI_INTERFACE} "
            f"--mca orte_base_help_aggregate 0 --mca routed direct "
            f"-x PATH "
            f"-host {hosts} "
            f"hostname\n"
        )
        script_path = "/tmp/fair_mpi_check.sh"
        subprocess.run(
            f"sshpass -p '{pw}' ssh {SSH_OPTS} {master_name}@{master_ip} \"cat > {script_path}\"",
            shell=True, input=script.encode(), capture_output=True
        )
        subprocess.run(
            f"sshpass -p '{pw}' ssh {SSH_OPTS} {master_name}@{master_ip} \"chmod +x {script_path}\"",
            shell=True, capture_output=True
        )
        r = subprocess.run(
            f"sshpass -p '{pw}' ssh {SSH_OPTS} {master_name}@{master_ip} \"bash {script_path}\"",
            shell=True, capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            log(f"MPI check failed (rc={r.returncode}): {r.stderr[:200]}", self.log_file)
            return False
        return True

    def run(self, dataset_sizes=None, engines=None, methods=None,
            test_types=None, n_values=None, k_values=None,
            dup_levels=None, reps=None, resume=False, best_nodes=None,
            node_pool=None, pinned_nodes=None):
        if node_pool is None:
            node_pool = NODE_NAMES
        self._pinned_nodes = list(pinned_nodes or [])
        if dataset_sizes is None:
            from config import DEFAULT_DATASET_SIZES_MB
            dataset_sizes = DEFAULT_DATASET_SIZES_MB
        if engines is None:
            engines = list(ENGINES.keys())
        if methods is None:
            methods = ["scp", "minio"]
        if test_types is None:
            test_types = list(TEST_TYPES.keys())
        if n_values is None:
            from config import DEFAULT_N_VALUES
            n_values = DEFAULT_N_VALUES
        if k_values is None:
            from config import DEFAULT_K_VALUES
            k_values = DEFAULT_K_VALUES
        if dup_levels is None:
            from config import DEFAULT_DUP_LEVELS
            dup_levels = DEFAULT_DUP_LEVELS
        if reps is None:
            reps = 3

        # Step 1 — Clear only temporary data, then run preflight checks.
        self._blacklist = set()
        self._preferred_nodes = None
        self._active_cache_key = None
        self._active_cache_dir = None
        self._active_data_key = None
        self._active_data_path = None
        self._active_data_kind = None
        self._active_data_nodes = []
        try:
            clean_tmp(dry_run=False)
            log("Cleared previous /tmp/fair data", self.log_file)
        except Exception as exc:
            log(f"Temp cleanup warning: {redact_secrets(exc)}", self.log_file)
        required_gb = max(dataset_sizes) / 1024 + 2
        log(f"Running preflight checks (need ≥ {required_gb:g} GB free on /tmp)...", self.log_file)
        healthy, blacklisted = self.preflight_checks(
            require_minio=("minio" in methods), required_gb=required_gb)
        for name, ip in blacklisted:
            self._blacklist.add(name)
            log(f"  Blacklisted: {name} ({ip})", self.log_file)

        # Restrict to node pool
        pool_set = set(node_pool)
        healthy = [h for h in healthy if h[0] in pool_set]
        self._blacklist = {n for n in self._blacklist if n in pool_set}
        if not healthy:
            log(f"No healthy nodes in pool: {', '.join(node_pool)}", self.log_file)
            return
        log(f"  Pool: {len(healthy)} healthy ({', '.join(n for n, _ in healthy)})", self.log_file)

        # Step 2 — Pin nodes or rank by storage
        if self._pinned_nodes:
            missing = [n for n in self._pinned_nodes if n not in {h[0] for h in healthy}]
            if missing:
                log(f"Pinned nodes unavailable: {', '.join(missing)} — aborting", self.log_file)
                return
            self._preferred_nodes = [
                (n, ALL_NODES[n]) for n in self._pinned_nodes if n in {h[0] for h in healthy}]
            log(f"  Pinned nodes: {', '.join(n for n, _ in self._preferred_nodes)}", self.log_file)
        elif best_nodes is not None:
            n_values = [best_nodes]
            self._preferred_nodes = self._rank_nodes_by_storage(healthy)
            top_n = [n for n, _ in self._preferred_nodes[:best_nodes]]
            log(f"  Storage-ranked nodes (top {best_nodes}): {', '.join(top_n)}", self.log_file)
        else:
            self._preferred_nodes = self._rank_nodes_by_storage(healthy)

        # Step 2b — MPI connectivity check
        check_nodes = self._preferred_nodes or healthy
        if len(check_nodes) >= 2:
            mpi_hosts = ",".join([check_nodes[0][1], check_nodes[1][1]])
            log("Running MPI connectivity check...", self.log_file)
            if not self._mpi_connectivity_check(mpi_hosts, check_nodes[0][0], check_nodes[0][1]):
                log(f"MPI connectivity check FAILED — aborting", self.log_file)
                return

        matrix = self._build_matrix(
            dataset_sizes, engines, methods, test_types,
            n_values, k_values, dup_levels, reps)

        # Filter matrix by max available healthy nodes
        max_avail = len(healthy)
        matrix = [m for m in matrix if m["n"] <= max_avail]
        if not matrix:
            log(f"Not enough healthy nodes ({max_avail}) for any entry in matrix", self.log_file)
            return

        if resume:
            stats = self.reconcile()
            log(
                f"Reconciled: {stats['results']} results, {stats['added']} newly completed, "
                f"{stats['failed']} unresolved failures", self.log_file)
            # Do not drop completed keys outside this matrix: append mode is used
            # to add a smaller storage-feasible slice to an existing run.
            pending = [m for m in matrix if not self._is_completed(m["key"])]
            log(f"Resuming: {len(pending)}/{len(matrix)} runs pending", self.log_file)
            self.checkpoint["total_runs"] = (
                len(self.checkpoint.get("completed", [])) + len(pending))
            self._save_checkpoint()
            matrix = pending
        else:
            if self.checkpoint_file.exists():
                old = self.checkpoint_file.read_text()
                (self.checkpoint_file.parent / "checkpoint.json.bak").write_text(old)
                log(f"  Backed up previous checkpoint to checkpoint.json.bak", self.log_file)
            self.checkpoint = {"completed": [], "errors": [], "permanent_failures": [], "total_runs": len(matrix),
                               "config": {"dataset_sizes": dataset_sizes, "engines": engines,
                                          "methods": methods, "test_types": test_types,
                                          "n_values": n_values, "k_values": k_values,
                                          "dup_levels": dup_levels, "reps": reps,
                                          "best_nodes": best_nodes,
                                          "pinned_nodes": self._pinned_nodes},
                               "started_at": datetime.now(timezone.utc).isoformat(),
                               "recent_timings": []}
            self.ledger = ThesisLedger()
            log(f"Starting: {len(matrix)} total runs", self.log_file)

        total = len(matrix)
        prev_size = None
        for idx, entry in enumerate(matrix):
            if self._is_completed(entry["key"]):
                continue

            # Stop signal check
            stop_signal = Path("/tmp/fair_stop.signal")
            if stop_signal.exists():
                stop_signal.unlink()
                log("Stop signal received — saving checkpoint and exiting", self.log_file)
                break

            # Re-rank nodes every 50 iterations (never when nodes are pinned)
            if self._preferred_nodes and not self._pinned_nodes and idx > 0 and idx % 50 == 0:
                healthy_now = [(n, i) for n, i in self._preferred_nodes if n not in self._blacklist]
                if len(healthy_now) >= 2:
                    self._preferred_nodes = self._rank_nodes_by_storage(healthy_now)
                    log(f"  Re-ranked {len(self._preferred_nodes)} nodes by current storage")

            if prev_size is not None and entry["size_mb"] != prev_size:
                self._cleanup_temp_data(prev_size)
            prev_size = entry["size_mb"]
            # Retry loop: max 2 attempts
            succeeded = False
            for attempt in range(1, 3):
                try:
                    self._run_single(entry)
                    self._mark_completed(entry["key"])
                    succeeded = True
                    break
                except Exception as e:
                    failed_node = self._parse_failed_node(e)
                    if failed_node and attempt < 2:
                        node_name, node_ip = failed_node
                        pool = self._pinned_nodes or list(ALL_NODES)
                        would_remain = len(pool) - len(self._blacklist) - 1
                        if would_remain < entry["n"]:
                            log(f"  Skip {entry['key']} — blacklisting {node_name} would leave {would_remain} (need {entry['n']})", self.log_file)
                            self._mark_failed(entry, e)
                            break
                        self._blacklist.add(node_name)
                        log(f"  Retrying {entry['key']} — blacklisted {node_name}, cleaning temp data", self.log_file)
                        self._cleanup_entry_data(entry)
                    elif attempt >= 2:
                        self._mark_failed(entry, e)
                        log(f"  ✗ {entry['engine']} {entry['method']} | {entry['size_mb']}MB | "
                            f"{entry['test_type']} | n{entry['n']}_k{entry['k']}_{entry['dup']}_rep{entry['rep']} "
                            f"— FAILED after retry: {redact_secrets(e)}", self.log_file)
                    else:
                        # No failed node identified, still try retry once
                        log(f"  Retrying {entry['key']} (unidentified node failure)", self.log_file)
                        self._cleanup_entry_data(entry)

            # Track timing for ETA
            if succeeded and hasattr(self, '_run_elapsed') and self._run_elapsed:
                elapsed = self._run_elapsed
                self.checkpoint.setdefault("timings", {})[entry["key"]] = elapsed
                recent = self.checkpoint.get("recent_timings", [])
                recent.append(elapsed)
                if len(recent) > 20:
                    recent[:] = recent[-20:]
                self.checkpoint["recent_timings"] = recent
                self.checkpoint["avg_run_time_sec"] = sum(recent) / len(recent)

            if time.time() - self.last_save > 30:
                self._save_checkpoint()
                self.last_save = time.time()
            pct = (idx + 1) / total * 100
            log(f"Progress: {idx + 1}/{total} ({pct:.1f}%)", self.log_file)

        if prev_size is not None:
            try:
                self._cleanup_temp_data(prev_size)
            except Exception as exc:
                log(f"Temp cleanup warning: {redact_secrets(exc)}", self.log_file)
        try:
            self._final_cleanup()
        except Exception as exc:
            log(f"Final cleanup warning: {redact_secrets(exc)}", self.log_file)
        self._save_checkpoint()
        try:
            n = self.ledger.export(self.ledger_file)
        except Exception as exc:
            n = 0
            log(f"Ledger export failed: {redact_secrets(exc)}", self.log_file)
        err_count = len(self.checkpoint.get("errors", []))
        log(f"Complete: {n} runs, {err_count} errors", self.log_file)

    def _cleanup_temp_data(self, size_mb):
        """Remove temporary datasets at a size boundary; results are untouched."""
        report = clean_tmp(dry_run=False)
        freed = report.get("total_bytes", 0)
        log(f"Cleaned temp data for {size_mb}MB ({freed / (1024**3):.2f} GB scanned)", self.log_file)

    def _final_cleanup(self):
        """Remove /tmp/fair on all nodes after a benchmark; results are untouched."""
        report = clean_tmp(dry_run=False)
        errors = [item for item in report.get("nodes", []) if item.get("error")]
        if errors:
            log(f"Final cleanup warnings: {errors}", self.log_file)
        log("Final cleanup: removed /tmp/fair on all nodes", self.log_file)

    def _run_single(self, entry):
        engine_name = entry["engine"]
        cfg = ENGINES[engine_name]
        method = entry["method"]
        size_mb = entry["actual_size_mb"]
        test_type = entry["test_type"]
        n = entry["n"]
        k = entry["k"]
        dup = entry["dup"]
        rep = entry["rep"]
        try:
            dup_pct = int(dup)
        except ValueError:
            dup_pct = 30 if dup == "low" else 70

        hosts, node_names, master, master_ip, all_live = self._get_live_nodes(n, preferred=self._preferred_nodes)
        if hosts is None:
            raise RuntimeError(f"Only {len(all_live)} nodes online, need {n}")

        remote_engine_path = self._deploy_engine(cfg, node_names)

        remote_base = "/tmp/fair"
        cache_dir = self._canonical_cache(size_mb, dup_pct, n)
        manifest = ensure_canonical_dataset(cache_dir, n, size_mb, dup_pct)
        actual_size_mb = manifest["actual_size_mb"]
        dataset_hash = manifest["sha256"]

        if cfg["data_parallel"]:
            # Decentralized runs read rank partitions; reuse them for every
            # test and repetition at this (size, dup, n).
            data_dir = f"{remote_base}/data_{actual_size_mb}_{dup_pct}_{n}_parts"
            data_key = (actual_size_mb, dup_pct, n, "multistream", tuple(node_names))
            if self._active_data_key != data_key:
                self._clear_remote_data()
                (cache_dir / "single.dat").unlink(missing_ok=True)
                if method == "minio":
                    minio_upload_and_distribute(n, str(cache_dir), data_dir, node_names)
                else:
                    distribute_multistream(n, str(cache_dir), data_dir, node_names)
                self._active_data_key = data_key
                self._active_data_path = data_dir
                self._active_data_kind = "parts"
                self._active_data_nodes = list(node_names)
                log(f"  Distributed dataset: {data_dir}", self.log_file)
            data_path = data_dir
            data_parallel = True
        else:
            # Centralized runs read one concatenated file; reuse it for every
            # test and repetition at this (size, dup, n).
            single_file = cache_dir / "single.dat"
            if not single_file.exists() or single_file.stat().st_size != manifest["total_bytes"]:
                concat_streams(cache_dir, n, single_file)
            remote_file = f"{remote_base}/data_{actual_size_mb}_{dup_pct}_{n}_single.dat"
            data_key = (actual_size_mb, dup_pct, n, "single", tuple(node_names))
            if self._active_data_key != data_key:
                self._clear_remote_data()
                distribute_single_file(n, str(single_file), remote_file, node_names)
                self._active_data_key = data_key
                self._active_data_path = remote_file
                self._active_data_kind = "single"
                self._active_data_nodes = list(node_names)
                log(f"  Distributed dataset: {remote_file}", self.log_file)
            data_path = remote_file
            data_parallel = False

        t0 = time.time()
        result = run_engine(
            n=n, k=k, data_path=data_path,
            engine_path=remote_engine_path,
            data_parallel=data_parallel,
            hosts=hosts,
            master_name=master,
            master_ip=master_ip,
            pw=get_password(master))

        elapsed = time.time() - t0
        self._run_elapsed = elapsed
        result["timestamp"] = datetime.now(timezone.utc).isoformat()

        out_dir = self.output_dir / f"{engine_name}_{method}" / test_type / f"{entry['size_mb']}MB" / f"n{n}_k{k}_{dup}_rep{rep}"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "result.json").write_text(json.dumps(result, indent=2))

        metadata = {
            "engine": engine_name, "method": method,
            "size_mb": entry["size_mb"], "actual_size_mb": actual_size_mb,
            "test_type": test_type,
            "n": n, "k": k, "dup": dup, "rep": rep,
            "duplication_pct": dup_pct,
            "chunk_size": CHUNK_SIZE,
            "nodes": [ALL_NODES[nn] for nn in node_names],
            "node_names": list(node_names),
            "dataset_sha256": dataset_hash,
            "dataset_layout": "multistream" if cfg["data_parallel"] else "single-concatenated",
            "dataset_files": [item["name"] for item in manifest["files"]],
            "dataset_cache": str(cache_dir),
            "total_wall_seconds": round(elapsed, 2),
            "timestamp": result["timestamp"],
        }
        (out_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))

        self.ledger.add_run({
            "engine": engine_name, "method": method,
            "size_mb": entry["size_mb"], "actual_size_mb": actual_size_mb,
            "test_type": test_type,
            "n": n, "k": k, "dup": dup, "rep": rep,
            "result": result, "total_wall_seconds": round(elapsed, 2),
            "output_dir": str(out_dir.relative_to(self.output_dir)),
            "dataset_sha256": dataset_hash,
            "dataset_layout": metadata["dataset_layout"],
            "node_names": list(node_names),
        })

        tp = result.get("throughput_mbps", "?")
        log(f"  {entry['engine']} {entry['method']} | {entry['size_mb']}MB | "
            f"{test_type} | n{n}_k{k}_{dup}_rep{rep} → {tp} MB/s ({elapsed:.1f}s)",
            self.log_file)

    def resume_failed(self):
        self.checkpoint = self._load_checkpoint()
        stats = self.reconcile()
        log(
            f"Resume: {stats['results']} valid results, {stats['added']} newly completed, "
            f"{stats['failed']} unresolved failures", self.log_file)
        failures = list(self.checkpoint.get("permanent_failures", []))
        if not failures:
            log("No permanently failed runs to retry", self.log_file)
            return

        config = self.checkpoint.get("config", {})
        best_nodes = config.get("best_nodes")

        log(f"Resume failed: {len(failures)} runs to retry", self.log_file)

        # Fresh preflight
        self._blacklist = set()
        sizes = config.get("dataset_sizes", [5120])
        required_gb = max(sizes) / 1024 + 2
        healthy, blacklisted = self.preflight_checks(
            require_minio=("minio" in config.get("methods", ["scp"])),
            required_gb=required_gb)
        for name, _ in blacklisted:
            self._blacklist.add(name)

        # Wipe temporary data only; saved results are untouched.
        log("  Wiping /tmp/fair on all nodes...", self.log_file)
        clean_tmp(dry_run=False)

        # If --best was used originally, re-rank
        if best_nodes is not None:
            self._preferred_nodes = self._rank_nodes_by_storage(healthy)
            log(f"  Re-ranked nodes by storage: {', '.join(n for n, _ in self._preferred_nodes)}", self.log_file)
        else:
            self._preferred_nodes = None

        retried = 0
        self.ledger = ThesisLedger()
        if self.ledger_file.exists():
            existing = json.loads(self.ledger_file.read_text())
            for run in existing.get("runs", []):
                self.ledger.add_run(run)
        for err_entry in failures:
            entry = err_entry.get("entry", err_entry)
            key = _entry_key(entry)
            if key is None or key in self.checkpoint.get("completed", []):
                continue
            available = [h for h in healthy if h[0] not in self._blacklist]
            max_avail = len(available)
            if entry["n"] > max_avail:
                log(f"  Skip {key}: need {entry['n']} nodes, only {max_avail} healthy", self.log_file)
                continue
            try:
                self._run_single(entry)
                self._mark_completed(key)
                retried += 1
                log(f"  ✓ Retry OK: {key}", self.log_file)
            except Exception as e:
                self._mark_failed(entry, e)
                log(f"  ✗ Retry failed: {key} — {redact_secrets(e)}", self.log_file)

        completed_set = set(self.checkpoint.get("completed", []))
        self.checkpoint["completed"] = sorted(completed_set)
        self.checkpoint["permanent_failures"] = [
            e for e in self.checkpoint.get("permanent_failures", [])
            if _entry_key(e.get("entry", e)) not in completed_set]
        self.checkpoint["errors"] = [
            e for e in self.checkpoint.get("errors", [])
            if _entry_key(e.get("entry", e)) not in completed_set]
        self.checkpoint["total_runs"] = max(
            int(self.checkpoint.get("total_runs", 0)), len(completed_set))
        self._save_checkpoint()
        n = self.ledger.export(self.ledger_file)
        log(f"Resume failed complete: {retried} retried, {n} total runs", self.log_file)
