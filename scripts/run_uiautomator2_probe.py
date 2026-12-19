from __future__ import annotations

import json
import time
from pathlib import Path

import uiautomator2 as u2


def main() -> int:
    output = Path("data/raw/uiautomator2_probe.json")
    artifacts = Path("E:/AI/Temp/Tasks/mobile-agent-platform/uiautomator2")
    artifacts.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    device = u2.connect_usb("emulator-5554")
    device.app_stop("com.example.agentfixture")
    device.app_start("com.example.agentfixture")
    device.wait_activity("com.example.agentfixture.MainActivity", timeout=5)
    first_action_at = time.perf_counter()
    hierarchy = device.dump_hierarchy()
    screenshot = artifacts / "home.png"
    device.screenshot(str(screenshot))
    home_has_id = device(resourceId="com.example.agentfixture:id/open_notes").exists(timeout=2)
    device(resourceId="com.example.agentfixture:id/open_browser").click()
    browser_visible = device(text="Browser").exists(timeout=2)
    device(resourceId="com.example.agentfixture:id/search_input").click()
    device.send_keys("uiautomator2 probe")
    device(resourceId="com.example.agentfixture:id/search_button").click()
    search_verified = device(textContains="Search result for: uiautomator2 probe").exists(timeout=2)
    result = {
        "executor": "uiautomator2",
        "version": getattr(u2, "__version__", "unknown"),
        "device": device.info,
        "hierarchy_node_count_approx": hierarchy.count("<node "),
        "screenshot": str(screenshot),
        "home_resource_id_present": home_has_id,
        "browser_visible": browser_visible,
        "search_verified": search_verified,
        "first_effective_action_ms": round((first_action_at - started) * 1000, 2),
        "task_duration_ms": round((time.perf_counter() - started) * 1000, 2),
        "success": home_has_id and browser_visible and search_verified,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
