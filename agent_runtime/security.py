from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PolicyDecision:
    allowed: bool
    code: str
    message: str


@dataclass
class SafetyPolicy:
    blocked_packages: set[str] = field(default_factory=set)
    confirmation_required_risks: set[str] = field(default_factory=lambda: {"high", "critical"})
    blocked_actions: set[str] = field(default_factory=lambda: {"install_app", "send_sms", "make_call", "purchase", "delete_data"})
    stop_requested: bool = False
    takeover_paused: bool = False

    def check(self, action: dict[str, Any], user_confirmed: bool = False) -> PolicyDecision:
        action_type = str(action.get("type", ""))
        target = action.get("target") or {}
        risk = action.get("risk_level")
        if risk not in {"low", "medium", "high", "critical"}:
            return PolicyDecision(False, "invalid_risk_level", "risk_level must be low, medium, high, or critical")
        if action_type == "stop":
            return PolicyDecision(True, "allowed", "Stop is always accepted by local policy")
        if self.stop_requested:
            return PolicyDecision(False, "stopped", "The local stop flag is set")
        if action_type == "resume":
            if self.takeover_paused and not user_confirmed:
                return PolicyDecision(False, "confirmation_required", "Resume requires explicit user confirmation")
            return PolicyDecision(True, "allowed", "User explicitly confirmed resume")
        if self.takeover_paused and action_type not in {"observe"}:
            return PolicyDecision(False, "user_takeover", "Execution is paused for user takeover")
        if action_type in self.blocked_actions:
            return PolicyDecision(False, "blocked_action", f"Action type is blocked by local policy: {action_type}")
        packages = []
        if isinstance(target, dict) and target.get("package"):
            packages.append(str(target["package"]))
        if action.get("_current_package"):
            packages.append(str(action["_current_package"]))
        blocked = next((package for package in packages if package in self.blocked_packages), None)
        if blocked:
            return PolicyDecision(False, "blocked_package", f"Package is blocked by local policy: {blocked}")
        risk = str(risk).lower()
        if risk in self.confirmation_required_risks and not user_confirmed:
            return PolicyDecision(False, "confirmation_required", f"Risk level {risk} requires explicit user confirmation")
        return PolicyDecision(True, "allowed", "Local policy allowed the action")

    def stop(self) -> None:
        self.stop_requested = True

    def clear_stop(self) -> None:
        self.stop_requested = False

    def pause_for_user(self) -> None:
        self.takeover_paused = True

    def resume_after_user(self) -> None:
        self.takeover_paused = False
