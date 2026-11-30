"""Single-stream and multi-stream dataset generation."""

import json
import os
import random
import shutil
import subprocess
from pathlib import Path

from lib.common import (
    NODE_NAMES, ALL_NODES, get_password, SSH_OPTS, ensure_remote_dir,
    MINIO_ALIAS, MINIO_ENDPOINT, MINIO_USER, MINIO_PASS, MINIO_BUCKET,
    sha256_file, sha256_files, atomic_write_json, scp_to_node, ssh_exec,
    redact_secrets,
)

CHUNK_SIZE = 8 * 1024

POPULARITY_TIERS = [
    (0.50, 1, "rare"),
    (0.20, 2, "common"),
    (0.15, 4, "frequent"),
    (0.10, 8, "popular"),
    (0.05, "all", "hot"),
]


def generate_single_dataset(filepath: str, size_mb: int, duplication_pct: int, seed: int = 42):
    rng = random.Random(seed)
    chunk_size = CHUNK_SIZE
    total_bytes = size_mb * 1024 * 1024
    total_chunks = total_bytes // chunk_size
    unique_ratio = 1.0 - (duplication_pct / 100.0)
    unique_count = max(1, int(total_chunks * unique_ratio))
    pool = [rng.randbytes(chunk_size) for _ in range(unique_count)]
    with open(filepath, 'wb') as f:
        for _ in range(total_chunks):
            f.write(rng.choice(pool))
    actual_mb = Path(filepath).stat().st_size / (1024 * 1024)
    print(f"    {filepath}: {actual_mb:.0f} MB ({total_chunks} chunks, {unique_count} unique)")


def compute_popularity(total_chunks: int, num_streams: int, rng: random.Random | None = None):
    rng = rng or random.Random(42)
    assignments = []
    remaining = total_chunks
    for frac, copies, _ in POPULARITY_TIERS:
        count = int(total_chunks * frac)
        if copies == "all":
            copies = num_streams
        copies = min(copies, num_streams)
        for _ in range(count):
            target_files = rng.sample(range(num_streams), copies)
            assignments.append(target_files)
        remaining -= count
    for _ in range(max(0, remaining)):
        assignments.append([rng.randrange(num_streams)])
    rng.shuffle(assignments)
    return assignments


def generate_multistream_dataset(output_dir, num_streams: int, total_size_mb: int, duplication_pct: float = 30, seed: int = 42):
    rng = random.Random(seed)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    total_bytes = total_size_mb * 1024 * 1024
    total_chunks = total_bytes // CHUNK_SIZE
    base_chunks, remainder = divmod(total_chunks, num_streams)
    chunks_per_stream = [base_chunks + (1 if fid < remainder else 0)
                         for fid in range(num_streams)]
    pool_size = total_chunks // 8
    pool = [rng.randbytes(CHUNK_SIZE) for _ in range(pool_size)]
    assignments = compute_popularity(pool_size, num_streams, rng)
    file_chunks = [[] for _ in range(num_streams)]
    for chunk_idx, target_files in enumerate(assignments):
        chunk_data = pool[chunk_idx]
        for fid in target_files:
            file_chunks[fid].append(chunk_data)
    intra_dup_ratio = duplication_pct / 100.0
    for fid in range(num_streams):
        existing = file_chunks[fid]
        needed = chunks_per_stream[fid] - len(existing)
        if needed <= 0:
            file_chunks[fid] = existing[:chunks_per_stream[fid]]
            continue
        local_pool = existing if existing else [rng.randbytes(CHUNK_SIZE)]
        fresh_count = int(needed * (1 - intra_dup_ratio))
        dup_count = needed - fresh_count
        fresh_chunks = [rng.randbytes(CHUNK_SIZE) for _ in range(fresh_count)]
        file_chunks[fid].extend(fresh_chunks)
        full_local_pool = file_chunks[fid]
        dup_chunks = [rng.choice(full_local_pool) for _ in range(dup_count)]
        file_chunks[fid].extend(dup_chunks)
    for fid in range(num_streams):
        filepath = output_dir / f"stream_{fid:04d}.dat"
        with open(filepath, 'wb') as f:
            for chunk in file_chunks[fid]:
                f.write(chunk)
        actual_mb = filepath.stat().st_size / (1024 * 1024)
        print(f"    {filepath.name}: {actual_mb:.1f} MB")


def concat_streams(streams_dir, num_streams: int, out_path) -> Path:
    """Concatenate stream files in rank order for the centralized engine."""
    streams_dir = Path(streams_dir)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    with open(temp_path, "wb") as out:
        for fid in range(num_streams):
            src = streams_dir / f"stream_{fid:04d}.dat"
            with open(src, "rb") as handle:
                shutil.copyfileobj(handle, out, 1024 * 1024)
    os.replace(temp_path, out_path)
    return out_path


def dataset_manifest(streams_dir, num_streams: int, total_size_mb: int,
                     duplication_pct: float, seed: int = 42) -> dict:
    streams_dir = Path(streams_dir)
    files = [streams_dir / f"stream_{fid:04d}.dat" for fid in range(num_streams)]
    if any(not path.exists() for path in files):
        raise FileNotFoundError(f"missing canonical stream files in {streams_dir}")
    total_bytes = sum(path.stat().st_size for path in files)
    return {
        "num_streams": num_streams,
        "total_size_mb": total_size_mb,
        "duplication_pct": duplication_pct,
        "seed": seed,
        "total_bytes": total_bytes,
        "actual_size_mb": round(total_bytes / (1024 * 1024), 3),
        "sha256": sha256_files(files),
        "files": [
            {"name": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path)}
            for path in files
        ],
    }


