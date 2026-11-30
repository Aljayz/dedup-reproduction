import json
import platform
import subprocess
from pathlib import Path
from datetime import datetime, timezone

from lib.common import atomic_write_json


class ThesisLedger:
    def __init__(self):
        self.runs = []
        self.errors = []

    def add_run(self, entry: dict):
        self.runs.append(entry)

    def add_error(self, entry: dict):
        self.errors.append(entry)

    @staticmethod
    def detect_hardware():
        cpu = "Intel Core i7-10510U"
        try:
            r = subprocess.run(
                ["lscpu"], capture_output=True, text=True, timeout=5)
            for line in r.stdout.splitlines():
                if "Model name" in line:
                    cpu = line.split(":")[1].strip()
                    break
        except Exception:
            pass
        ram_gb = 0
        try:
            r = subprocess.run(
                ["free", "-g"], capture_output=True, text=True, timeout=5)
            for line in r.stdout.splitlines():
                if "Mem:" in line:
                    ram_gb = int(line.split()[1])
                    break
        except Exception:
            pass
        storage = ""
        try:
            r = subprocess.run(
                ["lsblk", "-d", "-o", "NAME,SIZE,MODEL", "-n"],
                capture_output=True, text=True, timeout=5)
            for line in r.stdout.splitlines():
                if "nvme" in line or "sda" in line:
                    parts = line.strip().split(maxsplit=2)
                    if len(parts) >= 2:
                        storage = f"{parts[0]} ({parts[1]})"
                        if len(parts) >= 3:
                            storage += f" {parts[2]}"
                    break
        except Exception:
            pass
        kernel = platform.release()
        return {
            "cpu": cpu,
            "ram_gb": ram_gb,
            "storage": storage,
            "kernel": kernel,
            "platform": platform.platform(),
        }

    def export(self, path: Path):
        hardware = self.detect_hardware()
        all_runs = sorted(self.runs, key=lambda x: (
            x.get("size_mb", 0), x.get("engine", ""),
            x.get("method", ""), x.get("test_type", ""),
            x.get("n", 0), x.get("k", 0),
            x.get("dup", ""), x.get("rep", 0)))
        ledger = {
            "metadata": {
                "generated": datetime.now(timezone.utc).isoformat(),
                "total_runs": len(all_runs),
                "total_errors": len(self.errors),
                "hardware": hardware,
            },
            "runs": all_runs,
        }
        if self.errors:
            ledger["errors"] = self.errors
        atomic_write_json(path, ledger)
        return len(all_runs)

    def validate(self, path: Path):
        if not path.exists():
            return {"status": "not_found", "path": str(path)}
        data = json.loads(path.read_text())
        total = len(data.get("runs", []))
        errors = data.get("metadata", {}).get("total_errors", 0)
        invalid = 0
        for run in data.get("runs", []):
            tp = run.get("result", {}).get("throughput_mbps")
            if tp is None or tp <= 0:
                invalid += 1
        return {
            "status": "ok",
            "total_runs": total,
            "errors": errors,
            "invalid_throughput": invalid,
            "path": str(path),
        }
