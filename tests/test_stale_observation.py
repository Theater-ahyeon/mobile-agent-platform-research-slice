from pathlib import Path

from agent_runtime.runtime import AgentRuntime


class FakeDevice:
    adb_path = "fake-adb"

    def device_info(self):
        return {"serial": "fake", "model": "fake", "release": "35", "sdk": "35"}


def test_old_observation_is_rejected(tmp_path: Path):
    runtime = AgentRuntime(tmp_path, device=FakeDevice())
    first = runtime.current_observation
    assert first is None
    runtime.current_observation = type("Observation", (), {"observation_id": "new"})()
    result = runtime.execute({"action_id": "a", "observation_id": "old", "type": "tap", "target": {}, "precondition": None, "postcondition": None, "risk_level": "low", "timeout": 1})
    assert result["execution_result"] == "stale_observation"


def test_invalid_action_is_rejected_before_device_call(tmp_path: Path):
    runtime = AgentRuntime(tmp_path, device=FakeDevice())
    result = runtime.execute({"action_id": "a", "observation_id": None, "type": "tap", "target": {}, "precondition": None, "postcondition": "bad", "risk_level": "low", "timeout": 1})
    assert result["execution_result"] == "invalid_action"


def test_stop_is_accepted_before_first_observation(tmp_path: Path):
    runtime = AgentRuntime(tmp_path, device=FakeDevice())
    result = runtime.execute({"action_id": "stop", "observation_id": None, "type": "stop", "target": {}, "precondition": None, "postcondition": None, "risk_level": "low", "timeout": 1})
    assert result["execution_result"] == "succeeded"
    assert runtime.policy.stop_requested
