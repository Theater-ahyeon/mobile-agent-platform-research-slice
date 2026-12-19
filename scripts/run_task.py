from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.tasks import TASKS, run_task


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one deterministic Android agent fixture task")
    parser.add_argument("task", choices=sorted(TASKS))
    parser.add_argument("--output-root", default="logs", type=Path)
    args = parser.parse_args()
    result = run_task(args.task, args.output_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    raise SystemExit(main())
