from pathlib import Path

from agent_runtime.kernel import AgentKernel, ModelRouter, StaticPlanModel
from agent_runtime.runtime import AgentRuntime


class FakeDevice:
    adb_path = "fake-adb"

    def device_info(self):
        return {"serial": "fake", "model": "fake", "release": "35", "sdk": "35"}

    def dump_hierarchy(self, destination):
        xml = '<hierarchy><node index="0" text="Home" class="android.widget.FrameLayout" package="pkg" enabled="true" bounds="[0,0][100,100]" /></hierarchy>'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(xml, encoding="utf-8")
        return xml

    def screenshot(self, destination):
        destination.write_bytes(b"fake-png")

    def current_package(self):
        return "pkg"

    def current_activity(self):
        return "pkg/Main"


def test_model_router_and_empty_kernel_plan(tmp_path: Path):
    runtime = AgentRuntime(tmp_path, device=FakeDevice())
    router = ModelRouter()
    router.register(StaticPlanModel())
    result = AgentKernel(runtime, router).run("do nothing")
    assert result.status == "completed"
    assert result.model == "static-plan"
