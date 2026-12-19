from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.kernel import AgentKernel, ModelRouter, StaticPlanModel
from agent_runtime.runtime import AgentRuntime


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a model-routed verified plan")
    parser.add_argument("goal")
    parser.add_argument("plan", type=Path, help="JSON array of observation-bound action templates")
    parser.add_argument("--model", default="static-plan")
    parser.add_argument("--output-root", type=Path, default=Path("logs"))
    args = parser.parse_args()
    runtime = AgentRuntime(args.output_root, run_name="kernel")
    router = ModelRouter()
    router.register(StaticPlanModel(name=args.model, actions=json.loads(args.plan.read_text(encoding="utf-8"))))
    result = AgentKernel(runtime, router).run(args.goal, args.model)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
