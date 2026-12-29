"""Local event feed from shell hooks to a running GUI.

Unix uses a datagram socket file. Windows Python has no AF_UNIX datagrams, so
there it is UDP bound to 127.0.0.1, with the port and a random token stored in
the user's state directory (events without the token are ignored).
"""
from __future__ import annotations

import json
import os
import secrets
import socket
from pathlib import Path
from typing import Any

from ..core.state import STATE_DIR

USE_UDP = os.name == "nt" or not hasattr(socket, "AF_UNIX")


def socket_path(scope: str | None = None) -> Path:
    uid = os.getuid() if hasattr(os, "getuid") else "user"
    scope = (scope or os.environ.get("TERMI_ANIME_SCOPE") or "default").replace("/", "_")
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    base = Path(runtime) if runtime and Path(runtime).exists() else STATE_DIR
    base.mkdir(parents=True, exist_ok=True)
    return base / f"termi-anime-{uid}-{scope}.sock"


def send_event(payload: dict[str, Any], scope: str | None = None) -> bool:
    path = socket_path(scope)
    if not path.exists():
        return False
    try:
        if USE_UDP:
            info = json.loads(path.read_text(encoding="utf-8"))
            address: Any = ("127.0.0.1", int(info["port"]))
            payload = {**payload, "token": info["token"]}
            family = socket.AF_INET
        else:
            address = str(path)
            family = socket.AF_UNIX
        data = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        with socket.socket(family, socket.SOCK_DGRAM) as s:
            s.setblocking(False)
            s.sendto(data, address)
        return True
    except Exception:
        return False


class EventServer:
    def __init__(self, scope: str | None = None):
        self.scope = scope
        self.path = socket_path(scope)
        self.sock: socket.socket | None = None
        self.token = ""

    def __enter__(self) -> "EventServer":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.unlink(missing_ok=True)
        if USE_UDP:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.bind(("127.0.0.1", 0))
            self.token = secrets.token_hex(16)
            self.path.write_text(json.dumps({"port": s.getsockname()[1], "token": self.token}), encoding="utf-8")
        else:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            s.bind(str(self.path))
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
        s.setblocking(False)
        self.sock = s

    def recv(self) -> dict[str, Any] | None:
        if not self.sock:
            return None
        try:
            data, _ = self.sock.recvfrom(65536)
            event = json.loads(data.decode("utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(event, dict):
            return None
        token = event.pop("token", "")
        if USE_UDP and not secrets.compare_digest(str(token), self.token):
            return None
        return event

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None
            try:
                self.path.unlink(missing_ok=True)
            except OSError:
                pass
