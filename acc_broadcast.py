"""
ACC : API « broadcasting » officielle de Kunos (UDP sur l'ordinateur), celle des logiciels de diffusion et des
overlays de classement. Elle donne ce que la mémoire partagée n'a pas : place, nom, tours et chronos de CHAQUE voiture.

Rien à installer : ACC l'ouvre tout seul si « updListenerPort » est réglé dans
Documents\\Assetto Corsa Competizione\\Config\\broadcasting.json (9000 par défaut). S'il vaut 0, Apex le règle
(9000, mot de passe « asd », comme le fichier d'origine) et il faut relancer ACC une fois.
Plusieurs logiciels peuvent s'y brancher en même temps (SimHub, Crew Chief…) : on ne gêne personne.

Protocole : ksBroadcastingNetwork (C#) de Kunos, version 4. Chaînes = longueur sur 2 octets + UTF-8.
"""

from __future__ import annotations

import json
import socket
import struct
import threading
import time
from pathlib import Path

PROTOCOL = 4
NO_TIME = 2**31 - 1

# messages reçus
REGISTRATION_RESULT, REALTIME_UPDATE, REALTIME_CAR_UPDATE, ENTRY_LIST, TRACK_DATA, ENTRY_LIST_CAR = 1, 2, 3, 4, 5, 6
# messages envoyés
REGISTER, UNREGISTER, REQUEST_ENTRY_LIST = 1, 9, 10


def config_path() -> Path:
    from paths import _documents

    return _documents() / "Assetto Corsa Competizione" / "Config" / "broadcasting.json"


def read_config(path: Path | None = None) -> dict | None:
    """broadcasting.json (ACC l'écrit en UTF-16)."""
    path = path or config_path()
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    for enc in ("utf-16", "utf-8-sig", "utf-8"):
        try:
            return json.loads(raw.decode(enc))
        except Exception:
            continue
    return None


def ensure_config(path: Path | None = None) -> tuple[int, str] | None:
    """Port et mot de passe à utiliser. Si le port est à 0 (API fermée), on l'ouvre : ACC devra être relancé."""
    path = path or config_path()
    cfg = read_config(path)
    if cfg is None:
        if not path.parent.is_dir():
            return None
        cfg = {}
    port = int(cfg.get("updListenerPort") or 0)
    pwd = str(cfg.get("connectionPassword") or "")
    if port <= 0:
        cfg.update({"updListenerPort": 9000, "connectionPassword": pwd or "asd", "commandPassword": cfg.get("commandPassword", "")})
        try:
            path.write_bytes(json.dumps(cfg, indent=1).encode("utf-16"))
            print("  ACC : classement complet activé (broadcasting.json, port 9000). Relance ACC une fois pour en profiter.")
        except OSError as e:
            print(f"  ACC : impossible de régler broadcasting.json ({e})")
            return None
        return 9000, cfg["connectionPassword"]
    return port, pwd


class Reader:
    """Lecture d'un message binaire."""

    def __init__(self, data: bytes) -> None:
        self.d, self.i = data, 0

    def _u(self, fmt: str):
        v = struct.unpack_from("<" + fmt, self.d, self.i)[0]
        self.i += struct.calcsize(fmt)
        return v

    def u8(self) -> int:
        return self._u("B")

    def u16(self) -> int:
        return self._u("H")

    def i32(self) -> int:
        return self._u("i")

    def f32(self) -> float:
        return self._u("f")

    def text(self) -> str:
        n = self.u16()
        s = self.d[self.i : self.i + n].decode("utf-8", "replace")
        self.i += n
        return s

    def lap(self) -> dict:
        ms = self.i32()
        self.u16()  # voiture
        self.u16()  # pilote
        splits = [self.i32() for _ in range(self.u8())]
        invalid, _valid_best, outlap, inlap = self.u8(), self.u8(), self.u8(), self.u8()
        return {
            "time": ms / 1000 if 0 < ms < NO_TIME else None,
            "splits": [x / 1000 if 0 < x < NO_TIME else None for x in splits],
            "invalid": bool(invalid),
            "out": bool(outlap),
            "in": bool(inlap),
        }


def _s(text: str) -> bytes:
    b = text.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def register_msg(name: str, password: str, interval_ms: int = 250, command_password: str = "") -> bytes:
    return struct.pack("<BB", REGISTER, PROTOCOL) + _s(name) + _s(password) + struct.pack("<i", interval_ms) + _s(command_password)


