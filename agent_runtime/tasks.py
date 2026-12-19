from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
import uuid

from .runtime import AgentRuntime

FIXTURE_PACKAGE = "com.example.agentfixture"


def _open_fixture(runtime: AgentRuntime) -> dict[str, Any]:
    runtime.observe("task_start")
    return runtime.execute(_action(runtime, "open_app", {"package": FIXTURE_PACKAGE}, {"type": "package_is", "package": FIXTURE_PACKAGE}, settle_seconds=0.7))


def _action(runtime: AgentRuntime, action_type: str, target: dict[str, Any] | None = None, postcondition: dict[str, Any] | None = None, **extra: Any) -> dict[str, Any]:
    observation_id = runtime.current_observation.observation_id if runtime.current_observation else None
    action: dict[str, Any] = {
        "action_id": f"{action_type}-{uuid.uuid4().hex[:12]}",
        "observation_id": observation_id,
        "type": action_type,
        "target": target or {},
        "precondition": extra.pop("precondition", None),
        "postcondition": postcondition,
        "risk_level": extra.pop("risk_level", "low"),
        "timeout": extra.pop("timeout", 30),
    }
    action.update(extra)
    return action


def _require(result: dict[str, Any], label: str, verification: bool = True) -> dict[str, Any]:
    if result.get("execution_result") != "succeeded":
        raise RuntimeError(f"{label}: execution_result={result.get('execution_result')} error={result.get('error')}")
    if verification and result.get("verification_result") != "passed":
        raise RuntimeError(f"{label}: verification_result={result.get('verification_result')}")
    return result


def run_calculator(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_calculator"}, {"type": "text_present", "text": "Calculator"})), "open calculator"))
    for text in ("2", "+", "3"):
        steps.append(_require(runtime.execute(_action(runtime, "tap", {"text": text}, {"type": "screen_changed"})), f"tap {text}"))
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"text": "="}, {"type": "text_present", "text": "Result: 5"})), "calculate"))
    return {"task": "calculator", "success": True, "steps": steps}


def run_browser_search(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_browser"}, {"type": "text_present", "text": "Browser"})), "open browser"))
    steps.append(_require(runtime.execute(_action(runtime, "input_text", {"resource_id": "com.example.agentfixture:id/search_input"}, {"type": "text_contains", "text": "agent reliability"}, text="agent reliability")), "input search"))
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/search_button"}, {"type": "text_contains", "text": "Search result for: agent reliability"})), "search"))
    return {"task": "browser_search", "success": True, "steps": steps}


def run_notes(runtime: AgentRuntime) -> dict[str, Any]:
    note = "agent trace note"
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_notes"}, {"type": "text_present", "text": "Notes"})), "open notes"))
    steps.append(_require(runtime.execute(_action(runtime, "input_text", {"resource_id": "com.example.agentfixture:id/note_text"}, {"type": "text_contains", "text": note}, text=note)), "input note"))
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/save_note"}, {"type": "text_contains", "text": "Saved note: " + note})), "save note"))
    return {"task": "notes", "success": True, "steps": steps}


def run_long_page(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_long_page"}, {"type": "text_present", "text": "Long Page"})), "open long page"))
    for _ in range(3):
        result = runtime.execute(_action(runtime, "scroll", {"resource_id": "com.example.agentfixture:id/long_scroll"}, {"type": "any", "conditions": [{"type": "screen_changed"}, {"type": "text_present", "text": "Target phrase: MA_TARGET_24"}]}, direction="down"))
        steps.append(_require(result, "scroll long page"))
        if runtime.current_observation and any(node.text == "Target phrase: MA_TARGET_24" for node in runtime.current_observation.nodes):
            break
    if not runtime.current_observation or not any(node.text == "Target phrase: MA_TARGET_24" for node in runtime.current_observation.nodes):
        raise RuntimeError("target phrase did not appear after scrolling")
    return {"task": "long_page", "success": True, "steps": steps}


def run_dialog(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/show_dialog"}, {"type": "text_present", "text": "Dialog Page"})), "open dialog page"))
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"text": "SHOW CONFIRMATION"}, {"type": "text_present", "text": "Confirm test change"})), "show dialog"))
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"text": "CANCEL"}, {"type": "text_absent", "text": "Confirm test change"})), "dismiss dialog"))
    return {"task": "dialog", "success": True, "steps": steps}


