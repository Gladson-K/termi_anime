from __future__ import annotations

import json
import os
import socket
from pathlib import Path
from typing import Any

from ..core.state import STATE_DIR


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
    data = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        s.setblocking(False)
        s.sendto(data, str(path))
        return True
    except Exception:
        return False
    finally:
        try:
            s.close()
        except Exception:
            pass


class EventServer:
    def __init__(self, scope: str | None = None):
        self.scope = scope
        self.path = socket_path(scope)
        self.sock: socket.socket | None = None

    def __enter__(self) -> "EventServer":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                self.path.unlink()
            except Exception:
                pass
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.bind(str(self.path))
        try:
            os.chmod(self.path, 0o600)
        except Exception:
            pass
        s.setblocking(False)
        self.sock = s

    def recv(self) -> dict[str, Any] | None:
        if not self.sock:
            return None
        try:
            data, _ = self.sock.recvfrom(65536)
        except BlockingIOError:
            return None
        except Exception:
            return None
        try:
            return json.loads(data.decode("utf-8").strip())
        except Exception:
            return None

    def close(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        try:
            if self.path.exists():
                self.path.unlink()
        except Exception:
            pass