class Broadcast:
    """Client en tâche de fond : garde la liste des voitures (nom, numéro) et leur état (place, tours, chronos)."""

    def __init__(self, port: int, password: str, host: str = "127.0.0.1") -> None:
        self.addr = (host, port)
        self.password = password
        self.conn_id: int | None = None
        self.entries: dict[int, dict] = {}  # numéro de voiture ACC -> nom, équipe, numéro de course
        self.cars: dict[int, dict] = {}  # numéro de voiture ACC -> état en direct
        self.session: dict = {}
        self.last_rx = 0.0
        self.error = ""
        self._stop = False
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._said = False

    def fresh(self, max_age: float = 3.0) -> bool:
        return self.conn_id is not None and time.monotonic() - self.last_rx < max_age and bool(self.cars)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop = False
        self._thread = threading.Thread(target=self._run, name="acc-broadcast", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop = True
        try:
            if self._sock and self.conn_id is not None:
                self._sock.sendto(struct.pack("<Bi", UNREGISTER, self.conn_id), self.addr)
        except OSError:
            pass

    def _run(self) -> None:
        sock = self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1.0)
        next_reg = 0.0
        while not self._stop:
            now = time.monotonic()
            if (self.conn_id is None or now - self.last_rx > 5) and now >= next_reg:
                self.conn_id = None
                try:
                    sock.sendto(register_msg("Apex Radio", self.password), self.addr)
                except OSError:
                    pass
                next_reg = now + 3
            try:
                data, _ = sock.recvfrom(65535)
            except (TimeoutError, OSError):
                continue
            try:
                self.handle(data)
            except Exception:
                pass  # message incomplet ou d'une autre version : on l'ignore

    def handle(self, data: bytes) -> None:
        r = Reader(data)
        kind = r.u8()
        self.last_rx = time.monotonic()
        if kind == REGISTRATION_RESULT:
            cid, ok, _ro, err = r.i32(), r.u8(), r.u8(), r.text()
            if ok:
                self.conn_id = cid
                if not self._said:
                    print("  ACC : classement complet branché (broadcasting)")
                    self._said = True
                self._request_entries()
            else:
                self.error = err
                print(f"  ACC : classement complet refusé ({err})")
        elif kind == REALTIME_UPDATE:
            self.session = {
                "event": r.u16(),
                "index": r.u16(),
                "type": r.u8(),
                "phase": r.u8(),
                "time": r.f32() / 1000,
                "end": r.f32() / 1000,
            }
        elif kind == REALTIME_CAR_UPDATE:
            cid = r.u16()
            r.u16()  # pilote
            r.u8()  # nombre de pilotes
            r.u8()  # rapport
            x, y, _yaw = r.f32(), r.f32(), r.f32()
            loc, kmh = r.u8(), r.u16()
            pos, cup_pos, _track_pos = r.u16(), r.u16(), r.u16()
            spline, laps, delta = r.f32(), r.u16(), r.i32()
            best, last, cur = r.lap(), r.lap(), r.lap()
            self.cars[cid] = {
                "x": x, "y": y, "loc": loc, "kmh": kmh, "pos": pos, "cup": cup_pos, "f": spline, "laps": laps,
                "delta": delta / 1000, "best": best["time"], "last": last["time"], "cur": cur["time"], "t": self.last_rx,
            }  # fmt: skip
            if cid not in self.entries:
                self._request_entries()
        elif kind == ENTRY_LIST:
            r.i32()
            ids = [r.u16() for _ in range(r.u16())]
            for k in list(self.cars):
                if k not in ids:
                    del self.cars[k]
        elif kind == ENTRY_LIST_CAR:
            cid = r.u16()
            model = r.u8()
            team = r.text()
            number = r.i32()
            r.u8()  # catégorie de coupe
            cur = r.u8()
            r.u16()  # nationalité
            drivers = []
            for _ in range(r.u8()):
                first, last, short = r.text(), r.text(), r.text()
                r.u8()
                r.u16()
                drivers.append({"first": first, "last": last, "short": short})
            d = drivers[cur] if cur < len(drivers) else (drivers[0] if drivers else {})
            self.entries[cid] = {"model": model, "team": team, "number": number, "last": d.get("last", ""), "first": d.get("first", "")}

    def _request_entries(self) -> None:
        now = time.monotonic()
        if self.conn_id is None or now - getattr(self, "_req_t", 0) < 5:
            return
        self._req_t = now
        try:
            if self._sock:
                self._sock.sendto(struct.pack("<Bi", REQUEST_ENTRY_LIST, self.conn_id), self.addr)
        except OSError:
            pass

    def name(self, cid: int) -> str:
        e = self.entries.get(cid)
        return (e.get("last") or e.get("team") or "").strip() if e else ""


def location_in_pits(loc: int) -> bool:
    """carLocation : 1 piste, 2 voie des stands, 3 entrée, 4 sortie."""
    return loc in (2, 3, 4)
