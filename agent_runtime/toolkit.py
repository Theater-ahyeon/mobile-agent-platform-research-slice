from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .adb import AdbDevice
from .protocol import parse_hierarchy


def check_current_screen(device: AdbDevice) -> dict[str, Any]:
    temp = Path("E:/AI/Temp/Tasks/mobile-agent-platform/toolkit")
    temp.mkdir(parents=True, exist_ok=True)
    xml_path = temp / "current.xml"
    raw = device.dump_hierarchy(xml_path)
    nodes = parse_hierarchy(raw)
    ids = [node.resource_id for node in nodes if node.resource_id]
    text_nodes = [node.text for node in nodes if node.text]
    checks = {
        "has_accessibility_nodes": bool(nodes),
        "has_resource_ids": bool(ids),
        "has_text_labels": bool(text_nodes),
        "has_input": any("EditText" in node.class_name for node in nodes),
        "has_scrollable": any(node.scrollable for node in nodes),
        "duplicate_resource_ids": len(ids) - len(set(ids)),
    }
    return {"timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "device": device.device_info(), "package": device.current_package(), "node_count": len(nodes), "checks": checks, "resource_ids": ids, "texts": text_nodes}


def write_report(output: Path, result: dict[str, Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
