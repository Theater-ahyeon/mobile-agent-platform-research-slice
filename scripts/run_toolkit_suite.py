from __future__ import annotations

import argparse
import json
import time
import time
from pathlib import Path

from agent_runtime.adb import AdbDevice
from agent_runtime.protocol import find_node, parse_hierarchy, Observation, stable_hash, utc_now
from agent_runtime.toolkit import write_report


def observe(device: AdbDevice, temp: Path) -> Observation:
    xml = temp / "screen.xml"
    png = temp / "screen.png"
    raw = device.dump_hierarchy(xml)
    device.screenshot(png)
    nodes = parse_hierarchy(raw)
    content_hash = stable_hash(raw.encode() + png.read_bytes())
    return Observation("toolkit", content_hash, 0, utc_now(), device.current_package(), device.current_activity(), str(xml), str(png), nodes, raw)


def check(observation: Observation, expected_id: str | None = None) -> dict[str, object]:
    ids = [node.resource_id for node in observation.nodes if node.resource_id]
    return {
        "package": observation.package,
        "node_count": len(observation.nodes),
        "expected_id_present": expected_id is None or any(node.resource_id == expected_id for node in observation.nodes),
        "has_text_labels": any(node.text for node in observation.nodes),
        "has_input": any("EditText" in node.class_name for node in observation.nodes),
        "has_scrollable": any(node.scrollable for node in observation.nodes),
        "duplicate_resource_ids": len(ids) - len(set(ids)),
    }


def tap_resource(device: AdbDevice, observation: Observation, resource_id: str) -> None:
    node = find_node(observation, {"resource_id": resource_id})
    if node is None:
        raise RuntimeError(f"missing resource id {resource_id}")
    device.tap(*node.center)
    device.wait(0.6)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports/toolkit-suite.json"))
    args = parser.parse_args()
    temp = Path("E:/AI/Temp/Tasks/mobile-agent-platform/toolkit-suite")
    temp.mkdir(parents=True, exist_ok=True)
    device = AdbDevice()
    started = time.perf_counter()
    device.launch_package("com.example.agentfixture")
    device.wait(0.7)
    checks: dict[str, dict[str, object]] = {}
    current = observe(device, temp)
    checks["home"] = check(current, "com.example.agentfixture:id/open_notes")
    first_action_started = time.perf_counter()
    tap_resource(device, current, "com.example.agentfixture:id/open_browser")
    first_action_ms = round((time.perf_counter() - first_action_started) * 1000, 2)
    current = observe(device, temp)
    checks["browser"] = check(current, "com.example.agentfixture:id/search_input")
    device.launch_package("com.example.agentfixture")
    device.wait(0.7)
    current = observe(device, temp)
    tap_resource(device, current, "com.example.agentfixture:id/open_notes")
    current = observe(device, temp)
    checks["notes"] = check(current, "com.example.agentfixture:id/note_text")
    device.launch_package("com.example.agentfixture")
    device.wait(0.7)
    current = observe(device, temp)
    tap_resource(device, current, "com.example.agentfixture:id/open_long_page")
    current = observe(device, temp)
    checks["long_page_before_scroll"] = check(current, "com.example.agentfixture:id/long_scroll")
    scrollable = next(node for node in current.nodes if node.scrollable)
    left, top, right, bottom = scrollable.bounds
    device.swipe((left + right) // 2, bottom - 200, (left + right) // 2, top + 200, 500)
    device.wait(0.6)
    current = observe(device, temp)
    checks["long_page_after_scroll"] = {**check(current, "com.example.agentfixture:id/long_scroll"), "target_phrase_present": any(node.text == "Target phrase: MA_TARGET_24" for node in current.nodes)}
    result = {"architecture": "C_toolkit_first", "timestamp": utc_now(), "first_effective_action_ms": first_action_ms, "task_duration_ms": round((time.perf_counter() - started) * 1000, 2), "checks": checks, "success": all(
        page["expected_id_present"] and page["has_text_labels"] and page["duplicate_resource_ids"] == 0
        for page in checks.values()
    ) and checks["browser"]["has_input"] and checks["notes"]["has_input"] and checks["long_page_after_scroll"]["has_scrollable"] and checks["long_page_after_scroll"]["target_phrase_present"]}
    write_report(args.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
