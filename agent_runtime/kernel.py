from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from .protocol import utc_now
from .runtime import AgentRuntime


class PlanningModel(Protocol):
    name: str

    def plan(self, goal: str, observation: dict[str, Any]) -> list[dict[str, Any]]:
        ...


@dataclass
class ModelRouter:
    providers: dict[str, PlanningModel] = field(default_factory=dict)
    default_provider: str | None = None

    def register(self, provider: PlanningModel) -> None:
        self.providers[provider.name] = provider
        if self.default_provider is None:
            self.default_provider = provider.name

    def choose(self, requested: str | None = None) -> PlanningModel:
        name = requested or self.default_provider
        if not name or name not in self.providers:
            raise LookupError("No planning model is registered")
        return self.providers[name]


@dataclass
class KernelResult:
    goal: str
    model: str
    started_at: str
    finished_at: str
    actions: list[dict[str, Any]]
    status: str

    def to_dict(self) -> dict[str, Any]:
        return {"goal": self.goal, "model": self.model, "started_at": self.started_at, "finished_at": self.finished_at, "actions": self.actions, "status": self.status}


class AgentKernel:
    def __init__(self, runtime: AgentRuntime, router: ModelRouter) -> None:
        self.runtime = runtime
        self.router = router

    def run(self, goal: str, model: str | None = None, max_steps: int = 20) -> KernelResult:
        started = utc_now()
        observation = self.runtime.observe("kernel_start")
        provider = self.router.choose(model)
        proposed = provider.plan(goal, observation.to_dict())
        actions: list[dict[str, Any]] = []
        status = "completed"
        for action in proposed[:max_steps]:
            action = {**action, "observation_id": self.runtime.current_observation.observation_id}
            result = self.runtime.execute(action)
            actions.append(result)
            if result.get("verification_result") == "unknown" or result.get("requires_user"):
                status = "waiting_for_user"
                break
            if result.get("execution_result") != "succeeded":
                status = "failed"
                break
        else:
            if len(proposed) > max_steps:
                status = "step_limit"
        return KernelResult(goal, provider.name, started, utc_now(), actions, status)


@dataclass
class StaticPlanModel:
    name: str = "static-plan"
    actions: list[dict[str, Any]] = field(default_factory=list)

    def plan(self, goal: str, observation: dict[str, Any]) -> list[dict[str, Any]]:
        return list(self.actions)
