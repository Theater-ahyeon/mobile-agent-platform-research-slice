from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.adb import AdbDevice
from agent_runtime.toolkit import check_current_screen, write_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the agent-ready screen compatibility check")
    parser.add_argument("--output", type=Path, default=Path("reports/toolkit-check.json"))
    args = parser.parse_args()
    result = check_current_screen(AdbDevice())
    write_report(args.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if all(value is True or value == 0 for value in result["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
