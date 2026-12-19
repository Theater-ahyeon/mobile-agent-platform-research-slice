from __future__ import annotations

import argparse
import base64
import hashlib
import http.server
import json
import socket
import socketserver
import struct
import sys
import threading
from pathlib import Path
from typing import Any

from .replay import render_html, summarize_trace
from .kernel import AgentKernel, ModelRouter, StaticPlanModel
from .runtime import AgentRuntime
from .skills import SkillRegistry


class GatewayState:
    def __init__(self, runtime: AgentRuntime, skill_root: Path | None = None) -> None:
        self.runtime = runtime
        self.lock = threading.RLock()
        self.skill_registry = SkillRegistry(skill_root or Path("skills"))

    def run_plan(self, goal: str, actions: list[dict[str, Any]], model: str = "gateway-static-plan") -> dict[str, Any]:
        router = ModelRouter()
        router.register(StaticPlanModel(name=model, actions=actions))
        return AgentKernel(self.runtime, router).run(goal, model=model).to_dict()

    def observe(self) -> dict[str, Any]:
        with self.lock:
            return self.runtime.observe("gateway").to_dict()

    def execute(self, action: dict[str, Any], confirmed: bool = False) -> dict[str, Any]:
        with self.lock:
            return self.runtime.execute(action, user_confirmed=confirmed)

    def status(self) -> dict[str, Any]:
        current = self.runtime.current_observation
        return {"run_id": self.runtime.run_id, "observation_id": current.observation_id if current else None, "package": current.package if current else None, "paused": self.runtime.policy.takeover_paused, "stopped": self.runtime.policy.stop_requested}


class GatewayHandler(http.server.BaseHTTPRequestHandler):
    state: GatewayState

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _json(self, status: int, value: Any) -> None:
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self) -> None:
        if self.path == "/health":
            self._json(200, {"ok": True, "status": self.state.status()})
        elif self.path == "/v1/status":
            self._json(200, self.state.status())
        elif self.path == "/v1/observe":
            self._json(200, self.state.observe())
        elif self.path == "/v1/skills":
            self._json(200, {"skills": self.state.skill_registry.list()})
        elif self.path == "/v1/workbench":
            trace_path = self.state.runtime.finalize({"status": self.state.status()})
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            payload = render_html(trace).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif self.path == "/ws":
            self._websocket()
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        try:
            body = self._body()
            if self.path == "/v1/actions":
                self._json(200, self.state.execute(body.get("action", body), bool(body.get("confirmed", False))))
            elif self.path == "/v1/stop":
                action = {"action_id": "gateway-stop", "observation_id": None, "type": "stop", "target": {}, "precondition": None, "postcondition": None, "risk_level": "low", "timeout": 30}
                self._json(200, self.state.execute(action))
            elif self.path == "/v1/resume":
                current = self.state.runtime.current_observation
                action = {"action_id": "gateway-resume", "observation_id": current.observation_id if current else None, "type": "resume", "target": {}, "precondition": None, "postcondition": body.get("postcondition"), "risk_level": body.get("risk_level", "low"), "timeout": body.get("timeout", 30)}
                self._json(200, self.state.execute(action, bool(body.get("confirmed", False))))
            elif self.path == "/v1/skills/import":
                path = Path(body["path"])
                self._json(200, self.state.skill_registry.import_file(path, verify=bool(body.get("verify", True))))
            elif self.path == "/v1/kernel/run":
                self._json(200, self.state.run_plan(str(body.get("goal", "")), list(body.get("actions", [])), str(body.get("model", "gateway-static-plan"))))
            else:
                self._json(404, {"error": "not_found"})
        except Exception as exc:
            self._json(400, {"error": type(exc).__name__, "message": str(exc)})

    def _websocket(self) -> None:
        if self.headers.get("Upgrade", "").lower() != "websocket":
            self._json(400, {"error": "websocket_upgrade_required"})
            return
        key = self.headers.get("Sec-WebSocket-Key", "")
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        while True:
            message = _read_ws(self.connection)
            if message is None:
                break
            try:
                request = json.loads(message)
                if request.get("method") == "observe":
                    response = {"id": request.get("id"), "result": self.state.observe()}
                elif request.get("method") == "act":
                    response = {"id": request.get("id"), "result": self.state.execute(request.get("params", {}).get("action", {}), bool(request.get("params", {}).get("confirmed", False)))}
                else:
                    response = {"id": request.get("id"), "error": {"code": "method_not_found"}}
                _write_ws(self.connection, json.dumps(response, ensure_ascii=False))
            except Exception as exc:
                _write_ws(self.connection, json.dumps({"error": {"code": type(exc).__name__, "message": str(exc)}}))


