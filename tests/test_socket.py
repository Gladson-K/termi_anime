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
