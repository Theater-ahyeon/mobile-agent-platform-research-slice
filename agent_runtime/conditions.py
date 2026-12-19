from __future__ import annotations

from typing import Any

from .protocol import Observation, find_node


def evaluate(condition: dict[str, Any] | None, observation: Observation | None, previous: Observation | None = None) -> str:
    try:
        return _evaluate(condition, observation, previous)
    except Exception:
        return "unknown"


def _evaluate(condition: dict[str, Any] | None, observation: Observation | None, previous: Observation | None = None) -> str:
    if condition is None:
        return "passed"
    if not isinstance(condition, dict):
        return "unknown"
    if observation is None:
        return "unknown"
    kind = condition.get("type")
    if kind == "all":
        conditions = condition.get("conditions")
        if not isinstance(conditions, list) or not conditions:
            return "unknown"
        values = [evaluate(item, observation, previous) for item in conditions]
        return _combine_all(values)
    if kind == "any":
        conditions = condition.get("conditions")
        if not isinstance(conditions, list) or not conditions:
            return "unknown"
        values = [evaluate(item, observation, previous) for item in conditions]
        return _combine_any(values)
    if kind == "text_present":
        text = condition.get("text")
        return "unknown" if not isinstance(text, str) or not text else ("passed" if find_node(observation, {"text": text}) else "failed")
    if kind == "text_contains":
        text = condition.get("text")
        return "unknown" if not isinstance(text, str) or not text else ("passed" if find_node(observation, {"text_contains": text}) else "failed")
    if kind == "text_absent":
        text = condition.get("text")
        return "unknown" if not isinstance(text, str) or not text else ("failed" if find_node(observation, {"text": text}) else "passed")
    if kind == "resource_id_present":
        resource_id = condition.get("resource_id")
        return "unknown" if not isinstance(resource_id, str) or not resource_id else ("passed" if find_node(observation, {"resource_id": resource_id}) else "failed")
    if kind == "package_is":
        package = condition.get("package")
        return "unknown" if not isinstance(package, str) or not package else ("passed" if observation.package == package else "failed")
    if kind == "screen_changed":
        if not previous:
            return "unknown"
        return "passed" if observation.content_hash != previous.content_hash else "failed"
    return "unknown"


def _combine_all(values: list[str]) -> str:
    if "failed" in values:
        return "failed"
    if "unknown" in values:
        return "unknown"
    return "passed"


def _combine_any(values: list[str]) -> str:
    if "passed" in values:
        return "passed"
    if "unknown" in values:
        return "unknown"
    return "failed"