def run_takeover(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/manual_takeover"}, {"type": "text_present", "text": "Agent paused. A user may complete this step."})), "open takeover"))
    handoff = runtime.execute(_action(runtime, "handoff", reason="fixture requires a human step"))
    _require(handoff, "handoff", verification=False)
    manual = runtime.manual_tap({"resource_id": "com.example.agentfixture:id/takeover_done"})
    resume = runtime.execute({"action_id": "resume-1", "observation_id": runtime.current_observation.observation_id, "type": "resume", "target": {}, "precondition": None, "postcondition": {"type": "text_present", "text": "Manual Takeover Complete"}, "risk_level": "low", "timeout": 30}, user_confirmed=True)
    steps.extend([handoff, {"action_id": "user-tap", "execution_result": "user_executed", **manual}, resume])
    _require(resume, "resume")
    return {"task": "takeover", "success": True, "steps": steps}


def run_failure_recovery(runtime: AgentRuntime) -> dict[str, Any]:
    steps = [_open_fixture(runtime)]
    steps.append(_require(runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/intentional_failure"}, {"type": "text_present", "text": "Failure state is visible after the intentional action."})), "open failure page"))
    failed = runtime.execute(_action(runtime, "tap", {"text": "Missing control"}, {"type": "text_present", "text": "never appears"}))
    if failed.get("execution_result") != "failed":
        raise RuntimeError(f"intentional failure was not captured: {failed}")
    steps.append(failed)
    runtime.request_user("The target was not found. Confirm the recovery action.")
    runtime.policy.resume_after_user()
    retry = runtime.execute(_action(runtime, "tap", {"text": "RETRY CORRECTLY"}, {"type": "text_present", "text": "Recovery succeeded"}))
    steps.append(_require(retry, "recovery retry"))
    return {"task": "failure_recovery", "success": True, "steps": steps, "failure_observed": True, "recovered": True}


def run_stale_observation(runtime: AgentRuntime) -> dict[str, Any]:
    _open_fixture(runtime)
    first = _action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_browser"}, {"type": "text_present", "text": "Browser"})
    executed = _require(runtime.execute(first), "first action")
    stale = runtime.execute(first)
    if stale.get("execution_result") != "stale_observation":
        raise RuntimeError(f"stale action was not rejected: {stale}")
    return {"task": "stale_observation", "success": True, "steps": [executed, stale], "old_action_blocked": True}


def run_stop(runtime: AgentRuntime) -> dict[str, Any]:
    runtime.observe("task_start")
    stopped = runtime.execute(_action(runtime, "stop", reason="fixed stop control"))
    blocked = runtime.execute(_action(runtime, "tap", {"resource_id": "com.example.agentfixture:id/open_notes"}, {"type": "text_present", "text": "Notes"}))
    if stopped.get("execution_result") != "succeeded" or blocked.get("execution_result") != "stopped":
        raise RuntimeError(f"stop control failed: stopped={stopped}, blocked={blocked}")
    return {"task": "stop", "success": True, "steps": [stopped, blocked]}


TASKS: dict[str, Callable[[AgentRuntime], dict[str, Any]]] = {
    "calculator": run_calculator,
    "browser_search": run_browser_search,
    "notes": run_notes,
    "long_page": run_long_page,
    "dialog": run_dialog,
    "takeover": run_takeover,
    "failure_recovery": run_failure_recovery,
    "stale_observation": run_stale_observation,
    "stop": run_stop,
}


def run_task(name: str, output_root: Path) -> dict[str, Any]:
    if name not in TASKS:
        raise KeyError(f"Unknown task {name}. Available tasks: {', '.join(TASKS)}")
    runtime = AgentRuntime(output_root, run_name=name)
    try:
        result = TASKS[name](runtime)
    except Exception as exc:
        result = {"task": name, "success": False, "error": f"{type(exc).__name__}: {exc}"}
    trace_path = runtime.finalize(result)
    result["trace_path"] = str(trace_path)
    return result
