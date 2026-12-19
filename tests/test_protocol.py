from agent_runtime.conditions import evaluate
from agent_runtime.protocol import Observation, find_node, parse_hierarchy


XML = """<hierarchy><node index="0" text="Root" resource-id="pkg:id/root" class="android.widget.FrameLayout" package="pkg" clickable="false" enabled="true" scrollable="false" bounds="[0,0][100,100]"><node index="0" text="Save" resource-id="pkg:id/save" class="android.widget.Button" package="pkg" clickable="true" enabled="true" scrollable="false" bounds="[0,0][100,50]" /></node></hierarchy>"""


def observation(content_hash: str = "hash") -> Observation:
    return Observation("obs", content_hash, 1, "2026-01-01T00:00:00Z", "pkg", "pkg/Main", "x.xml", "x.png", parse_hierarchy(XML), XML)


def test_parse_and_find_node():
    current = observation()
    node = find_node(current, {"resource_id": "pkg:id/save"})
    assert node is not None
    assert node.center == (50, 25)


def test_postcondition_uses_content_change():
    assert evaluate({"type": "screen_changed"}, observation("after"), observation("before")) == "passed"
    assert evaluate({"type": "screen_changed"}, observation("same"), observation("same")) == "failed"


def test_unknown_condition_is_explicit():
    assert evaluate({"type": "future_condition"}, observation(), None) == "unknown"
    assert evaluate({"type": "text_present"}, observation(), None) == "unknown"
    assert evaluate({"type": "all", "conditions": []}, observation(), None) == "unknown"
