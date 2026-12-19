from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.replay import load_trace, render_html, replay_trace


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay and inspect a mobile agent trace")
    parser.add_argument("trace", type=Path)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--expected", type=Path)
    args = parser.parse_args()
    trace = load_trace(args.trace)
    result = replay_trace(args.trace, args.expected)
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render_html(trace), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
