from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import uuid


def main() -> int:
    key = base64.b64encode(uuid.uuid4().bytes).decode()
    sock = socket.create_connection(("127.0.0.1", 8787), timeout=5)
    sock.sendall(("GET /ws HTTP/1.1\r\nHost: 127.0.0.1:8787\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: " + key + "\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    header = b""
    while b"\r\n\r\n" not in header:
        header += sock.recv(1024)
    assert b"101 Switching Protocols" in header
    payload = json.dumps({"id": 1, "method": "observe"}).encode()
    sock.sendall(bytes([0x81, len(payload) | 0x80]) + b"1234" + bytes(value ^ ord("1234"[index % 4]) for index, value in enumerate(payload)))
    first, second = sock.recv(2)
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", sock.recv(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", sock.recv(8))[0]
    body = sock.recv(length).decode()
    print(body)
    sock.close()
    return 0 if "observation_id" in body else 1


if __name__ == "__main__":
    raise SystemExit(main())
