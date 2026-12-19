from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
import xml.etree.ElementTree as ET


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def stable_hash(value: str | bytes) -> str:
    data = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Node:
    node_id: str
    index: str
    text: str
    resource_id: str
    class_name: str
    package: str
    content_desc: str
    clickable: bool
    enabled: bool
    scrollable: bool
    bounds: tuple[int, int, int, int]

    @property
    def center(self) -> tuple[int, int]:
        left, top, right, bottom = self.bounds
        return ((left + right) // 2, (top + bottom) // 2)

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["bounds"] = list(self.bounds)
        value["center"] = list(self.center)
        return value


@dataclass(frozen=True)
class Observation:
    observation_id: str
    content_hash: str
    sequence: int
    timestamp: str
    package: str
    activity: str
    hierarchy_path: str
    screenshot_path: str
    nodes: tuple[Node, ...]
    raw_xml: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "observation_id": self.observation_id,
            "content_hash": self.content_hash,
            "sequence": self.sequence,
            "timestamp": self.timestamp,
            "package": self.package,
            "activity": self.activity,
            "hierarchy_path": self.hierarchy_path,
            "screenshot_path": self.screenshot_path,
            "nodes": [node.to_dict() for node in self.nodes],
        }


def _bool(value: str) -> bool:
    return value.lower() == "true"


def _bounds(value: str) -> tuple[int, int, int, int]:
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", value)
    if not match:
        return (0, 0, 0, 0)
    return tuple(int(item) for item in match.groups())  # type: ignore[return-value]


def parse_hierarchy(raw_xml: str) -> tuple[Node, ...]:
    root = ET.fromstring(raw_xml)
    result: list[Node] = []

    def visit(element: ET.Element, path: str) -> None:
        attrs = element.attrib
        bounds = _bounds(attrs.get("bounds", ""))
        identity = "|".join(
            [
                path,
                attrs.get("text", ""),
                attrs.get("resource-id", ""),
                attrs.get("class", ""),
                attrs.get("content-desc", ""),
                attrs.get("bounds", ""),
            ]
        )
        result.append(
            Node(
                node_id=stable_hash(identity)[:20],
                index=path,
                text=attrs.get("text", ""),
                resource_id=attrs.get("resource-id", ""),
                class_name=attrs.get("class", ""),
                package=attrs.get("package", ""),
                content_desc=attrs.get("content-desc", ""),
                clickable=_bool(attrs.get("clickable", "false")),
                enabled=_bool(attrs.get("enabled", "false")),
                scrollable=_bool(attrs.get("scrollable", "false")),
                bounds=bounds,
            )
        )
        for child_index, child in enumerate(element):
            visit(child, f"{path}.{child_index}")

    visit(root, "0")
    return tuple(result)


def find_node(observation: Observation, target: dict[str, Any]) -> Optional[Node]:
    if not isinstance(target, dict):
        return None
    if target.get("node_id"):
        return next((node for node in observation.nodes if node.node_id == target["node_id"]), None)
    fields = [(key, value) for key, value in target.items() if key in {"text", "resource_id", "content_desc", "class_name"} and isinstance(value, str) and value]
    if fields:
        for node in observation.nodes:
            if all(getattr(node, key) == value for key, value in fields):
                return node
    if isinstance(target.get("text_contains"), str) and target["text_contains"]:
        needle = str(target["text_contains"])
        return next((node for node in observation.nodes if needle in node.text), None)
    if isinstance(target.get("text_regex"), str) and target["text_regex"]:
        pattern = re.compile(str(target["text_regex"]))
        return next((node for node in observation.nodes if pattern.search(node.text)), None)
    return None


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
