from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .protocol import Observation, utc_now


class TraceRecorder:
    def __init__(self, root: Path, run_id: str) -> None:
        self.root = root / run_id
        self.root.mkdir(parents=True, exist_ok=True)
        self.events_path = self.root / "events.jsonl"
        self.observations_path = self.root / "observations.jsonl"
        self.actions: list[dict[str, Any]] = []
        self.observations: list[dict[str, Any]] = []

    def event(self, event_type: str, payload: dict[str, Any]) -> None:
        value = {"timestamp": utc_now(), "event_type": event_type, **payload}
        with self.events_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(value, ensure_ascii=False) + "\n")

    def observation(self, observation: Observation, source_xml: Path, source_png: Path) -> None:
        xml_path = self.root / f"{observation.observation_id}.xml"
        png_path = self.root / f"{observation.observation_id}.png"
        shutil.copyfile(source_xml, xml_path)
        shutil.copyfile(source_png, png_path)
        value = observation.to_dict()
        value["hierarchy_path"] = str(xml_path)
        value["screenshot_path"] = str(png_path)
        self.observations.append(value)
        with self.observations_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(value, ensure_ascii=False) + "\n")

    def action(self, value: dict[str, Any]) -> None:
        self.actions.append(value)
        self.event("action", value)

    def finalize(self, metadata: dict[str, Any], result: dict[str, Any] | None = None) -> Path:
        trace = {"metadata": metadata, "observations": self.observations, "actions": self.actions, "result": result}
        path = self.root / "trace.json"
        path.write_text(json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path
