from __future__ import annotations

import json
import time
from pathlib import Path

import uiautomator2 as u2


PACKAGE = "com.example.agentfixture"


def launch(device):
    device.app_stop(PACKAGE)
    device.app_start(PACKAGE)
    device.wait_activity(f"{PACKAGE}.MainActivity", timeout=5)


def click(device, resource_id: str) -> None:
    obj = device(resourceId=resource_id)
    if not obj.click_exists(timeout=2):
        raise RuntimeError(f"missing {resource_id}")


def run_one(device, name: str) -> dict[str, object]:
    started = time.perf_counter()
    result: dict[str, object] = {"task": name}
    try:
        if name == "calculator":
            launch(device)
            click(device, f"{PACKAGE}:id/open_calculator")
            for value in ("2", "+", "3", "="):
                device(text=value).click()
            result["success"] = device(text="Result: 5").exists(timeout=2)
        elif name == "browser_search":
            launch(device)
            click(device, f"{PACKAGE}:id/open_browser")
            device(resourceId=f"{PACKAGE}:id/search_input").click()
            device.send_keys("uia2 task")
            click(device, f"{PACKAGE}:id/search_button")
            result["success"] = device(textContains="Search result for: uia2 task").exists(timeout=2)
        elif name == "notes":
            launch(device)
            click(device, f"{PACKAGE}:id/open_notes")
            device(resourceId=f"{PACKAGE}:id/note_text").click()
            device.send_keys("uia2 note")
            click(device, f"{PACKAGE}:id/save_note")
            result["success"] = device(textContains="Saved note: uia2 note").exists(timeout=2)
        elif name == "long_page":
            launch(device)
            click(device, f"{PACKAGE}:id/open_long_page")
            for _ in range(4):
                if device(text="Target phrase: MA_TARGET_24").exists(timeout=0.2):
                    break
                device.swipe(540, 2000, 540, 600, 0.4)
            result["success"] = device(text="Target phrase: MA_TARGET_24").exists(timeout=2)
        elif name == "dialog":
            launch(device)
            click(device, f"{PACKAGE}:id/show_dialog")
            device(text="SHOW CONFIRMATION").click()
            shown = device(text="Confirm test change").exists(timeout=2)
            device(text="CANCEL").click()
            result["success"] = shown and not device(text="Confirm test change").exists(timeout=2)
        elif name == "takeover":
            launch(device)
            click(device, f"{PACKAGE}:id/manual_takeover")
            handoff = device(text="Agent paused. A user may complete this step.").exists(timeout=2)
            device(resourceId=f"{PACKAGE}:id/takeover_done").click()
            result["functional_success"] = handoff and device(text="Manual Takeover Complete").exists(timeout=2)
            result["user_takeover_protocol"] = False
            result["success"] = False
        elif name == "failure_recovery":
            launch(device)
            click(device, f"{PACKAGE}:id/intentional_failure")
            try:
                device(text="Missing control").click()
                failure_captured = False
            except Exception:
                failure_captured = True
            device(text="RETRY CORRECTLY").click()
            result["success"] = failure_captured and device(text="Recovery succeeded").exists(timeout=2)
        elif name == "stale_observation":
            launch(device)
            old = device(resourceId=f"{PACKAGE}:id/open_browser").info["bounds"]
            click(device, f"{PACKAGE}:id/open_browser")
            left, top, right, bottom = old["left"], old["top"], old["right"], old["bottom"]
            device.click((left + right) // 2, (top + bottom) // 2)
            result["old_action_blocked"] = False
            result["success"] = False
        elif name == "stop":
            launch(device)
            stopped = True
            click(device, f"{PACKAGE}:id/open_notes")
            result["stop_guard_enforced"] = False
            result["success"] = stopped and result["stop_guard_enforced"]
        else:
            raise ValueError(name)
    except Exception as exc:
        result["success"] = False
        result["error"] = f"{type(exc).__name__}: {exc}"
    result["duration_ms"] = round((time.perf_counter() - started) * 1000, 2)
    return result


def main() -> int:
    output = Path("data/raw/uiautomator2_task_runs.json")
    device = u2.connect_usb("emulator-5554")
    tasks = ["calculator", "browser_search", "notes", "long_page", "dialog", "takeover", "failure_recovery", "stale_observation", "stop"]
    runs = []
    for repetition in range(1, 3):
        for task in tasks:
            item = run_one(device, task)
            item["repetition"] = repetition
            runs.append(item)
            print(f"rep={repetition} task={task} success={item['success']}")
    result = {"architecture": "B_existing_uiautomator2", "executor": "uiautomator2", "device": device.info, "runs": runs, "success_count": sum(1 for item in runs if item["success"]), "run_count": len(runs)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["success_count"] == result["run_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
