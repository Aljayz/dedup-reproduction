import json
import math
from collections import defaultdict
from pathlib import Path


def _stats(values):
    sorted_v = sorted(values)
    n = len(sorted_v)
    avg = sum(sorted_v) / n
    median = sorted_v[n // 2] if n % 2 else (sorted_v[n // 2 - 1] + sorted_v[n // 2]) / 2
    variance = sum((v - avg) ** 2 for v in sorted_v) / n
    return {
        "count": n,
        "avg": round(avg, 2),
        "min": round(min(sorted_v), 2),
        "max": round(max(sorted_v), 2),
        "median": round(median, 2),
        "stddev": round(math.sqrt(variance), 2),
    }


class BenchmarkReport:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)

    def scan_results(self):
        runs = []
        for res_path in self.output_dir.rglob("result.json"):
            meta_path = res_path.parent / "metadata.json"
            try:
                result = json.loads(res_path.read_text())
            except (json.JSONDecodeError, OSError):
                continue
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
            run = self._normalize(result, meta)
            if run is not None:
                runs.append(run)
        return runs

    def _normalize(self, result, meta):
        try:
            tp = float(result.get("throughput_mbps", 0) or 0)
            if tp <= 0:
                return None
        except (ValueError, TypeError):
            return None
        return {
            "engine": meta.get("engine") or meta.get("engine_version", ""),
            "method": meta.get("method", ""),
            "test_type": meta.get("test_type") or meta.get("test", ""),
            "n": meta.get("n", 0),
            "k": meta.get("k", 0),
            "dup": meta.get("dup") or meta.get("duplication_level", ""),
            "rep": meta.get("rep", 0),
            "size_mb": meta.get("size_mb") or meta.get("dataset_size_mb", 0),
            "actual_size_mb": meta.get("actual_size_mb", meta.get("size_mb") or meta.get("dataset_size_mb", 0)),
            "throughput_mbps": tp,
            "total_seconds": float(result.get("total_seconds", 0) or 0),
            "dedup_ratio": float(result.get("dedup_ratio", 0) or 0),
            "read_seconds": float(result.get("read_seconds", 0) or 0),
            "hash_seconds": float(result.get("hash_seconds", 0) or 0),
            "dht_seconds": float(result.get("dht_seconds", 0) or 0),
            "comm_seconds": float(result.get("comm_seconds", 0) or 0),
            "total_wall_seconds": float(meta.get("total_wall_seconds", 0) or 0),
        }

    def aggregate_by(self, mode="engine_method_type"):
        runs = self.scan_results()
        groups = defaultdict(list)
        for r in runs:
            if mode == "engine_method_type":
                key = (r["engine"], r["method"], r["test_type"])
            elif mode == "engine_method_type_n_k":
                key = (r["engine"], r["method"], r["test_type"], r["n"], r["k"])
            elif mode == "engine_method_n":
                key = (r["engine"], r["method"], r["n"])
            else:
                key = (r["engine"], r["method"], r["test_type"])
            groups[key].append(r["throughput_mbps"])
        return {k: _stats(v) for k, v in sorted(groups.items())}

    def diff(self):
        runs = self.scan_results()
        groups = defaultdict(lambda: {"v2.3.0": [], "v4.1.0": []})
        for r in runs:
            key = (r["method"], r["test_type"], r["n"], r["k"])
            eng = r["engine"]
            if eng in ("v2.3.0", "v4.1.0"):
                groups[key][eng].append(r["throughput_mbps"])
        diffs = []
        for key, data in sorted(groups.items()):
            if not data["v2.3.0"] or not data["v4.1.0"]:
                continue
            v23 = sum(data["v2.3.0"]) / len(data["v2.3.0"])
            v41 = sum(data["v4.1.0"]) / len(data["v4.1.0"])
            delta = ((v41 - v23) / v23) * 100
            diffs.append({
                "method": key[0],
                "test_type": key[1],
                "n": key[2],
                "k": key[3],
                "v23_avg": round(v23, 2),
                "v41_avg": round(v41, 2),
                "v23_count": len(data["v2.3.0"]),
                "v41_count": len(data["v4.1.0"]),
                "delta_pct": round(delta, 1),
                "faster": "v4.1.0" if delta > 0 else "v2.3.0",
            })
        return diffs

    def timing_breakdown(self, engine=None, method=None, test_type=None):
        runs = self.scan_results()
        filtered = runs
        if engine:
            filtered = [r for r in filtered if r["engine"] == engine]
        if method:
            filtered = [r for r in filtered if r["method"] == method]
        if test_type:
            filtered = [r for r in filtered if r["test_type"] == test_type]
        if not filtered:
            return {}
        n = len(filtered)
        totals = {
            "read": sum(r["read_seconds"] for r in filtered),
            "hash": sum(r["hash_seconds"] for r in filtered),
            "dht": sum(r["dht_seconds"] for r in filtered),
            "comm": sum(r["comm_seconds"] for r in filtered),
        }
        total = sum(totals.values())
        if total == 0:
            return {k: {"avg": 0, "pct": 0} for k in totals}
        return {
            phase: {
                "avg": round(v / n, 4),
                "pct": round((v / total) * 100, 1),
            }
            for phase, v in totals.items()
        }

    def dedup_analysis(self):
        runs = self.scan_results()
        groups = defaultdict(list)
        for r in runs:
            key = (r["engine"], r["dup"])
            groups[key].append(r["dedup_ratio"])
        return {
            k: {
                "avg": round(sum(v) / len(v), 2),
                "count": len(v),
            }
            for k, v in sorted(groups.items())
        }

    def overview(self):
        runs = self.scan_results()
        if not runs:
            return {}
        engines = sorted(set(r["engine"] for r in runs if r["engine"]))
        methods = sorted(set(r["method"] for r in runs if r["method"]))
        test_types = sorted(set(r["test_type"] for r in runs if r["test_type"]))
        n_vals = sorted(set(r["n"] for r in runs))
        k_vals = sorted(set(r["k"] for r in runs))
        sizes = sorted(set(r["size_mb"] for r in runs))
        wall_times = [r["total_wall_seconds"] for r in runs if r["total_wall_seconds"] > 0]
        total_wall = sum(wall_times)
        return {
            "total_runs": len(runs),
            "engines": engines,
            "methods": methods,
            "test_types": test_types,
            "n_values": n_vals,
            "k_values": k_vals,
            "dataset_sizes": sizes,
            "total_wall_hours": round(total_wall / 3600, 2),
        }

    def top_runs(self, limit=5):
        runs = self.scan_results()
        sorted_runs = sorted(runs, key=lambda r: r["throughput_mbps"], reverse=True)
        return [
            {
                "engine": r["engine"],
                "method": r["method"],
                "test_type": r["test_type"],
                "n": r["n"],
                "k": r["k"],
                "dup": r["dup"],
                "size_mb": r["size_mb"],
                "throughput_mbps": r["throughput_mbps"],
            }
            for r in sorted_runs[:limit]
        ]
