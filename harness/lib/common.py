"""Shared utilities for the benchmark suite: cluster, engine, results, config."""

import fcntl
import hashlib
import json
import os
import re
import shlex
import subprocess
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEMP_ROOT = Path("/tmp/fair")
BENCHMARKS_DIR = PROJECT_ROOT / "Benchmarks"
CONFIG_DIR = BENCHMARKS_DIR / "config"
THESIS_DATA_DIR = PROJECT_ROOT / "THESIS_DATA"
CHUNK_SIZE = 8192
MPI_INTERFACE = "192.168.0.0/24"
SSH_OPTS = "-o BatchMode=no -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

MINIO_ALIAS = "myminio"
MINIO_BUCKET = "dedup-benchmark"
MINIO_ENDPOINT = "http://192.168.0.221:9000"
MINIO_USER = "minioadmin"
MINIO_PASS = "minioadmin123"

_SECRET_PATTERNS = [
    (re.compile(r"(sshpass\s+-p\s+)(['\"]?)([^'\"\s]+)\2"), r"\1\2***\2"),
    (re.compile(r"(?i)((?:password|passwd|minio_pass)\s*[=:]\s*)(['\"]?)([^'\"\s]+)\2"), r"\1\2***\2"),
    (re.compile(r"(?i)(echo\s+)(['\"])([^'\"]+)\2(\s*\|\s*sudo\s+-S)"), r"\1\2***\2\4"),
    (re.compile(r"(mc\s+alias\s+set\s+\S+\s+\S+\s+\S+\s+)(\S+)"), r"\1***"),
    (re.compile(r"(MC_HOST_[A-Za-z0-9_]+\s*=\s*\w+://[^:]+:)([^@]+)(@)"), r"\1***\3"),
]


def redact_secrets(text: object) -> str:
    """Remove credentials from commands and error text before logging."""
    value = str(text)
    for pattern, replacement in _SECRET_PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def assert_safe_cleanup_target(path: str | Path) -> Path:
    """Only /tmp/fair may be removed. Resolve symlinks and refuse project paths."""
    raw = Path(path)
    if raw.is_symlink():
        raise ValueError(f"refusing symlink cleanup target: {raw}")
    resolved = raw.resolve(strict=False)
    expected = TEMP_ROOT.resolve(strict=False)
    if resolved != expected:
        raise ValueError(f"refusing cleanup target {raw} (resolved {resolved}); only {expected} is allowed")
    project = PROJECT_ROOT.resolve(strict=False)
    if resolved == project or project in resolved.parents:
        raise ValueError(f"refusing cleanup target inside project: {resolved}")
    return resolved


