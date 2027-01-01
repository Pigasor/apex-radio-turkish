"""
Statut Discord (« Rich Presence ») : sur ton profil Discord, tes amis voient « Apex Radio », le jeu, le circuit,
la séance et ta place, avec deux boutons (le site Apex Radio et le Discord). Coupé par défaut :
⚙️ Réglages → Statut Discord.

Sans bibliothèque : Discord écoute sur ce PC un canal local (Windows : le tube \\\\?\\pipe\\discord-ipc-0 ;
Linux / Mac : la prise discord-ipc-0). Chaque message = 8 octets (code, longueur) + du JSON.
  code 0 : présentation {"v": 1, "client_id": APP_ID}   code 1 : commande (SET_ACTIVITY)
Discord fermé : on réessaie toutes les minutes, sans rien dire. Rien ici ne doit faire planter l'appli.
"""

from __future__ import annotations

import json
import os
import struct
import sys
import threading
import time
import uuid

from i18n import L

# numéro (« Application ID ») de l'application Discord « Apex Radio », créée par Laurent sur
# https://discord.com/developers/applications : public, ce n'est pas un secret. Vide : le statut reste coupé.
APP_ID = "1585550828431999038"  # application Discord « Apex Radio » de Laurent (la même que la connexion au site)
SITE = "https://apex-radio.lolotuner.workers.dev"
INVITE = "https://discord.gg/ZHg4qXd26g"
IMAGE = ""  # image du statut : nom d'une image envoyée dans l'application Discord (Rich Presence → Art Assets), sinon l'icône de l'appli
MIN_GAP = 15.0  # s entre deux mises à jour (Discord en accepte 5 par 20 s)
RETRY = 60.0  # s avant de réessayer quand Discord n'est pas ouvert


def _paths() -> list[str]:
    if sys.platform == "win32":
        return [rf"\\?\pipe\discord-ipc-{i}" for i in range(10)]
    base = os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp"
    out = []
    for sub in ("", "app/com.discordapp.Discord/", "snap.discord/"):
        out += [os.path.join(base, sub + f"discord-ipc-{i}") for i in range(10)]
    return out


class _Pipe:
    """Le canal local de Discord, ouvert comme un fichier (Windows) ou une prise Unix."""

    def __init__(self, path: str) -> None:
        if sys.platform == "win32":
            self.f = open(path, "r+b", buffering=0)  # noqa: SIM115
            self.sock = None
        else:
            import socket

            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect(path)
            self.f = None

    def write(self, b: bytes) -> None:
        if self.sock is not None:
            self.sock.sendall(b)
        else:
            self.f.write(b)

    def read(self, n: int) -> bytes:
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out)) if self.sock is not None else self.f.read(n - len(out))
            if not part:
                raise OSError("canal Discord fermé")
            out += part
        return out

    def close(self) -> None:
        try:
            (self.sock or self.f).close()
        except Exception:
            pass


def frame(op: int, data: dict) -> bytes:
    raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return struct.pack("<II", op, len(raw)) + raw


def read_frame(pipe) -> tuple[int, dict]:
    op, n = struct.unpack("<II", pipe.read(8))
    try:
        return op, json.loads(pipe.read(n).decode("utf-8") or "{}")
    except ValueError:
        return op, {}


def activity(s, game_name: str = "", started: float | None = None) -> dict | None:
    """Ce que montre le statut, d'après la séance en cours (None : rien à montrer, on efface)."""
    if s is None or not getattr(s, "connected", False) or not getattr(s, "track", ""):
        return None
    import i18n

    sess = getattr(s, "session", "") or ""
    details = f"{game_name} · {s.track}" if game_name else s.track
    bits = [i18n.session(sess) if sess else L("Au garage", "In the garage")]
    if not getattr(s, "on_track", False):
        bits = [L("Au garage", "In the garage")]
    elif sess in {"course", "qualif"} and getattr(s, "class_position", 0):  # un ensemble : pas pris pour un texte à traduire
        bits.append(f"P{s.class_position}")
    if getattr(s, "car_class", ""):
        bits.append(s.car_class)
    act = {
        "details": details[:128],
        "state": " · ".join(bits)[:128],
        "buttons": [
            {"label": L("Apex Radio (gratuit)", "Apex Radio (free)")[:32], "url": SITE},
            {"label": L("Discord Apex Radio", "Apex Radio Discord")[:32], "url": INVITE},
        ],
    }
    if IMAGE:
        act["assets"] = {"large_image": IMAGE, "large_text": L("Apex Radio, ingé de course vocal", "Apex Radio, voice race engineer")}
    if started:
        act["timestamps"] = {"start": int(started)}
    return act


class Presence:
    """Garde le dernier statut voulu ; un fil à part l'envoie à Discord quand il change (au plus toutes les 15 s)."""

    def __init__(self, app_id: str = "") -> None:
        self.app_id = app_id or APP_ID
        self.on = False
        self.want: dict | None = None
        self.sent: dict | None = "rien"  # type: ignore[assignment]
        self.pipe = None
        self.next_try = 0.0
        self.last_send = 0.0
        self.key = None
        self.t0 = None
        self.status = ""  # pour les réglages : « relié », « Discord fermé »…
        self.lock = threading.Lock()
        self.thread = None

    def set_on(self, on: bool) -> None:
        self.on = bool(on) and bool(self.app_id)
        if self.on and (self.thread is None or not self.thread.is_alive()):
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    def update(self, s, game_name: str = "") -> None:
        """Appelé à chaque tour de boucle de l'appli : calcule seulement ce qu'il faudrait montrer."""
        if not self.on:
            return
        key = (getattr(s, "track", ""), getattr(s, "session", ""), getattr(s, "session_code", None))
        if key != self.key:
            self.key, self.t0 = key, time.time()
        with self.lock:
            self.want = activity(s, game_name, self.t0)

    def _connect(self) -> bool:
        for path in _paths():
            try:
                p = _Pipe(path)
            except Exception:
                continue
            try:
                p.write(frame(0, {"v": 1, "client_id": self.app_id}))
                op, data = read_frame(p)
                if op == 1 and data.get("evt") == "READY":
                    self.pipe, self.status = p, "ok"
                    return True
            except Exception:
                pass
            p.close()
        self.status = "closed"
        return False

    def _send(self, act: dict | None) -> None:
        args = {"pid": os.getpid()}
        if act:
            args["activity"] = act
        self.pipe.write(frame(1, {"cmd": "SET_ACTIVITY", "args": args, "nonce": str(uuid.uuid4())}))
        read_frame(self.pipe)  # réponse de Discord (on ne s'en sert pas)

    def _loop(self) -> None:
        while True:
            time.sleep(1.0)
            try:
                with self.lock:
                    want = self.want if self.on else None
                if self.pipe is None:
                    if not self.on or time.monotonic() < self.next_try:
                        continue
                    if not self._connect():
                        self.next_try = time.monotonic() + RETRY
                        continue
                    self.sent = "rien"  # type: ignore[assignment]
                if want == self.sent or time.monotonic() - self.last_send < MIN_GAP:
                    if not self.on and self.sent is None:
                        self.pipe.close()
                        self.pipe = None
                    continue
                self._send(want)
                self.sent, self.last_send = want, time.monotonic()
            except Exception:
                if self.pipe is not None:
                    self.pipe.close()
                self.pipe, self.status = None, "closed"
                self.next_try = time.monotonic() + RETRY


PRESENCE = Presence()
