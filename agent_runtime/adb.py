from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Sequence


class AdbError(RuntimeError):
    def __init__(self, message: str, command: Sequence[str], stdout: str = "", stderr: str = "") -> None:
        super().__init__(message)
        self.command = list(command)
        self.stdout = stdout
        self.stderr = stderr


def resolve_adb() -> str:
    configured = os.environ.get("AGENT_ADB_PATH")
    if configured and Path(configured).exists():
        return configured
    sdk_root = os.environ.get("ANDROID_SDK_ROOT") or os.environ.get("ANDROID_HOME")
    candidates = []
    if sdk_root:
        candidates.extend([Path(sdk_root) / "platform-tools" / "adb.exe", Path(sdk_root) / "platform-tools" / "adb"])
    candidates.extend([Path("adb.exe"), Path("adb")])
    for candidate in candidates:
        if candidate.is_absolute() and candidate.exists():
            return str(candidate)
        if not candidate.is_absolute():
            try:
                result = subprocess.run([str(candidate), "version"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    return str(candidate)
            except OSError:
                pass
    raise FileNotFoundError("adb was not found. Set ANDROID_SDK_ROOT or AGENT_ADB_PATH.")


class AdbDevice:
    def __init__(self, serial: str | None = None, adb_path: str | None = None) -> None:
        self.adb_path = adb_path or resolve_adb()
        self.serial: str | None = serial
        self.serial = serial or self._first_device()

    def _first_device(self) -> str:
        result = self._run(["devices"], check=True)
        for line in result.stdout.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                return parts[0]
        raise RuntimeError("No online Android device. Run adb devices and connect an emulator or phone.")

    def _run(self, args: Sequence[str], check: bool = True, timeout: float = 30) -> subprocess.CompletedProcess[str]:
        command = [self.adb_path]
        if self.serial:
            command.extend(["-s", self.serial])
        command.extend(args)
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        if check and result.returncode != 0:
            raise AdbError(f"adb command failed with exit {result.returncode}", command, result.stdout, result.stderr)
        return result

    def shell(self, *args: str, timeout: float = 30) -> str:
        return self._run(["shell", *args], timeout=timeout).stdout.strip()

    def current_package(self) -> str:
        output = self.shell("dumpsys", "window")
        patterns = [r"mCurrentFocus=Window\{[^ ]+ u\d+ ([^/}]+)", r"mFocusedApp=ActivityRecord\{[^ ]+ u\d+ ([^/}]+)"]
        for pattern in patterns:
            match = re.search(pattern, output)
            if match:
                return match.group(1)
        return "unknown"

    def current_activity(self) -> str:
        output = self.shell("dumpsys", "window")
        match = re.search(r"mCurrentFocus=Window\{[^ ]+ u\d+ ([^/]+/[^}]+)", output)
        return match.group(1) if match else "unknown"

    def dump_hierarchy(self, destination: Path) -> str:
        remote = "/sdcard/agent_runtime_window.xml"
        self.shell("uiautomator", "dump", remote, timeout=45)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._run(["pull", remote, str(destination)], timeout=45)
        return destination.read_text(encoding="utf-8")

    def screenshot(self, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        command = [self.adb_path]
        if self.serial:
            command.extend(["-s", self.serial])
        command.extend(["exec-out", "screencap", "-p"])
        with destination.open("wb") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.PIPE, timeout=45)
        if result.returncode != 0:
            raise AdbError("screencap failed", command, stderr=result.stderr.decode(errors="replace"))

    def tap(self, x: int, y: int) -> str:
        return self.shell("input", "tap", str(x), str(y))

    def input_text(self, value: str) -> str:
        encoded = value.replace("%", "%25").replace(" ", "%s").replace("&", "%26")
        return self.shell("input", "text", encoded)

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 500) -> str:
        return self.shell("input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms))

    def back(self) -> str:
        return self.shell("input", "keyevent", "KEYCODE_BACK")

    def launch_package(self, package: str) -> str:
        self._run(["shell", "am", "force-stop", package])
        return self.shell("monkey", "-p", package, "1")

    def wait(self, seconds: float) -> None:
        time.sleep(max(0.0, min(seconds, 60.0)))

    def device_info(self) -> dict[str, str]:
        result: dict[str, str] = {"serial": self.serial}
        for output_key, property_key in {
            "model": "ro.product.model",
            "manufacturer": "ro.product.manufacturer",
            "release": "ro.build.version.release",
            "sdk": "ro.build.version.sdk",
            "abi": "ro.product.cpu.abi",
        }.items():
            result[output_key] = self.shell("getprop", property_key)
        return result