def _read_ws(sock: socket.socket) -> str | None:
    header = sock.recv(2)
    if len(header) < 2:
        return None
    first, second = header
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", sock.recv(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", sock.recv(8))[0]
    mask = sock.recv(4) if second & 0x80 else b""
    payload = bytearray(sock.recv(length))
    if mask:
        for index in range(len(payload)):
            payload[index] ^= mask[index % 4]
    if first & 0x0F == 8:
        return None
    return payload.decode("utf-8")


def _write_ws(sock: socket.socket, text: str) -> None:
    payload = text.encode("utf-8")
    length = len(payload)
    if length < 126:
        header = bytes([0x81, length])
    elif length < 65536:
        header = bytes([0x81, 126]) + struct.pack("!H", length)
    else:
        header = bytes([0x81, 127]) + struct.pack("!Q", length)
    sock.sendall(header + payload)


class ThreadingGatewayServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def serve(state: GatewayState, host: str = "127.0.0.1", port: int = 8787) -> None:
    GatewayHandler.state = state
    server = ThreadingGatewayServer((host, port), GatewayHandler)
    print(f"gateway listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def mcp_loop(state: GatewayState) -> None:
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method")
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "mobile-agent-platform", "version": "1.0.0"}}
            elif method == "tools/list":
                result = {"tools": [{"name": "mobile_observe", "description": "Capture the current Android observation", "inputSchema": {"type": "object"}}, {"name": "mobile_act", "description": "Execute a verified observation-bound action", "inputSchema": {"type": "object", "required": ["action"]}}, {"name": "mobile_stop", "description": "Stop local execution", "inputSchema": {"type": "object"}}]}
            elif method == "tools/call":
                name = request.get("params", {}).get("name")
                arguments = request.get("params", {}).get("arguments", {})
                if name == "mobile_observe":
                    value = state.observe()
                elif name == "mobile_act":
                    value = state.execute(arguments["action"], bool(arguments.get("confirmed", False)))
                elif name == "mobile_stop":
                    value = state.execute({"action_id": "mcp-stop", "observation_id": None, "type": "stop", "target": {}, "precondition": None, "postcondition": None, "risk_level": "low", "timeout": 30})
                else:
                    raise ValueError(f"unknown tool {name}")
                result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}], "structuredContent": value}
            else:
                result = {}
            print(json.dumps({"jsonrpc": "2.0", "id": request.get("id"), "result": result}, ensure_ascii=False), flush=True)
        except Exception as exc:
            print(json.dumps({"jsonrpc": "2.0", "id": request.get("id") if isinstance(request, dict) else None, "error": {"code": -32000, "message": str(exc)}}, ensure_ascii=False), flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Mobile Agent Gateway")
    sub = parser.add_subparsers(dest="command", required=True)
    serve_parser = sub.add_parser("serve")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8787)
    serve_parser.add_argument("--output-root", type=Path, default=Path("logs"))
    mcp_parser = sub.add_parser("mcp")
    mcp_parser.add_argument("--output-root", type=Path, default=Path("logs"))
    cli = sub.add_parser("cli")
    cli.add_argument("operation", choices=["observe", "stop"])
    cli.add_argument("--output-root", type=Path, default=Path("logs"))
    args = parser.parse_args()
    runtime = AgentRuntime(args.output_root, run_name="gateway")
    state = GatewayState(runtime)
    if args.command == "serve":
        serve(state, args.host, args.port)
    elif args.command == "mcp":
        mcp_loop(state)
    elif args.operation == "observe":
        print(json.dumps(state.observe(), ensure_ascii=False, indent=2))
    else:
        action = {"action_id": "cli-stop", "observation_id": None, "type": "stop", "target": {}, "precondition": None, "postcondition": None, "risk_level": "low", "timeout": 30}
        print(json.dumps(state.execute(action), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
