from __future__ import annotations

import difflib
import html
import json
from pathlib import Path
from typing import Any


def load_trace(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize_trace(trace: dict[str, Any]) -> dict[str, Any]:
    actions = trace.get("actions", [])
    observations = trace.get("observations", [])
    return {
        "run_id": trace.get("metadata", {}).get("run_id"),
        "device": trace.get("metadata", {}).get("device", {}),
        "observation_count": len(observations),
        "action_count": len(actions),
        "execution_successes": sum(item.get("execution_result") == "succeeded" for item in actions),
        "verification_passes": sum(item.get("verification_result") == "passed" for item in actions),
        "unknown_results": sum(item.get("verification_result") == "unknown" for item in actions),
        "stale_actions": sum(item.get("execution_result") == "stale_observation" for item in actions),
        "requires_user": sum(item.get("requires_user") is True for item in actions),
        "result": trace.get("result"),
    }


def replay_trace(path: Path, expected_path: Path | None = None) -> dict[str, Any]:
    trace = load_trace(path)
    result: dict[str, Any] = {"mode": "dry-run", "source": str(path), "summary": summarize_trace(trace), "steps": []}
    for index, action in enumerate(trace.get("actions", []), start=1):
        result["steps"].append({
            "step": index,
            "action_id": action.get("action_id"),
            "type": action.get("action_type"),
            "observation_id": action.get("observation_id"),
            "execution_result": action.get("execution_result"),
            "verification_result": action.get("verification_result"),
            "requires_user": action.get("requires_user", False),
        })
    if expected_path:
        expected = load_trace(expected_path)
        actual_ids = [item.get("observation_id") for item in trace.get("observations", [])]
        expected_ids = [item.get("observation_id") for item in expected.get("observations", [])]
        result["observation_diff"] = {
            "same": actual_ids == expected_ids,
            "actual_only": [item for item in actual_ids if item not in expected_ids],
            "expected_only": [item for item in expected_ids if item not in actual_ids],
        }
    return result


def render_html(trace: dict[str, Any], title: str = "Mobile Agent Workbench") -> str:
    summary = summarize_trace(trace)
    rows = []
    for action in trace.get("actions", []):
        rows.append("<tr>" + "".join(f"<td>{html.escape(str(value))}</td>" for value in [action.get("action_id"), action.get("action_type"), action.get("observation_id"), action.get("execution_result"), action.get("verification_result"), action.get("duration_ms")]) + "</tr>")
    payload = html.escape(json.dumps(trace, ensure_ascii=False, indent=2))
    return f"""<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\"><title>{html.escape(title)}</title><style>body{{font-family:Inter,Arial,sans-serif;background:#10151c;color:#e9eef5;margin:0;padding:24px}}main{{max-width:1400px;margin:auto}}section,table{{background:#18222e;border:1px solid #2c3c4f;border-radius:12px;padding:16px;margin:16px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}.metric{{background:#202d3b;padding:12px;border-radius:8px}}.value{{font-size:24px;font-weight:700}}table{{border-collapse:separate;border-spacing:0;width:100%;padding:0;overflow:hidden}}th,td{{padding:10px;border-bottom:1px solid #2c3c4f;text-align:left;font-size:13px}}th{{color:#8fb4d8}}pre{{white-space:pre-wrap;max-height:500px;overflow:auto}}</style></head><body><main><h1>{html.escape(title)}</h1><section class=\"grid\">{''.join(f'<div class=\"metric\"><div>{html.escape(str(key))}</div><div class=\"value\">{html.escape(str(value))}</div></div>' for key,value in summary.items() if key not in {'device','result'})}</section><section><h2>Actions</h2><table><thead><tr><th>action_id</th><th>type</th><th>observation_id</th><th>execution</th><th>verification</th><th>duration_ms</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section><section><h2>Trace JSON</h2><details><summary>Open raw trace</summary><pre>{payload}</pre></details></section></main></body></html>"""
