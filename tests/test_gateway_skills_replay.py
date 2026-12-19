import json
import io
import contextlib
from pathlib import Path

from agent_runtime.replay import render_html, replay_trace, summarize_trace
from agent_runtime.skills import SkillManifest, SkillRegistry, SkillSignature, create_skill_document
from agent_runtime.gateway import mcp_loop


def manifest() -> SkillManifest:
    return SkillManifest(
        skill_id="test-skill",
        name="Test Skill",
        version="1.0.0",
        description="test",
        parameters={},
        permissions=["ui.read"],
        success_conditions=[],
        failure_conditions=[],
        takeover_conditions=[],
        actions=[],
        publisher="test",
        created_at="2026-01-01T00:00:00Z",
    )


def test_skill_signature_round_trip(tmp_path: Path):
    value = manifest()
    document = create_skill_document(value, "secret")
    path = tmp_path / "skill.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    registry = SkillRegistry(tmp_path / "installed", signing_key="secret")
    result = registry.import_file(path)
    assert result["verified"]
    assert SkillSignature.verify(value, document["signature"], "secret")


def test_replay_summary_and_html(tmp_path: Path):
    trace = {"metadata": {"run_id": "run-1"}, "observations": [{"observation_id": "o1"}], "actions": [{"action_id": "a1", "action_type": "tap", "observation_id": "o1", "execution_result": "succeeded", "verification_result": "passed", "duration_ms": 1}], "result": {"success": True}}
    path = tmp_path / "trace.json"
    path.write_text(json.dumps(trace), encoding="utf-8")
    summary = summarize_trace(trace)
    assert summary["verification_passes"] == 1
    assert replay_trace(path)["summary"]["run_id"] == "run-1"
    assert "Mobile Agent Workbench" in render_html(trace)


def test_mcp_tools_list_protocol(monkeypatch):
    class DummyState:
        pass

    monkeypatch.setattr("sys.stdin", io.StringIO('{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'))
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        mcp_loop(DummyState())
    response = json.loads(output.getvalue())
    assert response["result"]["tools"][0]["name"] == "mobile_observe"
