from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .protocol import stable_hash, utc_now


@dataclass(frozen=True)
class SkillManifest:
    skill_id: str
    name: str
    version: str
    description: str
    parameters: dict[str, Any]
    permissions: list[str]
    success_conditions: list[dict[str, Any]]
    failure_conditions: list[dict[str, Any]]
    takeover_conditions: list[dict[str, Any]]
    actions: list[dict[str, Any]]
    publisher: str
    created_at: str

    def canonical(self) -> bytes:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SkillSignature:
    """Local signing provider. A production community registry can replace this seam with Ed25519."""

    algorithm = "hmac-sha256-local-v1"

    @staticmethod
    def sign(manifest: SkillManifest, key: str) -> str:
        return hmac.new(key.encode("utf-8"), manifest.canonical(), hashlib.sha256).hexdigest()

    @staticmethod
    def verify(manifest: SkillManifest, signature: str, key: str) -> bool:
        expected = SkillSignature.sign(manifest, key)
        return hmac.compare_digest(expected, signature)


class SkillRegistry:
    def __init__(self, root: Path, signing_key: str | None = None) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.signing_key = signing_key or os.environ.get("AGENT_SKILL_SIGNING_KEY")

    def import_file(self, path: Path, verify: bool = True) -> dict[str, Any]:
        document = json.loads(path.read_text(encoding="utf-8"))
        manifest = self._manifest(document["manifest"])
        signature = str(document.get("signature", ""))
        if verify and not self.signing_key:
            raise RuntimeError("A signing key is required to verify a skill")
        if verify and (not signature or not SkillSignature.verify(manifest, signature, self.signing_key or "")):
            raise ValueError(f"Invalid skill signature for {manifest.skill_id}@{manifest.version}")
        destination = self.root / f"{manifest.skill_id}-{manifest.version}.json"
        destination.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return {"skill_id": manifest.skill_id, "version": manifest.version, "path": str(destination), "verified": bool(signature)}

    def sign_file(self, path: Path, publisher: str | None = None) -> Path:
        if not self.signing_key:
            raise RuntimeError("Set AGENT_SKILL_SIGNING_KEY before signing skills")
        document = json.loads(path.read_text(encoding="utf-8"))
        manifest = self._manifest(document["manifest"])
        if publisher and manifest.publisher != publisher:
            raise ValueError("Publisher does not match the manifest")
        document["signature_algorithm"] = SkillSignature.algorithm
        document["signature"] = SkillSignature.sign(manifest, self.signing_key)
        path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def list(self) -> list[dict[str, Any]]:
        result = []
        for path in sorted(self.root.glob("*.json")):
            try:
                document = json.loads(path.read_text(encoding="utf-8"))
                manifest = self._manifest(document["manifest"])
                signature = str(document.get("signature", ""))
                verified = bool(self.signing_key and signature and SkillSignature.verify(manifest, signature, self.signing_key))
                result.append({"skill_id": manifest.skill_id, "name": manifest.name, "version": manifest.version, "publisher": manifest.publisher, "verified": verified, "path": str(path)})
            except (OSError, ValueError, KeyError, json.JSONDecodeError):
                result.append({"path": str(path), "verified": False, "error": "invalid skill document"})
        return result

    @staticmethod
    def validate_manifest(document: dict[str, Any]) -> list[str]:
        errors = []
        required = {"skill_id", "name", "version", "description", "parameters", "permissions", "success_conditions", "failure_conditions", "takeover_conditions", "actions", "publisher", "created_at"}
        errors.extend(f"missing:{key}" for key in sorted(required - document.keys()))
        if "skill_id" in document and not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", str(document["skill_id"])):
            errors.append("skill_id must use lowercase letters, digits, dot, underscore or hyphen")
        if "version" in document and not re.fullmatch(r"\d+\.\d+\.\d+", str(document["version"])):
            errors.append("version must use semantic version form")
        if "permissions" in document and not isinstance(document["permissions"], list):
            errors.append("permissions must be an array")
        if "actions" in document and not isinstance(document["actions"], list):
            errors.append("actions must be an array")
        return errors

    @staticmethod
    def _manifest(document: dict[str, Any]) -> SkillManifest:
        errors = SkillRegistry.validate_manifest(document)
        if errors:
            raise ValueError("Invalid skill manifest: " + ", ".join(errors))
        return SkillManifest(**document)


def create_skill_document(manifest: SkillManifest, signing_key: str | None = None) -> dict[str, Any]:
    document: dict[str, Any] = {"manifest": manifest.to_dict(), "signature_algorithm": SkillSignature.algorithm}
    if signing_key:
        document["signature"] = SkillSignature.sign(manifest, signing_key)
    return document
