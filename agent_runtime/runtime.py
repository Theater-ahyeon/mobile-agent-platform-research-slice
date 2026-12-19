from __future__ import annotations

import time
import uuid
import math
from pathlib import Path
from typing import Any

from .adb import AdbDevice
from .conditions import evaluate
from .protocol import Observation, find_node, parse_hierarchy, stable_hash, utc_now
from .security import SafetyPolicy
from .trace import TraceRecorder


class AgentRuntime:
    def __init__(self, output_root: Path, serial: str | None = None, run_name: str = "run", device: AdbDevice | None = None) -> None:
        self.device = device or AdbDevice(serial=serial)
        run_id = f"{run_name}-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{uuid.uuid4().hex[:8]}"
        self.recorder = TraceRecorder(output_root, run_id)
        self.policy = SafetyPolicy()
        self.current_observation: Observation | None = None
        self.sequence = 0
        self.run_id = run_id
        self.metadata = {
            "run_id": run_id,
            "device": self.device.device_info(),
            "adb_path": self.device.adb_path,
            "executor": {"name": "agent_runtime_adb", "version": "0.1.0"},
            "model": {"name": "none", "version": "deterministic-fixture"},
        }

    def observe(self, reason: str = "explicit") -> Observation:
        self.sequence += 1
        staging = self.recorder.root / "staging"
        xml_path = staging / f"observation-{self.sequence}.xml"
        png_path = staging / f"observation-{self.sequence}.png"
        raw_xml = self.device.dump_hierarchy(xml_path)
        self.device.screenshot(png_path)
        nodes = parse_hierarchy(raw_xml)
        content_hash = stable_hash(raw_xml.encode("utf-8") + png_path.read_bytes())
        observation_id = stable_hash(f"{self.run_id}:{self.sequence}:{content_hash}")[:24]
        observation = Observation(
            observation_id=observation_id,
            content_hash=content_hash,
            sequence=self.sequence,
            timestamp=utc_now(),
            package=self.device.current_package(),
            activity=self.device.current_activity(),
            hierarchy_path=str(xml_path),
            screenshot_path=str(png_path),
            nodes=nodes,
            raw_xml=raw_xml,
        )
        self.current_observation = observation
        self.recorder.observation(observation, xml_path, png_path)
        self.recorder.event("observation", {"observation_id": observation.observation_id, "sequence": observation.sequence, "reason": reason})
        return observation

    def execute(self, action: dict[str, Any], user_confirmed: bool = False) -> dict[str, Any]:
        started = time.perf_counter()
        if not isinstance(action, dict):
            action = {}
        action_id = str(action.get("action_id") or f"action-{uuid.uuid4().hex[:12]}")
        action = {**action, "action_id": action_id}
        before = self.current_observation
        result: dict[str, Any] = {
            "action_id": action_id,
            "observation_id": action.get("observation_id"),
            "action_type": action.get("type"),
            "target": action.get("target"),
            "precondition": action.get("precondition"),
            "postcondition": action.get("postcondition"),
            "risk_level": action.get("risk_level", "low"),
            "timeout": action.get("timeout", 30),
            "started_at": utc_now(),
            "execution_result": "not_started",
            "verification_result": "not_started",
        }
        validation_error = self._validate_action(action)
        if validation_error:
            result.update(execution_result="invalid_action", verification_result="not_run", error=validation_error)
            return self._finish(result, started)
        if before is None and action.get("type") not in {"observe", "stop"}:
            result.update(execution_result="no_observation", verification_result="unknown", error="Observe before acting")
            return self._finish(result, started)
        if action.get("type") not in {"observe", "stop"} and action.get("observation_id") != before.observation_id:
            result.update(execution_result="stale_observation", verification_result="not_run", error="Action observation_id does not match current observation")
            return self._finish(result, started)
        policy_action = dict(action)
        if before:
            policy_action["_current_package"] = before.package
        decision = self.policy.check(policy_action, user_confirmed=user_confirmed)
        if not decision.allowed:
            result.update(execution_result=decision.code, verification_result="not_run", error=decision.message)
            if decision.code == "user_takeover":
                result["requires_user"] = True
            return self._finish(result, started)
        precondition_result = evaluate(action.get("precondition"), before, None)
        result["precondition_result"] = precondition_result
        if precondition_result != "passed" and action.get("type") not in {"stop", "resume"}:
            result.update(execution_result="precondition_failed", verification_result="not_run")
            return self._finish(result, started)
        try:
            result["execution_detail"] = self._perform(action)
            result["execution_result"] = "succeeded"
        except Exception as exc:
            result.update(execution_result="failed", verification_result="unknown", error=f"{type(exc).__name__}: {exc}", requires_user=True)
            self.policy.pause_for_user()
            self.recorder.event("user_required", {"reason": result["error"], "action_id": action_id, "status": "waiting_for_user"})
            return self._finish(result, started)
        if time.perf_counter() - started > float(action["timeout"]):
            result.update(execution_result="timeout", verification_result="unknown", error="Action exceeded timeout", requires_user=True)
            self.policy.pause_for_user()
            self.recorder.event("user_required", {"reason": result["error"], "action_id": action_id, "status": "waiting_for_user"})
            return self._finish(result, started)
        after = self.current_observation
        result["after_observation_id"] = after.observation_id if after else None
        result["verification_result"] = evaluate(action.get("postcondition"), after, before)
        if result["verification_result"] == "unknown":
            self.policy.pause_for_user()
            result["execution_result"] = "unknown_requires_user"
            result["requires_user"] = True
            self.recorder.event("user_required", {"reason": "Postcondition could not be verified", "action_id": action_id, "status": "waiting_for_user"})
        return self._finish(result, started)

    def _validate_action(self, action: dict[str, Any]) -> str | None:
        required = {"action_id", "observation_id", "type", "target", "precondition", "postcondition", "risk_level", "timeout"}
        missing = sorted(required - action.keys())
        if missing:
            return f"Missing required action fields: {', '.join(missing)}"
        if not isinstance(action["action_id"], str) or not action["action_id"]:
            return "action_id must be a non-empty string"
        allowed_types = {"observe", "tap", "input_text", "scroll", "back", "open_app", "wait", "handoff", "resume", "stop"}
        if action["type"] not in allowed_types:
            return f"Unsupported action type: {action['type']}"
        if action["observation_id"] is not None and not isinstance(action["observation_id"], str):
            return "observation_id must be a string or null"
        if not isinstance(action["target"], dict):
            return "target must be an object"
        if action["precondition"] is not None and not isinstance(action["precondition"], dict):
            return "precondition must be an object or null"
        if action["postcondition"] is not None and not isinstance(action["postcondition"], dict):
            return "postcondition must be an object or null"
        if action["risk_level"] not in {"low", "medium", "high", "critical"}:
            return "risk_level must be low, medium, high, or critical"
        if isinstance(action["timeout"], bool) or not isinstance(action["timeout"], (int, float)) or not math.isfinite(float(action["timeout"])) or float(action["timeout"]) <= 0:
            return "timeout must be a positive finite number"
        if action["type"] not in {"observe", "stop"} and self.current_observation is not None and action["observation_id"] is None:
            return "observation_id is required after the first observation"
        return None

    def _perform(self, action: dict[str, Any]) -> dict[str, Any]:
        action_type = action.get("type")
        target = action.get("target") or {}
        if action_type == "observe":
            observation = self.observe("action")
            return {"observation_id": observation.observation_id}
        if action_type == "tap":
            node = self._target_node(target)
            self.device.tap(*node.center)
            self.device.wait(float(action.get("settle_seconds", 0.5)))
            self.observe("after_tap")
            return {"node_id": node.node_id, "center": list(node.center)}
        if action_type == "input_text":
            node = self._target_node(target)
            self.device.tap(*node.center)
            self.device.input_text(str(action.get("text", "")))
            self.device.wait(float(action.get("settle_seconds", 0.3)))
            self.observe("after_input_text")
            return {"node_id": node.node_id}
        if action_type == "scroll":
            node = self._target_node(target) if target else self._scrollable_node()
            left, top, right, bottom = node.bounds
            x = (left + right) // 2
            if str(action.get("direction", "down")) == "up":
                y1, y2 = top + 200, bottom - 200
            else:
                y1, y2 = bottom - 200, top + 200
            self.device.swipe(x, y1, x, y2, int(action.get("duration_ms", 500)))
            self.device.wait(float(action.get("settle_seconds", 0.5)))
            self.observe("after_scroll")
            return {"node_id": node.node_id, "direction": action.get("direction", "down")}
        if action_type == "back":
            self.device.back()
            self.device.wait(float(action.get("settle_seconds", 0.5)))
            self.observe("after_back")
            return {}
        if action_type == "open_app":
            package = str(target.get("package", ""))
            if not package:
                raise ValueError("open_app requires target.package")
            self.device.launch_package(package)
            self.device.wait(float(action.get("settle_seconds", 1.0)))
            self.observe("after_open_app")
            return {"package": package}
        if action_type == "wait":
            self.device.wait(float(action.get("seconds", 1)))
            self.observe("after_wait")
            return {"seconds": action.get("seconds", 1)}
        if action_type == "handoff":
            self.policy.pause_for_user()
            self.recorder.event("user_takeover_requested", {"reason": action.get("reason", "agent requested takeover")})
            self.observe("handoff")
            return {"paused": True}
        if action_type == "resume":
            self.policy.resume_after_user()
            self.observe("resume")
            return {"paused": False}
        if action_type == "stop":
            self.policy.stop()
            self.recorder.event("stop_requested", {"reason": action.get("reason", "user stop")})
            return {"stopped": True}
        raise ValueError(f"Unsupported action type: {action_type}")

    def manual_tap(self, target: dict[str, Any]) -> dict[str, Any]:
        if not self.policy.takeover_paused:
            raise RuntimeError("manual_tap requires an active user takeover")
        node = self._target_node(target)
        self.device.tap(*node.center)
        self.device.wait(0.5)
        observation = self.observe("after_user_tap")
        self.recorder.event("user_action", {"action_type": "tap", "node_id": node.node_id, "after_observation_id": observation.observation_id})
        return {"node_id": node.node_id, "after_observation_id": observation.observation_id}

    def request_user(self, reason: str) -> dict[str, Any]:
        self.policy.pause_for_user()
        value = {"reason": reason, "requested_at": utc_now(), "status": "waiting_for_user"}
        self.recorder.event("user_required", value)
        return value

    def _target_node(self, target: dict[str, Any]):
        if not self.current_observation:
            raise RuntimeError("No current observation")
        node = find_node(self.current_observation, target)
        if node is None:
            raise LookupError(f"Target not found in observation {self.current_observation.observation_id}: {target}")
        if not node.enabled:
            raise RuntimeError(f"Target is disabled: {target}")
        return node

    def _scrollable_node(self):
        if not self.current_observation:
            raise RuntimeError("No current observation")
        node = next((item for item in self.current_observation.nodes if item.scrollable), None)
        if node is None:
            raise LookupError("No scrollable node in current observation")
        return node

    def _finish(self, result: dict[str, Any], started: float) -> dict[str, Any]:
        result["finished_at"] = utc_now()
        result["duration_ms"] = round((time.perf_counter() - started) * 1000, 2)
        self.recorder.action(result)
        return result

    def finalize(self, result: dict[str, Any] | None = None) -> Path:
        return self.recorder.finalize(self.metadata, result)
