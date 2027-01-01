"""Clips OBS (obsclips) avec un faux OBS : WebSocket, mot de passe, tampon de relecture gardé et renommé,
minutage noté quand OBS enregistre. Et les événements qui déclenchent les clips (evenements, « garde ce moment »)."""

import base64
import hashlib
import json
import socket
import struct
import threading

import evenements
import i18n
import obsclips
import questions
from strategy import Plan
from telemetry import Snapshot


def _faux_obs(tmp_path, password="secret"):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    seen = []

    def send(c, obj):
        data = json.dumps(obj).encode()
        n = len(data)
        head = bytes([0x81]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack(">H", n))
        c.sendall(head + data)

    def recv(f):
        b1, b2 = f.read(2)
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack(">H", f.read(2))[0]
        mask = f.read(4)
        return json.loads(bytes(b ^ mask[i % 4] for i, b in enumerate(f.read(n))))

    def serve():
        c, _ = srv.accept()
        f = c.makefile("rb", buffering=0)
        head = b""
        while b"\r\n\r\n" not in head:
            head += f.read(1)
        key = next(x.split(":", 1)[1].strip() for x in head.decode().split("\r\n") if x.lower().startswith("sec-websocket-key"))
        acc = base64.b64encode(hashlib.sha1((key + obsclips.GUID).encode()).digest()).decode()
        c.sendall(
            f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode()
        )
        send(c, {"op": 0, "d": {"rpcVersion": 1, "authentication": {"challenge": "C", "salt": "S"}}})
        try:
            ident = recv(f)
        except Exception:
            return  # le client a raccroché (pas de mot de passe)
        if ident["d"].get("authentication") != obsclips.auth_string(password, "S", "C"):
            c.close()
            return
        send(c, {"op": 2, "d": {"negotiatedRpcVersion": 1}})
        replay = tmp_path / "Replay 2026-12-24 21-03-11.mkv"
        while True:
            try:
                m = recv(f)
            except Exception:
                return
            kind, rid = m["d"]["requestType"], m["d"]["requestId"]
            seen.append(kind)
            data, ok = {}, True
            if kind == "GetReplayBufferStatus":
                data = {"outputActive": True}
            elif kind == "GetRecordStatus":
                data = {"outputActive": True, "outputTimecode": "00:12:34.567"}
            elif kind == "GetInputList":
                data = {"inputs": [{"inputName": "Webcam"}, {"inputName": "Jeu"}]}
            elif kind == "GetSourceFilterList":
                name = m["d"]["requestData"]["sourceName"]
                data = {
                    "filters": [{"filterKind": "source_record_filter", "filterName": "Source Record", "filterEnabled": True}]
                    if name == "Webcam"
                    else []
                }
            elif kind == "CallVendorRequest":
                rq = m["d"]["requestData"]
                seen.append(("vendor", rq["vendorName"], rq["requestType"], rq["requestData"]["source"]))
                data = {"vendorName": rq["vendorName"], "requestType": rq["requestType"], "responseData": {"success": True}}
            elif kind not in ("SaveReplayBuffer", "CreateRecordChapter"):
                ok = False
            send(
                c,
                {"op": 7, "d": {"requestType": kind, "requestId": rid, "requestStatus": {"result": ok, "code": 100}, "responseData": data}},
            )
            if kind == "CallVendorRequest" and m["d"]["requestData"]["requestType"] == "replay_buffer_save":
                cam = tmp_path / "2026-12-24 21-03-12 webcam.mkv"
                cam.write_bytes(b"cam")
                ev = {
                    "vendorName": "source-record",
                    "eventType": "replay_buffer_saved",
                    "eventData": {"path": str(cam), "source": "Webcam"},
                }
                send(c, {"op": 5, "d": {"eventType": "VendorEvent", "eventIntent": 512, "eventData": ev}})
            if kind == "SaveReplayBuffer":
                replay.write_bytes(b"video")
                send(
                    c, {"op": 5, "d": {"eventType": "ReplayBufferSaved", "eventIntent": 64, "eventData": {"savedReplayPath": str(replay)}}}
                )

    threading.Thread(target=serve, daemon=True).start()
    return srv.getsockname()[1], seen


def _clips(tmp_path, port, password="secret"):
    c = obsclips.Clips()
    c.host, c.port, c.password, c.on = "127.0.0.1", port, password, True
    c.dir, c.track, c.lap = tmp_path / "Clips", "Spa", 5
    return c


def test_clip_garde_renomme_et_note(tmp_path):
    i18n.set_lang("fr")
    port, seen = _faux_obs(tmp_path)
    c = _clips(tmp_path, port)
    c._clip("depassement", {"pos": 3})
    assert (tmp_path / "Replay 2026-12-24 21-03-11 - Dépassement P3.mkv").exists()
    assert "SaveReplayBuffer" in seen and "CreateRecordChapter" in seen
    assert ("vendor", "source-record", "replay_buffer_save", "Webcam") in seen  # le clip de la webcam, à part (26/12)
    assert (tmp_path / "2026-12-24 21-03-12 webcam - Dépassement P3.mkv").exists()  # renommé avec le moment
    note = next((tmp_path / "Clips").glob("moments *.txt")).read_text(encoding="utf-8")
    assert "enregistrement 00:12:34 · Spa · tour 5 · Dépassement P3 · Replay 2026-12-24 21-03-11 - Dépassement P3.mkv" in note


