from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_runtime.adb import AdbDevice
from agent_runtime.tasks import TASKS, run_task


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("data/raw/fixed_task_runs.json"))
    parser.add_argument("--output-root", type=Path, default=Path("logs"))
    args = parser.parse_args()
    device = AdbDevice()
    results = {
        "started_at": utc_now(),
        "device": device.device_info(),
        "executor": {"name": "agent_runtime_adb", "version": "0.1.0"},
        "model": {"name": "none", "version": "deterministic-fixture"},
        "repetitions": args.repetitions,
        "runs": [],
    }
    task_names = ["calculator", "browser_search", "notes", "long_page", "dialog", "takeover", "failure_recovery", "stale_observation"]
    for repetition in range(1, args.repetitions + 1):
        for task_name in task_names:
            started = time.perf_counter()
            run_started_at = utc_now()
            result = run_task(task_name, args.output_root)
            results["runs"].append({
                "repetition": repetition,
                "task": task_name,
                "started_at": run_started_at,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                **result,
            })
            print(f"rep={repetition} task={task_name} success={result.get('success')} duration_ms={results['runs'][-1]['duration_ms']}")
    results["finished_at"] = utc_now()
    results["success_count"] = sum(1 for run in results["runs"] if run.get("success"))
    results["run_count"] = len(results["runs"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if results["success_count"] == results["run_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