def ensure_canonical_dataset(cache_dir, num_streams: int, total_size_mb: int,
                             duplication_pct: float, seed: int = 42) -> dict:
    """Generate once per (size, dup, n) and reuse the same bytes for both engines."""
    cache_dir = Path(cache_dir)
    manifest_path = cache_dir / "manifest.json"
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
            files = manifest.get("files", [])
            valid = (
                manifest.get("num_streams") == num_streams
                and manifest.get("total_size_mb") == total_size_mb
                and float(manifest.get("duplication_pct", -1)) == float(duplication_pct)
                and manifest.get("seed") == seed
                and len(files) == num_streams
                and all((cache_dir / item["name"]).exists()
                        and (cache_dir / item["name"]).stat().st_size == item["bytes"]
                        for item in files)
            )
            if valid:
                return manifest
        except Exception:
            pass
        shutil.rmtree(cache_dir, ignore_errors=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    generate_multistream_dataset(cache_dir, num_streams, total_size_mb, duplication_pct, seed=seed)
    manifest = dataset_manifest(cache_dir, num_streams, total_size_mb, duplication_pct, seed)
    atomic_write_json(manifest_path, manifest)
    return manifest


def distribute_single_file(n: int, local_path: str, dest_path: str, node_names: list = None):
    if node_names is None:
        node_names = NODE_NAMES[:n]
    controller = NODE_NAMES[0]
    for node in node_names:
        if node == controller:
            Path(dest_path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local_path, dest_path)
            continue
        ensure_remote_dir(node, str(Path(dest_path).parent))
        if not scp_to_node(node, local_path, dest_path):
            raise RuntimeError(f"scp {local_path} → {node} failed")


def distribute_multistream(n: int, streams_dir: str, data_dir: str, node_names: list = None):
    if node_names is None:
        node_names = NODE_NAMES[:n]
    controller = NODE_NAMES[0]
    for rank, node in enumerate(node_names):
        src = f"{streams_dir}/stream_{rank:04d}.dat"
        dst = f"{data_dir}/partition_{rank}.dat"
        ensure_remote_dir(node, data_dir)
        if node == controller:
            shutil.copyfile(src, dst)
        else:
            if not scp_to_node(node, src, dst):
                raise RuntimeError(f"scp {src} → {node} failed")


def cleanup_multistream(n: int, data_dir: str, node_names: list = None, streams_dir: str = None):
    if node_names is None:
        node_names = NODE_NAMES[:n]
    for rank, node in enumerate(node_names):
        ssh_exec(node, f"rm -f {data_dir}/partition_{rank}.dat 2>/dev/null", timeout=30)
    if streams_dir:
        shutil.rmtree(streams_dir, ignore_errors=True)


def minio_upload_and_distribute(n: int, streams_dir: str, data_dir: str, node_names: list = None):
    """Upload stream files to MinIO, each node pulls its own partition."""
    if node_names is None:
        node_names = NODE_NAMES[:n]
    mc_bin = shutil.which("mc")
    if not mc_bin:
        raise RuntimeError("MinIO client 'mc' not found on the controller")
    try:
        subprocess.run(
            [mc_bin, "alias", "set", MINIO_ALIAS, MINIO_ENDPOINT, MINIO_USER, MINIO_PASS],
            capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        raise RuntimeError("MinIO alias setup timed out") from None
    for rank in range(n):
        src = f"{streams_dir}/stream_{rank:04d}.dat"
        dst = f"{MINIO_ALIAS}/{MINIO_BUCKET}/fair_n{n}_rank{rank}.dat"
        try:
            r = subprocess.run(
                [mc_bin, "cp", "--quiet", src, dst],
                capture_output=True, text=True, timeout=1800)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"MinIO upload rank {rank} timed out") from None
        if r.returncode != 0:
            raise RuntimeError(
                f"MinIO upload rank {rank} failed: {redact_secrets(r.stderr)}")
    for rank, node_name in enumerate(node_names):
        dst_file = f"{data_dir}/partition_{rank}.dat"
        ensure_remote_dir(node_name, data_dir)
        cmd = (
            f"mc alias set {MINIO_ALIAS} {MINIO_ENDPOINT} {MINIO_USER} {MINIO_PASS} 2>/dev/null && "
            f"mc cp --quiet {MINIO_ALIAS}/{MINIO_BUCKET}/fair_n{n}_rank{rank}.dat {dst_file} 2>/dev/null")
        _, err, rc = ssh_exec(node_name, cmd, timeout=1800)
        if rc != 0:
            raise RuntimeError(
                f"MinIO download {node_name} failed: {redact_secrets(err)}")
    for rank in range(n):
        ssh_exec(
            NODE_NAMES[0],
            f"timeout 60 mc rm {MINIO_ALIAS}/{MINIO_BUCKET}/fair_n{n}_rank{rank}.dat 2>/dev/null",
            timeout=90)


def cleanup_minio_multistream(n: int, data_dir: str, node_names: list = None, streams_dir: str = None):
    """Clean up partition files after MinIO-based distribution."""
    if node_names is None:
        node_names = NODE_NAMES[:n]
    for rank, node_name in enumerate(node_names):
        ssh_exec(node_name, f"rm -f {data_dir}/partition_{rank}.dat 2>/dev/null", timeout=30)
    if streams_dir:
        shutil.rmtree(streams_dir, ignore_errors=True)
