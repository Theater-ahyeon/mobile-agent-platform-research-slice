from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.adb import AdbDevice
from agent_runtime.toolkit import check_current_screen


def markdown(result: dict) -> str:
    lines = ["# Agent-Ready Android Toolkit Report", "", f"- Timestamp: {result.get('timestamp')}", f"- Package: {result.get('package')}", f"- Node count: {result.get('node_count')}", "", "| Check | Result |", "| --- | --- |"]
    lines.extend(f"| {key} | {value} |" for key, value in result["checks"].items())
    lines.extend(["", "## Resource IDs", "", *[f"- {value}" for value in result.get("resource_ids", [])]])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", type=Path, default=Path("reports/toolkit-report.md"))
    parser.add_argument("--json", type=Path, default=Path("reports/toolkit-report.json"))
    args = parser.parse_args()
    result = check_current_screen(AdbDevice())
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.markdown.write_text(markdown(result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
