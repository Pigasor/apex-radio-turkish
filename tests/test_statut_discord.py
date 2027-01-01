"""Statut Discord (discordrpc) : messages du canal local, contenu du statut, et un faux Discord sur une prise Unix."""

import json
import os
import socket
import struct
import sys
import threading

import pytest

import discordrpc
import i18n
from telemetry import Snapshot


class _Buf:
    def __init__(self, data=b""):
        self.data, self.out = data, b""

    def read(self, n):
        b, self.data = self.data[:n], self.data[n:]
        return b

    def write(self, b):
        self.out += b


def test_message_aller_retour():
    b = discordrpc.frame(1, {"cmd": "SET_ACTIVITY", "nonce": "x"})
    assert struct.unpack("<II", b[:8])[0] == 1
    op, data = discordrpc.read_frame(_Buf(b))
    assert op == 1 and data == {"cmd": "SET_ACTIVITY", "nonce": "x"}


def _snap():
    s = Snapshot()
    s.connected, s.on_track, s.track, s.session, s.class_position, s.car_class = True, True, "Spa", "course", 3, "Hypercar"
    return s


def test_contenu_du_statut():
    i18n.set_lang("fr")
    a = discordrpc.activity(_snap(), "Le Mans Ultimate", 1000.0)
    assert a["details"] == "Le Mans Ultimate · Spa"
    assert a["state"].startswith("Course · P3 · Hypercar") or a["state"] == f"{i18n.session('course')} · P3 · Hypercar"
    assert a["timestamps"] == {"start": 1000}
    assert [x["url"] for x in a["buttons"]] == [discordrpc.SITE, discordrpc.INVITE]
    assert all(len(x["label"]) <= 32 for x in a["buttons"])
    s = _snap()
    s.on_track = False
    assert discordrpc.activity(s, "Le Mans Ultimate")["state"].startswith("Au garage")
    s.connected = False
    assert discordrpc.activity(s, "Le Mans Ultimate") is None  # jeu fermé : on efface le statut


def test_coupe_sans_numero_d_application():
    p = discordrpc.Presence(app_id="")
    p.app_id = ""
    p.set_on(True)
    assert p.on is False and p.thread is None


@pytest.mark.skipif(sys.platform == "win32", reason="prise Unix")
def test_faux_discord(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    path = os.path.join(str(tmp_path), "discord-ipc-0")
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(path)
    srv.listen(1)
    got = []

    def serve():
        c, _ = srv.accept()
        f = c.makefile("rwb", buffering=0)

        def rd():
            op, n = struct.unpack("<II", f.read(8))
            return op, json.loads(f.read(n))

        got.append(rd())  # présentation
        c.sendall(discordrpc.frame(1, {"cmd": "DISPATCH", "evt": "READY"}))
        got.append(rd())  # statut
        c.sendall(discordrpc.frame(1, {"cmd": "SET_ACTIVITY", "evt": None}))
        c.close()

    t = threading.Thread(target=serve, daemon=True)
    t.start()
    p = discordrpc.Presence(app_id="123456789")
    assert p._connect() and p.status == "ok"
    p._send(discordrpc.activity(_snap(), "Le Mans Ultimate"))
    t.join(5)
    srv.close()
    assert got[0] == (0, {"v": 1, "client_id": "123456789"})
    op, cmd = got[1]
    assert op == 1 and cmd["cmd"] == "SET_ACTIVITY" and cmd["args"]["pid"] == os.getpid()
    assert cmd["args"]["activity"]["details"] == "Le Mans Ultimate · Spa"
