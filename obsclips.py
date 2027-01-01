"""
Clips automatiques avec OBS : aux moments forts (dépassement, accrochage, tête-à-queue, départ, arrivée, record,
« garde ce moment »), Apex demande à OBS de garder les dernières secondes (le « replay buffer », tampon de relecture)
et renomme le fichier avec le moment (« Replay 2026-12-24 21-03-11 - Dépassement P3.mkv »). Si OBS enregistre en même
temps, le moment et son minutage dans l'enregistrement sont notés dans Documents\\Apex Radio\\Clips (et un chapitre est
ajouté au fichier quand OBS le permet). Pour tes shorts TikTok / YouTube. Coupé par défaut : ⚙️ Réglages → Clips OBS.

OBS 28 ou plus : serveur WebSocket intégré (Outils → Paramètres du serveur WebSocket), protocole v5, port 4455.
Sans bibliothèque : un petit client WebSocket (RFC 6455) sur une prise TCP locale. Rien ici ne doit faire planter
l'appli : toute erreur coupe la connexion, on réessaie au moment suivant.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import queue
import re
import socket
import struct
import threading
import time
from datetime import datetime

from i18n import L

try:
    from paths import DATA
except Exception:  # tests hors appli
    from pathlib import Path

    DATA = Path(".")

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
PORT = 4455
EVENTS_OUTPUTS = 1 << 6  # abonnement aux événements des sorties (ReplayBufferSaved)
EVENTS_VENDORS = 1 << 9  # événements des modules (Source Record : replay_buffer_saved, avec le chemin du clip webcam)
SOURCE_RECORD = "source-record"  # nom du module Source Record pour obs-websocket (requêtes « vendor »)
GAP = 20.0  # s entre deux clips (un tampon de 30 s couvre déjà le moment d'avant)
WAIT_SAVED = 8.0  # s pour que OBS dise où il a écrit le clip
MOMENTS = {  # type d'événement -> secondes à attendre avant de garder le clip (pour avoir la suite du moment)
    "depassement": 4.0,
    "contact": 5.0,
    "tete_a_queue": 5.0,
    "depart": 20.0,  # le départ et les premiers virages
    "arrivee": 5.0,
    "record": 2.0,
    "moment": 1.0,
}


def label(kind: str, infos: dict) -> str:
    pos = infos.get("pos")
    if kind == "depassement":
        return L(f"Dépassement P{pos}", f"Overtake P{pos}") if pos else L("Dépassement", "Overtake")
    if kind == "arrivee":
        return L(f"Arrivée P{pos}", f"Finish P{pos}") if pos else L("Arrivée", "Finish")
    return {
        "contact": L("Contact", "Contact"),
        "tete_a_queue": L("Tête-à-queue", "Spin"),
        "depart": L("Départ", "Start"),
        "record": L("Record perso", "Personal best"),
        "moment": L("Moment gardé", "Saved moment"),
    }.get(kind, kind)


def safe_name(text: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", text).strip()[:60]


# ------------------------------------------------------------------ WebSocket (RFC 6455), côté client
class WebSocket:
    def __init__(self, host: str, port: int, timeout: float = 5.0) -> None:
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET / HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: obswebsocket.json\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        head = b""
        while b"\r\n\r\n" not in head:
            part = self.sock.recv(1024)
            if not part:
                raise OSError("OBS a fermé la connexion")
            head += part
            if len(head) > 16384:
                raise OSError("réponse trop longue")
        head, self.buf = head.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        if " 101 " not in lines[0] + " ":
            raise OSError("pas de WebSocket ici")
        want = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        acc = next((x.split(":", 1)[1].strip() for x in lines[1:] if x.lower().startswith("sec-websocket-accept:")), "")
        if acc != want:
            raise OSError("poignée de main WebSocket invalide")

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            part = self.sock.recv(65536)
            if not part:
                raise OSError("OBS a fermé la connexion")
            self.buf += part
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text: str, opcode: int = 1) -> None:
        data = text.encode("utf-8") if isinstance(text, str) else text
        head = bytes([0x80 | opcode])
        n = len(data)
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self) -> str:
        parts = []
        while True:
            b1, b2 = self._read(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8:
                raise OSError("OBS a fermé la connexion")
            if op == 9:  # ping -> pong
                self.send(data, 10)
                continue
            if op in (0, 1, 2):
                parts.append(data)
                if b1 & 0x80:
                    return b"".join(parts).decode("utf-8")

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


# ------------------------------------------------------------------ protocole OBS v5
def auth_string(password: str, salt: str, challenge: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


class Obs:
    def __init__(self, host: str, port: int, password: str, timeout: float = 5.0) -> None:
        self.ws = WebSocket(host, port, timeout)
        self.n = 0
        self.events: list[dict] = []
        hello = json.loads(self.ws.recv())
        if hello.get("op") != 0:
            raise OSError("ce n'est pas OBS")
        d = hello.get("d") or {}
        ident = {"rpcVersion": 1, "eventSubscriptions": EVENTS_OUTPUTS | EVENTS_VENDORS}
        a = d.get("authentication")
        if a:
            if not password:
                raise PermissionError("mot de passe")
            ident["authentication"] = auth_string(password, a["salt"], a["challenge"])
        self.ws.send(json.dumps({"op": 1, "d": ident}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("op") == 2:
                break
            if m.get("op") == 5:
                self.events.append(m.get("d") or {})

    def request(self, kind: str, data: dict | None = None) -> tuple[bool, dict]:
        self.n += 1
        rid = f"apex{self.n}"
        msg = {"op": 6, "d": {"requestType": kind, "requestId": rid}}
        if data:
            msg["d"]["requestData"] = data
        self.ws.send(json.dumps(msg))
        while True:
            m = json.loads(self.ws.recv())
            d = m.get("d") or {}
            if m.get("op") == 5:
                self.events.append(d)
            elif m.get("op") == 7 and d.get("requestId") == rid:
                return bool((d.get("requestStatus") or {}).get("result")), d.get("responseData") or {}

    def wait_event(self, kind: str, timeout: float) -> dict | None:
        end = time.monotonic() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e.get("eventType") == kind:
                    return self.events.pop(i).get("eventData") or {}
            left = end - time.monotonic()
            if left <= 0:
                return None
            self.ws.sock.settimeout(left)
            try:
                m = json.loads(self.ws.recv())
            except socket.timeout:
                return None
            finally:
                self.ws.sock.settimeout(5.0)
            if m.get("op") == 5:
                self.events.append(m.get("d") or {})

    def close(self) -> None:
        self.ws.close()


# ------------------------------------------------------------------ les clips
class Clips:
    """Reçoit les événements de course (evenements.ECOUTEURS) ; un fil à part parle à OBS."""

    def __init__(self) -> None:
        self.on = False
        self.host, self.port, self.password = "127.0.0.1", PORT, ""
        self.q: queue.Queue = queue.Queue()
        self.obs: Obs | None = None
        self.status = ""  # pour les réglages
        self.last_save = -GAP  # le 1er clip passe même juste après le démarrage du PC (horloge « monotonic » proche de 0)
        self.track, self.lap = "", 0
        self.session_key = None
        self.thread = None
        self.dir = DATA / "Clips"
        self._last_game: str | None = None  # chemin du dernier clip du jeu (pour ne pas le reprendre)
        self.cams: list[str] | None = None  # filtres Source Record (webcam à part) : « source - filtre », cherchés à la connexion

    def configure(self, on: bool, port: int | None = None, password: str | None = None) -> None:
        self.on = bool(on)
        if port:
            self.port = int(port)
        if password is not None:
            self.password = password
        self.q.put(("reset", 0.0, "", {}))  # le fil à part refait la connexion avec les nouveaux réglages
        if self.on and (self.thread is None or not self.thread.is_alive()):
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    # --- appelé par l'appli (fil principal) : rapide, ne parle jamais à OBS directement
    def event(self, kind: str, infos: dict, decalage: float = 0.0) -> None:
        if self.on and kind in MOMENTS:
            due = time.monotonic() + max(0.0, MOMENTS[kind] - max(0.0, decalage))
            self.q.put(("clip", due, kind, dict(infos or {})))

    def update(self, s) -> None:
        if not self.on:
            return
        self.track, self.lap = getattr(s, "track", "") or "", getattr(s, "laps_done", 0) or 0
        key = (self.track, getattr(s, "session_code", None)) if getattr(s, "on_track", False) else None
        if key and key != self.session_key:
            self.session_key = key
            self.q.put(("start", 0.0, "", {}))  # en voiture : on démarre le tampon de relecture s'il est arrêté

    def test(self) -> None:
        self.q.put(("test", 0.0, "", {}))

    # --- fil à part
    def _drop(self) -> None:
        if self.obs is not None:
            self.obs.close()
        self.obs = None
        self.cams = None

    def _find_cams(self, obs) -> list[str]:
        """26/12 (Laurent) : la webcam dans un fichier à part, avec le module Source Record d'OBS (filtre sur la source,
        « Tampon de relecture » coché). Renvoie les sources qui ont ce filtre ; Apex garde leur clip avec celui du jeu,
        par la requête du module (CallVendorRequest « source-record » / replay_buffer_save, Source Record 0.5)."""
        if self.cams is not None:
            return self.cams
        cams = []
        ok, d = obs.request("GetInputList")
        for inp in (d.get("inputs") or []) if ok else []:
            name = inp.get("inputName")
            if not name:
                continue
            ok2, f = obs.request("GetSourceFilterList", {"sourceName": name})
            if any(x.get("filterKind") == "source_record_filter" and x.get("filterEnabled", True) for x in (f.get("filters") or []) if ok2):
                cams.append(name)
        self.cams = cams
        return cams

    def _cam_clips(self, obs, name: str) -> None:
        """Le clip de chaque webcam Source Record, renommé avec le moment comme celui du jeu."""
        for src in self._find_cams(obs):
            obs.events.clear()
            ok, d = obs.request(
                "CallVendorRequest", {"vendorName": SOURCE_RECORD, "requestType": "replay_buffer_save", "requestData": {"source": src}}
            )
            if not ok or not (d.get("responseData") or {}).get("success", True):
                continue
            ev = obs.wait_event("VendorEvent", WAIT_SAVED) or {}
            path = (ev.get("eventData") or {}).get("path") if ev.get("eventType") == "replay_buffer_saved" else None
            if path:
                self._rename(path, name)

    def _connect(self) -> Obs | None:
        if self.obs is None:
            try:
                self.obs = Obs(self.host, self.port, self.password)
            except PermissionError:
                self.status = "password"
                return None
            except Exception:
                self.status = "closed"
                return None
        return self.obs

    def _loop(self) -> None:
        while True:
            try:
                task, due, kind, infos = self.q.get(timeout=1.0)
            except queue.Empty:
                continue
            if task == "reset":
                self._drop()
                continue
            if not self.on:
                continue
            wait = due - time.monotonic()
            if wait > 0:
                time.sleep(min(wait, 30.0))
            try:
                if task == "clip":
                    self._clip(kind, infos)
                elif task == "start":
                    self._start_buffer()
                elif task == "test":
                    self._test()
            except Exception:
                self._drop()
                if self.status != "password":
                    self.status = "closed"

    def _start_buffer(self) -> None:
        obs = self._connect()
        if obs is None:
            return
        ok, d = obs.request("GetReplayBufferStatus")
        if not ok:
            self.status = "no_buffer"
        elif not d.get("outputActive"):
            ok, _ = obs.request("StartReplayBuffer")
            self.status = "ok" if ok else "no_buffer"
        else:
            self.status = "ok"
        cams = self._find_cams(obs) if self.status == "ok" else []
        for src in cams:  # le tampon de relecture de Source Record, démarré s'il ne l'est pas
            obs.request(
                "CallVendorRequest", {"vendorName": SOURCE_RECORD, "requestType": "replay_buffer_start", "requestData": {"source": src}}
            )
        if cams:
            self.status = "ok_cam"

    def _test(self) -> None:
        self._drop()
        obs = self._connect()
        if obs is None:
            return
        self._start_buffer()

    def _clip(self, kind: str, infos: dict) -> None:
        obs = self._connect()
        if obs is None:
            return
        name = label(kind, infos)
        saved = None
        ok, d = obs.request("GetReplayBufferStatus")
        if ok and d.get("outputActive") and time.monotonic() - self.last_save >= GAP:
            # 27/12 (Laurent) : chaque clip du jeu portait le nom du moment d'avant (« Départ » sur le record perso…).
            # Un vieil événement « clip enregistré », arrivé pendant l'attente du clip webcam, restait en file et était
            # pris pour le nouveau : on vide la file avant de demander, et on refuse le chemin du clip précédent
            obs.events.clear()
            ok, _ = obs.request("SaveReplayBuffer")
            if ok:
                self.last_save = time.monotonic()
                end, path = time.monotonic() + WAIT_SAVED, None
                while path is None and time.monotonic() < end:
                    ev = obs.wait_event("ReplayBufferSaved", max(0.1, end - time.monotonic()))
                    if ev is None:
                        break
                    path = ev.get("savedReplayPath")
                    if path == self._last_game:
                        path = None  # l'ancien clip : on attend le nouveau
                if not path:
                    ok, d = obs.request("GetLastReplayBufferReplay")
                    path = d.get("savedReplayPath") if ok else None
                    if path == self._last_game:
                        path = None  # OBS n'a pas encore fini d'écrire le nouveau : on ne renomme pas l'ancien
                self._last_game = path or self._last_game
                saved = self._rename(path, name) if path else None
                self._cam_clips(obs, name)  # le clip de la webcam (fichier à part), au même moment
        elif ok and not d.get("outputActive"):
            self.status = "no_buffer"
        ok, rec = obs.request("GetRecordStatus")
        code = rec.get("outputTimecode") if ok and rec.get("outputActive") else None
        if code:
            obs.request("CreateRecordChapter", {"chapterName": name})  # OBS 30.2+ en MP4 hybride, sinon refusé : tant pis
        if saved or code:
            self._note(name, saved, code)

    def _rename(self, path: str, name: str) -> str | None:
        root, ext = os.path.splitext(path)
        new = f"{root} - {safe_name(name)}{ext}"
        for _ in range(5):
            try:
                os.replace(path, new)
                return new
            except FileNotFoundError:
                return None
            except OSError:
                time.sleep(0.5)  # OBS finit d'écrire
        return path

    def _note(self, name: str, clip: str | None, code: str | None) -> None:
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            f = self.dir / f"moments {datetime.now():%Y-%m-%d}.txt"
            bits = [datetime.now().strftime("%H:%M:%S")]
            if code:
                bits.append(L(f"enregistrement {code[:8]}", f"recording {code[:8]}"))
            if self.track:
                bits.append(self.track)
            if self.lap:
                bits.append(L(f"tour {self.lap}", f"lap {self.lap}"))
            bits.append(name)
            if clip:
                bits.append(os.path.basename(clip))
            with open(f, "a", encoding="utf-8") as out:
                out.write(" · ".join(bits) + "\n")
        except Exception:
            pass

    def status_text(self) -> str:
        return {
            "ok": L("OBS relié, tampon de relecture en marche.", "OBS connected, replay buffer running."),
            "ok_cam": L(
                "OBS relié, tampon de relecture en marche, et la webcam gardée à part (Source Record).",
                "OBS connected, replay buffer running, and the webcam kept separately (Source Record).",
            ),
            "closed": L(
                "OBS n'est pas ouvert, ou son serveur WebSocket est coupé (Outils → Paramètres du serveur WebSocket).",
                "OBS isn't open, or its WebSocket server is off (Tools → WebSocket Server Settings).",
            ),
            "password": L("OBS refuse le mot de passe : recopie-le depuis OBS.", "OBS refuses the password: copy it again from OBS."),
            "no_buffer": L(
                "OBS est relié, mais le tampon de relecture est désactivé : Paramètres → Sortie → Tampon de relecture.",
                "OBS is connected, but the replay buffer is disabled: Settings → Output → Replay Buffer.",
            ),
        }.get(self.status, "")


CLIPS = Clips()
