from termi_anime.transport.socket_bus import EventServer, send_event, socket_path


def test_socket_roundtrip(tmp_path, monkeypatch):
    # force socket into tmp
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("TERMI_ANIME_SCOPE", "test")
    srv = EventServer(scope="test")
    srv.start()
    try:
        ok = send_event({"event": "ok", "command": "ls"}, scope="test")
        assert ok is True
        ev = srv.recv()
        assert ev is not None
        assert ev["event"] == "ok"
        assert ev["command"] == "ls"
    finally:
        srv.close()


def test_udp_transport_needs_the_token(tmp_path, monkeypatch):
    """The Windows transport, exercised on every platform."""
    import json
    import socket
    import time

    from termi_anime.transport import socket_bus

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(socket_bus, "USE_UDP", True)
    with EventServer(scope="udp") as srv:
        port = srv.sock.getsockname()[1]
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(json.dumps({"event": "fake"}).encode(), ("127.0.0.1", port))
        time.sleep(0.05)
        assert srv.recv() is None
        assert send_event({"event": "ok"}, scope="udp")
        time.sleep(0.05)
        assert srv.recv() == {"event": "ok"}
    assert not send_event({"event": "ok"}, scope="udp")