def test_mauvais_mot_de_passe(tmp_path):
    port, _ = _faux_obs(tmp_path)
    c = _clips(tmp_path, port, password="faux")
    c._clip("record", {})
    assert c.status in ("password", "closed") and c.obs is None


def test_sans_mot_de_passe_obs_le_demande(tmp_path):
    port, _ = _faux_obs(tmp_path)
    c = _clips(tmp_path, port, password="")
    c._clip("record", {})
    assert c.status == "password"
    assert "mot de passe" in c.status_text()


def test_noms_et_moments():
    i18n.set_lang("fr")
    assert obsclips.label("arrivee", {"pos": 1}) == "Arrivée P1"
    assert obsclips.safe_name('a:b/c?"d') == "a b c d"
    c = obsclips.Clips()
    c.on = True
    c.event("radio", {"texte": "À gauche !"})  # pas un moment fort
    c.event("depassement", {"pos": 2}, decalage=3.0)
    task = c.q.get_nowait()
    assert task[0] == "clip" and task[2] == "depassement" and c.q.empty()


def test_evenements_vers_les_clips(monkeypatch):
    monkeypatch.setattr(evenements, "ACTIF", False)  # pas de fichier de journal pendant les tests
    got = []
    monkeypatch.setattr(evenements, "ECOUTEURS", [lambda k, infos, d: got.append((k, infos))])
    evenements.noter("depassement", pos=2, places=1)
    assert got == [("depassement", {"pos": 2, "places": 1})]


def test_depart_et_arrivee(monkeypatch):
    monkeypatch.setattr(evenements, "ACTIF", False)
    got = []
    monkeypatch.setattr(evenements, "ECOUTEURS", [lambda k, infos, d: got.append(k)])
    m = evenements.MaVoiture()
    s = Snapshot()
    s.session, s.on_track, s.track, s.session_code, s.game_phase = "course", True, "Spa", 10, 4
    m.update(s)
    s.game_phase = 5
    m.update(s)
    m.update(s)
    s.finish_status = 1  # drapeau à damier pour toi
    m.update(s)
    assert got.count("depart") == 1 and got.count("arrivee") == 1


def test_garde_ce_moment(monkeypatch):
    i18n.set_lang("fr")
    monkeypatch.setattr(evenements, "ACTIF", False)
    got = []
    monkeypatch.setattr(evenements, "ECOUTEURS", [lambda k, infos, d: got.append(k)])
    s = Snapshot()
    s.on_track = True
    monkeypatch.setattr(obsclips.CLIPS, "on", False)
    assert "active les clips OBS" in questions.answer("garde ce moment", s, Plan())
    monkeypatch.setattr(obsclips.CLIPS, "on", True)
    assert questions.answer("clip ça", s, Plan()) == "C'est gardé."
    assert got == ["moment", "moment"]
    i18n.set_lang("en")
    assert questions.answer("clip that", s, Plan()) == "Saved."
    i18n.set_lang("fr")


def test_clip_pas_decale_d_un_moment(tmp_path, monkeypatch):
    """27/12 (Laurent) : chaque clip du jeu portait le nom du moment d'avant (vieil événement resté en file)."""
    import obsclips

    old = tmp_path / "Replay 15-27-22.mkv"
    new = tmp_path / "Replay 15-30-04.mkv"
    old.write_bytes(b"x")
    new.write_bytes(b"y")

    class FakeObs:
        def __init__(self):
            self.events = [{"eventType": "ReplayBufferSaved", "eventData": {"savedReplayPath": str(old)}}]
            self.queue = [
                {"eventType": "ReplayBufferSaved", "eventData": {"savedReplayPath": str(old)}},
                {"eventType": "ReplayBufferSaved", "eventData": {"savedReplayPath": str(new)}},
            ]

        def request(self, kind, data=None):
            if kind == "GetReplayBufferStatus":
                return True, {"outputActive": True}
            if kind == "GetLastReplayBufferReplay":
                return True, {"savedReplayPath": str(old)}
            return kind == "SaveReplayBuffer", {}

        def wait_event(self, kind, timeout):
            for i, e in enumerate(self.events):
                if e["eventType"] == kind:
                    return self.events.pop(i)["eventData"]
            if self.queue:
                return self.queue.pop(0)["eventData"]
            return None

    c = obsclips.Clips()
    c._last_game = str(old)
    c.dir = tmp_path
    monkeypatch.setattr(c, "_connect", lambda: FakeObs())
    monkeypatch.setattr(c, "_cam_clips", lambda obs, name: None)
    monkeypatch.setattr(c, "_note", lambda *a: None)
    c._clip("record", {})
    assert old.exists()  # l'ancien clip garde son nom
    assert not new.exists() and any("15-30-04 - " in p.name for p in tmp_path.iterdir())