@contextmanager
def file_lock(path: str | Path):
    """Cross-process advisory lock used for checkpoint and log writes."""
    lock_path = Path(str(path) + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def atomic_write_json(path: str | Path, data: object) -> None:
    """Write JSON atomically so an interrupted run never leaves a partial checkpoint."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f"{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def sha256_files(paths: list[str | Path]) -> str:
    digest = hashlib.sha256()
    for path in paths:
        with open(path, "rb") as handle:
            while True:
                block = handle.read(1024 * 1024)
                if not block:
                    break
                digest.update(block)
    return digest.hexdigest()


def run_remote(node_name: str, cmd: str, timeout: int = 300) -> subprocess.CompletedProcess:
    """Run a remote command without a shell on the controller side."""
    ip = ALL_NODES[node_name]
    pw = get_password(node_name)
    argv = ["sshpass", "-p", pw, "ssh", *shlex.split(SSH_OPTS), f"{node_name}@{ip}", cmd]
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(redact_secrets(f"remote command timed out on {node_name}: {exc}")) from None


def detect_live_nodes(max_n: int = 9) -> list:
    """SSH into all nodes, return list of (name, ip, 'ssh_ok') that are reachable."""
    live = []
    for name in NODE_NAMES[:max_n]:
        ip = ALL_NODES[name]
        pw = get_password(name)
        try:
            r = subprocess.run(
                ["sshpass", "-p", pw, "ssh", "-o", "ConnectTimeout=3",
                 "-o", "StrictHostKeyChecking=no",
                 f"{name}@{ip}", "hostname"],
                capture_output=True, text=True, timeout=10)
        except Exception:
            continue
        if r.returncode == 0:
            live.append((name, ip, "ssh_ok"))
    return live


def load_env_nodes() -> dict:
    """Parse .env.nodes → {server_name: ip}."""
    env_file = PROJECT_ROOT / ".env.nodes"
    nodes = {}
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                name = key.replace("SERVER", "server").replace("_IP", "")
                nodes[name] = val
    return dict(sorted(nodes.items(), key=lambda x: int(x[0].replace("server", ""))))


def get_password(node_name: str) -> str:
    return node_name


def ssh_exec(node_name: str, cmd: str, timeout: int = 300) -> tuple:
    try:
        result = run_remote(node_name, cmd, timeout=timeout)
        return result.stdout.strip(), redact_secrets(result.stderr.strip()), result.returncode
    except Exception as exc:
        return "", redact_secrets(str(exc)), 1


def scp_to_node(node_name: str, src: str, dst: str, timeout: int = 1800) -> bool:
    ip = ALL_NODES[node_name]
    pw = get_password(node_name)
    argv = ["sshpass", "-p", pw, "scp", *shlex.split(SSH_OPTS), src, f"{node_name}@{ip}:{dst}"]
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False


def scp_from_node(node_name: str, src: str, dst: str, timeout: int = 1800) -> bool:
    ip = ALL_NODES[node_name]
    pw = get_password(node_name)
    argv = ["sshpass", "-p", pw, "scp", *shlex.split(SSH_OPTS), f"{node_name}@{ip}:{src}", dst]
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False


ALL_NODES = load_env_nodes()
NODE_NAMES = list(ALL_NODES.keys())
NODE_IPS = list(ALL_NODES.values())


def get_hostfile_subset(n: int = None, hosts: list = None) -> str:
    if hosts:
        return ",".join(hosts)
    return ",".join(NODE_IPS[:n])


def get_run_dir(phase: str, n: int, k: int, dup: str, rep: int, test: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"phase_{phase}_n{n}_k{k}_{dup}_rep{rep}_{test}"
    run_dir = THESIS_DATA_DIR / "benchmarks" / f"phase_{phase}" / name
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def load_phases_config() -> dict:
    config_file = CONFIG_DIR / "phases.json"
    if not config_file.exists():
        raise FileNotFoundError(f"Phase config not found: {config_file}")
    with open(config_file) as f:
        return json.load(f)


def get_engine_path(phase_config: dict) -> str:
    return phase_config["engine"]


def ensure_engine_on_nodes(n: int = None, phase_config: dict = None, node_names: list = None, engine_path: str = None):
    """Deploy engine binary to any node that's missing it."""
    if engine_path is None:
        engine_path = get_engine_path(phase_config)
    if not Path(engine_path).exists():
        raise FileNotFoundError(f"Engine binary not found: {engine_path}")
    engine_name = Path(engine_path).name
    remote_path = f"/tmp/{engine_name}"
    if node_names is None:
        node_names = NODE_NAMES[:n]
    for node_name in node_names:
        ip = ALL_NODES[node_name]
        pw = get_password(node_name)
        out, err, rc = ssh_exec(node_name, f"test -f {remote_path} && echo OK", timeout=30)
        if "OK" not in out:
            print(f"  Deploying {engine_name} to {node_name}...")
            scp_to_node(node_name, engine_path, remote_path)
            ssh_exec(node_name, f"chmod +x {remote_path}", timeout=30)
    return remote_path


def run_engine(n: int, k: int, data_path: str, phase_config: dict = None, engine_path: str = None, data_parallel: bool = False, hosts: str = None, master_name: str = None, master_ip: str = None, pw: str = None) -> dict:
    """Run the MPI engine for the given phase config."""
    if hosts is None:
        hosts = get_hostfile_subset(n)
    if engine_path is None:
        engine_path = get_engine_path(phase_config)
    if data_parallel is None and phase_config is not None:
        data_parallel = phase_config.get("data_parallel", False)
    if master_name is None:
        master_name = NODE_NAMES[0]
    if master_ip is None:
        master_ip = ALL_NODES[master_name]
    if pw is None:
        pw = get_password(master_name)

    if data_parallel:
        cmd_body = f"{engine_path} --data-parallel {data_path} {CHUNK_SIZE} {k}"
    else:
        cmd_body = f"{engine_path} {data_path} {CHUNK_SIZE} {k}"

    script = (
        "#!/bin/bash\n"
        f"mpirun --allow-run-as-root "
        f"--mca btl_tcp_if_include {MPI_INTERFACE} "
        f"--mca oob_tcp_if_include {MPI_INTERFACE} "
        f"--mca orte_base_help_aggregate 0 --mca routed direct "
        f"-x PATH "
        f"-host {hosts} "
        f"{cmd_body}\n"
    )

    script_path = "/tmp/run_bench.sh"
    base = ["sshpass", "-p", pw, "ssh", *shlex.split(SSH_OPTS), f"{master_name}@{master_ip}"]
    try:
        subprocess.run(base + [f"cat > {script_path}"], input=script.encode(), capture_output=True, timeout=30)
        subprocess.run(base + [f"chmod +x {script_path}"], capture_output=True, timeout=30)
        r = subprocess.run(base + [f"bash {script_path}"], capture_output=True, text=True, timeout=1800)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(redact_secrets(f"engine command timed out: {exc}")) from None
    if r.returncode != 0:
        raise RuntimeError(redact_secrets(f"Engine failed (rc={r.returncode}): {r.stderr[:300]}"))
    lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip().startswith("{")]
    if not lines:
        raise RuntimeError(redact_secrets(f"No JSON output. stdout: {r.stdout[:500]}"))
    return json.loads(lines[-1])


def save_result(run_dir: Path, result: dict, metadata: dict):
    (run_dir / "result.json").write_text(json.dumps(result, indent=2))
    (run_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))
    summary = {
        "n": metadata.get("n"), "k": metadata.get("k"),
        "dup": metadata.get("duplication_level"),
        "phase": metadata.get("phase"), "test": metadata.get("test"),
        "total_seconds": result.get("total_seconds"),
        "throughput_mbps": result.get("throughput_mbps"),
        "dedup_ratio": result.get("dedup_ratio"),
        "comm_seconds": result.get("comm_seconds"),
        "hash_seconds": result.get("hash_seconds"),
        "timestamp": result.get("timestamp"),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"    → {run_dir}")


def cleanup_file(n: int, path: str):
    for node_name in NODE_NAMES[:n]:
        ssh_exec(node_name, f"rm -f {path} 2>/dev/null")


def ensure_remote_dir(node_name: str, path: str):
    """Create a temp directory without sudo; /tmp is writable by the node user."""
    ssh_exec(node_name, f"mkdir -p {path}", timeout=30)
