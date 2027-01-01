"""
Lecture des données d'Assetto Corsa (le premier, celui de 2014) : mémoire partagée officielle « acpmf_* »
(Kunos, SDK « ACSharedMemory »).

AC1Source renvoie le même Snapshot que LMUSource, ACEvoSource et AMS2Source : le reste d'Apex Radio
(stratégie essence, alertes, radio, carte, débrief) fonctionne sans savoir de quel jeu viennent les données.

Ce que AC1 ne donne pas (et qu'on laisse vide ou qu'on calcule) :

- les autres voitures : la mémoire partagée d'AC1 ne contient que TA voiture. Elles viennent d'une petite
  application installée dans le jeu (ApexRadioAC1) qui écrit leurs positions dans un fichier (ac1_cars.tsv).
  Sans cette application : pas de spotter, pas d'écart devant / derrière, pas de classement des rivaux ;
- les secteurs, la météo dynamique (pluie), les limites de piste, les pénalités détaillées ;
- la température idéale des pneus : valeur connue selon le type de pneu ;
- l'angle de dérive des pneus : estimé à partir du glissement combiné (analyse de pilotage approximative) ;
- le menu des stands : ne se pilote pas (comme pour AC EVO et AMS2).

Ce que AC1 donne bien : essence, usure et températures des pneus, freins, dégâts, position, tours, chronos,
drapeaux, vitesse, accélérations, température de l'air et de la piste.
"""

from __future__ import annotations

import ctypes as C
import os
import re
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------- structures (SDK Kunos, pack 4)
# Les chaînes du SDK sont des « wchar_t » Windows (2 octets, UTF-16) : on les lit en uint16 pour que le
# code soit identique partout, puis _txt() les décode.

PACK = 4


def S(name, fields):
    return type(name, (C.Structure,), {"_pack_": PACK, "_fields_": fields})


f32, i32, u16 = C.c_float, C.c_int32, C.c_uint16


def A(t, n):
    return t * n


def W(n):
    return u16 * n


# Physique : on s'arrête à « localVelocity », la fin commune à toutes les versions d'AC1.
Physics = S(
    "Physics",
    [
        ("packetId", i32),
        ("gas", f32),
        ("brake", f32),
        ("fuel", f32),
        ("gear", i32),
        ("rpms", i32),
        ("steerAngle", f32),
        ("speedKmh", f32),
        ("velocity", A(f32, 3)),
        ("accG", A(f32, 3)),
        ("wheelSlip", A(f32, 4)),
        ("wheelLoad", A(f32, 4)),
        ("wheelsPressure", A(f32, 4)),
        ("wheelAngularSpeed", A(f32, 4)),
        ("tyreWear", A(f32, 4)),
        ("tyreDirtyLevel", A(f32, 4)),
        ("tyreCoreTemperature", A(f32, 4)),
        ("camberRAD", A(f32, 4)),
        ("suspensionTravel", A(f32, 4)),
        ("drs", f32),
        ("tc", f32),
        ("heading", f32),
        ("pitch", f32),
        ("roll", f32),
        ("cgHeight", f32),
        ("carDamage", A(f32, 5)),
        ("numberOfTyresOut", i32),
        ("pitLimiterOn", i32),
        ("abs", f32),
        ("kersCharge", f32),
        ("kersInput", f32),
        ("autoShifterOn", i32),
        ("rideHeight", A(f32, 2)),
        ("turboBoost", f32),
        ("ballast", f32),
        ("airDensity", f32),
        ("airTemp", f32),
        ("roadTemp", f32),
        ("localAngularVel", A(f32, 3)),
        ("finalFF", f32),
        ("performanceMeter", f32),
        ("engineBrake", i32),
        ("ersRecoveryLevel", i32),
        ("ersPowerLevel", i32),
        ("ersHeatCharging", i32),
        ("ersIsCharging", i32),
        ("kersCurrentKJ", f32),
        ("drsAvailable", i32),
        ("drsEnabled", i32),
        ("brakeTemp", A(f32, 4)),
        ("clutch", f32),
        ("tyreTempI", A(f32, 4)),
        ("tyreTempM", A(f32, 4)),
        ("tyreTempO", A(f32, 4)),
        ("isAIControlled", i32),
        ("tyreContactPoint", A(A(f32, 3), 4)),
        ("tyreContactNormal", A(A(f32, 3), 4)),
        ("tyreContactHeading", A(A(f32, 3), 4)),
        ("brakeBias", f32),
        ("localVelocity", A(f32, 3)),
    ],
)

Graphics = S(
    "Graphics",
    [
        ("packetId", i32),
        ("status", i32),
        ("session", i32),
        ("currentTime", W(15)),
        ("lastTime", W(15)),
        ("bestTime", W(15)),
        ("split", W(15)),
        ("completedLaps", i32),
        ("position", i32),
        ("iCurrentTime", i32),
        ("iLastTime", i32),
        ("iBestTime", i32),
        ("sessionTimeLeft", f32),
        ("distanceTraveled", f32),
        ("isInPit", i32),
        ("currentSectorIndex", i32),
        ("lastSectorTime", i32),
        ("numberOfLaps", i32),
        ("tyreCompound", W(33)),
        ("replayTimeMultiplier", f32),
        ("normalizedCarPosition", f32),
        ("carCoordinates", A(f32, 3)),
        ("penaltyTime", f32),
        ("flag", i32),
        ("idealLineOn", i32),
        ("isInPitLane", i32),
        ("surfaceGrip", f32),
        ("mandatoryPitDone", i32),
        ("windSpeed", f32),
        ("windDirection", f32),
    ],
)

Static = S(
    "Static",
    [
        ("smVersion", W(15)),
        ("acVersion", W(15)),
        ("numberOfSessions", i32),
        ("numCars", i32),
        ("carModel", W(33)),
        ("track", W(33)),
        ("playerName", W(33)),
        ("playerSurname", W(33)),
        ("playerNick", W(33)),
        ("sectorCount", i32),
        ("maxTorque", f32),
        ("maxPower", f32),
        ("maxRpm", i32),
        ("maxFuel", f32),
        ("suspensionMaxTravel", A(f32, 4)),
        ("tyreRadius", A(f32, 4)),
        ("maxTurboBoost", f32),
        ("deprecated1", f32),
        ("deprecated2", f32),
        ("penaltiesEnabled", i32),
        ("aidFuelRate", f32),
        ("aidTireRate", f32),
        ("aidMechanicalDamage", f32),
        ("aidAllowTyreBlankets", i32),
        ("aidStability", f32),
        ("aidAutoClutch", i32),
        ("aidAutoBlip", i32),
        ("hasDRS", i32),
        ("hasERS", i32),
        ("hasKERS", i32),
        ("kersMaxJ", f32),
        ("engineBrakeSettingsCount", i32),
        ("ersPowerControllerCount", i32),
        ("trackSPlineLength", f32),
        ("trackConfiguration", W(33)),
        ("ersMaxJ", f32),
        ("isTimedRace", i32),
        ("hasExtraLap", i32),
    ],
)

# Valeurs du SDK
ST_OFF, ST_REPLAY, ST_LIVE, ST_PAUSE = 0, 1, 2, 3
SESS_PRACTICE, SESS_QUALIFY, SESS_RACE, SESS_HOTLAP = 0, 1, 2, 3
FLAG_BLUE, FLAG_YELLOW, FLAG_BLACK, FLAG_WHITE, FLAG_CHECKERED, FLAG_PENALTY = 1, 2, 3, 4, 5, 6

PSI_TO_KPA = 6.894757
# Repère des coordonnées : Apex Radio attend celui de Le Mans Ultimate. Celui d'AC1 peut être inversé (comme AC EVO,
# où l'axe x l'est : sans correction, le spotter dirait « à droite » pour une voiture à gauche). On le détecte tout seul
# avec la position des 4 roues de TA voiture. Mettre True ou False ici force le choix si la détection se trompe.
MIRROR_X = None
MIRROR_FALLBACK = True  # valeur utilisée tant que la détection n'a pas eu assez de mesures
# Usure des pneus : la valeur brute d'AC1 (tyreWear, 100 = neuf) ne baisse que très lentement, alors que le jeu affiche
# un pourcentage qui baisse bien plus vite. Mesure faite sur une séance (BMW Z4 GT3, Imola, 4 tours) :
#   brut 99,435 / 99,329 / 99,276 / 99,210  ->  jeu 92 / 91 / 90 / 89 %
# soit environ 14 points affichés perdus pour 1 point brut perdu. C'est une ESTIMATION : trouvée sur une seule mesure
# proche du neuf, elle est à revérifier sur un relais plus long. TYRE_WEAR_TRUSTED = False la désactive (« je n'ai pas l'info »).
TYRE_WEAR_TRUSTED = True
TYRE_WEAR_LOSS_FACTOR = 14.0
FEED_NAME = "ac1_cars.tsv"
FEED_MAX_AGE = 2.0  # s : au-delà, l'application du jeu est considérée comme arrêtée


# ---------------------------------------------------------------- lecture


def _txt(v) -> str:
    """Chaîne UTF-16 (tableau de uint16) -> str."""
    try:
        raw = bytes(C.string_at(C.addressof(v), C.sizeof(v)))
    except TypeError:
        raw = bytes(v)
    return raw.decode("utf-16-le", "ignore").split("\0", 1)[0].strip()


def _wear(raw: float) -> float:
    """Valeur brute d'usure d'AC1 (100 = neuf) -> part de gomme restante, comme le jeu l'affiche (estimation)."""
    x = float(raw)
    x = x * 100.0 if x <= 1.5 else x
    return min(1.0, max(0.0, 1.0 - TYRE_WEAR_LOSS_FACTOR * (100.0 - x) / 100.0))


def _pct(x: float) -> float:
    """Pourcentage 0..100 ou fraction 0..1 -> fraction 0..1."""
    x = float(x)
    return min(1.0, max(0.0, x / 100.0 if x > 1.5 else x))


class _Page:
    """Une zone de mémoire partagée Windows, ouverte en lecture seule."""

    def __init__(self, name: str) -> None:
        self.name = "Local\\" + name
        self.ptr = None
        self.handle = None

    def open(self) -> bool:
        if self.ptr:
            return True
        if sys.platform != "win32":
            return False
        import ctypes.wintypes as WT

        k32 = C.WinDLL("kernel32", use_last_error=True)
        k32.OpenFileMappingW.restype = WT.HANDLE
        k32.OpenFileMappingW.argtypes = [WT.DWORD, WT.BOOL, WT.LPCWSTR]
        k32.MapViewOfFile.restype = C.c_void_p
        k32.MapViewOfFile.argtypes = [WT.HANDLE, WT.DWORD, WT.DWORD, WT.DWORD, C.c_size_t]
        h = k32.OpenFileMappingW(4, False, self.name)  # FILE_MAP_READ
        if not h:
            return False
        p = k32.MapViewOfFile(h, 4, 0, 0, 0)
        if not p:
            k32.CloseHandle(h)
            return False
        self.handle, self.ptr = h, p
        return True

    def close(self) -> None:
        """Libère la zone : au prochain lancement du jeu, on rouvre la nouvelle (sinon on lirait l'ancienne, figée)."""
        if not self.ptr or sys.platform != "win32":
            self.ptr = self.handle = None
            return
        try:
            import ctypes.wintypes as WT

            k32 = C.WinDLL("kernel32", use_last_error=True)
            k32.UnmapViewOfFile.argtypes = [C.c_void_p]
            k32.CloseHandle.argtypes = [WT.HANDLE]
            k32.UnmapViewOfFile(self.ptr)
            k32.CloseHandle(self.handle)
        except Exception:
            pass
        self.ptr = self.handle = None

    def read(self, cls):
        # les trois structures font moins de 4 Ko : une zone mappée fait toujours au moins une page
        return cls.from_buffer_copy(C.string_at(self.ptr, C.sizeof(cls)))


_AI_LEVEL = re.compile(r"\s*\(\d{1,3}\s*%\)\s*$")


def _driver(name: str) -> str:
    """Les pilotes IA s'appellent « Hayden Collins (100%) » : on enlève le niveau de l'IA, que la radio lirait à voix haute."""
    return _AI_LEVEL.sub("", name).strip()


_ACRONYMS = {"amg", "bmw", "gtr", "gte", "gt", "lmp", "lmh", "dtm", "sls", "rs", "rsr", "gti", "tvr", "mx"}


def _pretty(model: str) -> str:
    """« ks_mercedes_amg_gt3 » -> « Mercedes AMG GT3 » : repli quand le nom complet de la voiture n'est pas connu."""
    words = [w for w in re.split(r"[_\s]+", (model or "").strip()) if w]
    if words and words[0].lower() == "ks":
        words = words[1:]
    out = []
    for w in words:
        out.append(w.upper() if w.lower() in _ACRONYMS or (len(w) <= 4 and any(c.isdigit() for c in w)) else w.capitalize())
    return " ".join(out) or (model or "")


def feed_path() -> Path:
    """Fichier écrit par l'application ApexRadioAC1 (dans le jeu) : positions de toutes les voitures."""
    try:
        import paths

        return Path(paths.LOCAL) / FEED_NAME
    except Exception:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "Apex Radio" / FEED_NAME


class _Cars:
    """Lit le fichier des voitures (ApexRadioAC1). Renvoie None si l'application du jeu n'est pas active."""

    def __init__(self) -> None:
        self.path = feed_path()
        self._t = 0.0
        self._cache = None

    def get(self):
        now = time.time()
        if now - self._t < 0.03:
            return self._cache
        self._t = now
        self._cache = self._parse(now)
        return self._cache

    def _parse(self, now: float):
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError:
            return None
        lines = raw.split("\n")
        # fichier complet = en-tête, voitures, puis « END »
        if len(lines) < 3 or lines[-2].strip() != "END":
            return None
        head = lines[0].split("\t")
        if len(head) < 4 or head[0] != "APEXAC1":
            return None
        try:
            t = float(head[2])
            if abs(now - t) > FEED_MAX_AGE:
                return None
            cars = []
            for ln in lines[1:-2]:
                f = ln.split("\t")
                if len(f) < 12:
                    continue
                cars.append(
                    {
                        "id": int(f[0]),
                        "x": float(f[1]),
                        "z": float(f[2]),
                        "spd": float(f[3]),
                        "f": min(1.0, max(0.0, float(f[4]))),
                        "laps": int(f[5]),
                        "pit": f[6] == "1",
                        "lb": int(f[7]),
                        "best": int(f[8]),
                        "last": int(f[9]),
                        "name": _driver(f[10]),
                        "model": f[11],
                        "disp": f[12].strip() if len(f) > 12 else "",
                    }
                )
        except ValueError:
            return None
        return {"t": t, "cars": cars} if cars else None


def _session(code: int) -> tuple[str, int]:
    if code == SESS_RACE:
        return "course", 10
    if code == SESS_QUALIFY:
        return "qualif", 5
    return "essais", 0  # essais, tour chrono, time attack, drift, drag


def _lvl(v: float) -> int:
    v = float(v)
    v = v / 100.0 if v > 1.5 else v
    return 0 if v < 0.15 else 1 if v < 0.6 else 2


def _lcr(inner, mid, outer) -> list:
    """Températures intérieur / milieu / extérieur d'AC1 rangées de gauche à droite, comme LMU (ce qu'attend l'analyse
    des pneus) : sur une roue gauche l'extérieur est à gauche, sur une roue droite l'intérieur est à gauche.
    Avant (24/12) : rangées intérieur / milieu / extérieur partout, donc conseils de carrossage inversés à gauche."""
    return [
        [float(o), float(m), float(i)] if k % 2 == 0 else [float(i), float(m), float(o)]
        for k, (i, m, o) in enumerate(zip(inner, mid, outer))
    ]


def _tyre_opt(compound: str, wet: bool) -> float:
    """AC1 ne donne pas la température idéale des pneus : valeur usuelle selon le type de gomme."""
    low = (compound or "").lower()
    if wet:
        return 60.0
    if "street" in low or "road" in low or low in ("st", "s1"):
        return 75.0
    return 85.0


class AC1Source:
    """Lecture en direct d'Assetto Corsa (1)."""

    game = "ac1"

    def __init__(self) -> None:
        self.pages = {k: _Page("acpmf_" + k) for k in ("physics", "graphics", "static")}
        self._pkt = None
        self._pkt_t = 0.0
        self._proc = False
        self._proc_t = 0.0
        self._sess_key = None
        self._el = 0.0  # temps de séance (s), avance seulement quand le jeu tourne (pas en pause)
        self._el_t = time.monotonic()
        self._last_laps = 0
        self._stops = 0
        self._was_out = False
        self._was_box = False
        self._opt_said = False
        self._cars = _Cars()
        self._votes = [0, 0]  # mesures du repère : [pas de miroir, miroir]
        self._cars_said = False
        self._disp: dict[str, str] = {}  # modèle -> nom complet (une fois connu, on le garde)

    def _car_name(self, model: str, disp: str = "") -> str:
        """Nom à dire pour une voiture : le nom complet du jeu (« Mercedes-AMG GT3 ») ou, à défaut, l'identifiant mis en forme."""
        if disp:
            self._disp[model] = disp
        return self._disp.get(model) or _pretty(model)

    # ------------------------------------------------------------ détection du jeu
    def _game_running(self) -> bool:
        """acs.exe tourne-t-il ? (la mémoire d'ACC porte le même nom « acpmf_* » : on évite de le confondre)"""
        now = time.time()
        if now - self._proc_t > 5:
            self._proc_t = now
            # 20/12 : liste des programmes par l'API Windows (comme RaceRoom / ACC), pas « tasklist » : lancer un
            # programme toutes les 5 s pendant qu'on roule sur un autre jeu, c'est pour rien
            try:
                from raceroom import game_running

                self._proc = game_running(frozenset({"acs.exe", "acs_x86.exe"}))
            except Exception:
                self._proc = True  # impossible de vérifier : on se fie à la mémoire partagée
        return self._proc

    def _open(self) -> bool:
        return all(p.open() for p in self.pages.values())

    def alive(self) -> bool:
        """AC1 tourne et une séance est chargée."""
        if not self._game_running():
            self.close()
            return False
        if not self._open():
            return False
        try:
            g = self.pages["graphics"].read(Graphics)
        except Exception:
            return False
        now = time.time()
        if g.packetId != self._pkt:
            self._pkt, self._pkt_t = g.packetId, now
        if g.status == ST_PAUSE:
            return True
        return g.status != ST_OFF and now - self._pkt_t < 10

    def close(self) -> None:
        for p in self.pages.values():
            p.close()

    # ------------------------------------------------------------ temps de séance
    def _tick(self, status: int) -> float:
        now = time.monotonic()
        if status == ST_LIVE:
            self._el += min(1.0, now - self._el_t)
        self._el_t = now
        return self._el

    # ------------------------------------------------------------ repère des coordonnées
    def _learn_frame(self, p) -> None:
        """Déduit le sens de l'axe x avec les 4 roues : l'avant de la voiture et sa droite, dans le repère du jeu.
        Le repère de LMU a un produit « avant x droite » négatif ; s'il est positif, il faut inverser x."""
        try:
            cp = [(p.tyreContactPoint[i][0], p.tyreContactPoint[i][2]) for i in range(4)]
        except Exception:
            return
        fx = (cp[0][0] + cp[1][0]) / 2 - (cp[2][0] + cp[3][0]) / 2
        fz = (cp[0][1] + cp[1][1]) / 2 - (cp[2][1] + cp[3][1]) / 2
        rx, rz = cp[1][0] - cp[0][0], cp[1][1] - cp[0][1]
        cr = fx * rz - fz * rx
        if abs(cr) > 0.5 and sum(self._votes) < 2000:
            self._votes[1 if cr > 0 else 0] += 1

    @property
    def mirror(self) -> bool:
        """Faut-il inverser l'axe x des coordonnées pour retrouver le repère d'Apex Radio ?"""
        if MIRROR_X is not None:
            return bool(MIRROR_X)
        if sum(self._votes) >= 20:
            return self._votes[1] > self._votes[0]
        return MIRROR_FALLBACK

    def _xz(self, x: float, z: float) -> tuple[float, float]:
        return (-x if self.mirror else x), z

    # ------------------------------------------------------------ échantillons rapides
    def spot_sample(self) -> dict | None:
        """Ta position et celle des autres voitures (si l'application ApexRadioAC1 tourne dans le jeu)."""
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != ST_LIVE:
            return None
        self._learn_frame(self.pages["physics"].read(Physics))
        x, _, z = g.carCoordinates
        me = self._xz(x, z)
        others = []
        feed = self._cars.get()
        if feed:
            in_lane = bool(g.isInPitLane)
            for c in feed["cars"]:
                if c["id"] == 0 or (c["pit"] and not in_lane):
                    continue  # toi, ou une voiture au stand pendant que tu roules (inutile pour le spotter)
                others.append(self._xz(c["x"], c["z"]))
        return {"me": me, "others": others, "t": self._el}

    def fast_sample(self) -> dict | None:
        """Dynamique de ta voiture (~50 fois/s) pour l'analyse du pilotage. Mêmes clés et unités que LMU."""
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != ST_LIVE:
            return None
        p = self.pages["physics"].read(Physics)
        st = self.pages["static"].read(Static)
        v = max(0.0, float(p.speedKmh) / 3.6)
        alpha, ratio = self._slips(p, st, v)
        core = [float(x) for x in p.tyreCoreTemperature]
        bias = float(p.brakeBias)  # part à l'avant (0,60) ; LMU donne la part à l'arrière
        rh = [float(x) for x in p.rideHeight]
        return {
            "lap": int(g.completedLaps),
            "f": min(1.0, max(0.0, float(g.normalizedCarPosition))),
            "pits": bool(g.isInPitLane),
            "speed": v,
            "lat": float(p.accG[0]) * 9.81,  # AC1 : en g ; LMU : en m/s²
            "steer": float(p.steerAngle),
            "thr": float(p.gas),
            "brk": float(p.brake),
            "alpha": alpha,
            "ratio": ratio,
            "temps": _lcr(p.tyreTempI, p.tyreTempM, p.tyreTempO) if any(p.tyreTempM) else [[t, t, t] for t in core],
            "opt": 85.0,
            "ride": [r / 1000 if r > 1 else r for r in rh],  # mm -> m si besoin
            "tc": float(p.tc),
            "abs": float(p.abs),  # réglages en unités du jeu (0 = la voiture n'a pas l'aide)
            "game": "ac1",
            "bias": (1 - bias) if 0.2 < bias < 0.8 else None,
            "farb": None,
            "rarb": None,
            "btemp": [float(x) for x in p.brakeTemp],
        }

    @staticmethod
    def _slips(p, st, v: float):
        """Glissement longitudinal (vraie valeur, d'après la vitesse des roues) et angle de dérive (estimé)."""
        ratio, alpha = [], []
        for i in range(4):
            r = float(st.tyreRadius[i]) or 0.33
            r = r / 100 if r > 2 else r  # cm -> m si besoin
            w = float(p.wheelAngularSpeed[i])
            ratio.append((w * r - v) / max(v, 1.0) if v > 3 else 0.0)
            ws = abs(float(p.wheelSlip[i]))
            alpha.append(min(0.6, max(0.0, (ws * ws - ratio[-1] ** 2)) ** 0.5 * 0.1))
        return alpha, ratio

    # ------------------------------------------------------------ lecture principale
    def read(self):
        from telemetry import Snapshot

        s = Snapshot()
        if not self.alive():
            return s
        g = self.pages["graphics"].read(Graphics)
        p = self.pages["physics"].read(Physics)
        st = self.pages["static"].read(Static)
        self._learn_frame(p)
        s.connected = True
        s.game = "ac1"
        if g.status not in (ST_LIVE, ST_PAUSE):
            return s
        s.on_track = True
        s.elapsed = self._tick(g.status)

        track = _txt(st.track)
        cfg = _txt(st.trackConfiguration)
        s.track = track + (f" {cfg}" if cfg and cfg.lower() not in ("gp", "default", track.lower()) else "")
        # nom propre à AC1 : la carte, la conso et les records ne se mélangent pas avec les autres jeux
        s.track += " (AC1)"
        model = _txt(st.carModel)
        feed0 = self._cars.get()
        mine0 = next((c for c in feed0["cars"] if c["id"] == 0), None) if feed0 else None
        s.car = self._car_name(model, mine0["disp"] if mine0 else "")
        s.car_class = s.car or "AC1"
        s.session, s.session_code = _session(g.session)
        s.driver = (_txt(st.playerName) + " " + _txt(st.playerSurname)).strip()

        # nouvelle séance ou redémarrage : on remet les compteurs à zéro
        key = (track, cfg, g.session, model)
        laps = max(0, int(g.completedLaps))
        if key != self._sess_key or laps < self._last_laps:
            self._sess_key = key
            self._el = s.elapsed = 0.0
            self._stops = 0
            self._was_out = False
            self._was_box = False
        self._last_laps = laps

        s.game_phase = 8 if g.flag == FLAG_CHECKERED else 5
        s.finish_status = 1 if (g.flag == FLAG_CHECKERED and s.session == "course") else 0

        left = float(g.sessionTimeLeft)
        if s.session == "course" and not st.isTimedRace and g.numberOfLaps > 0:
            s.max_laps = int(g.numberOfLaps)
        elif 0 < left < 86_400_000:
            s.time_left = left / 1000
        elif g.numberOfLaps > 0 and s.session == "course":
            s.max_laps = int(g.numberOfLaps)

        s.laps_done = laps
        s.lap_frac = min(1.0, max(0.0, float(g.normalizedCarPosition)))
        s.last_lap = g.iLastTime / 1000 if 0 < g.iLastTime < 3_600_000 else None
        s.best_lap = g.iBestTime / 1000 if 0 < g.iBestTime < 3_600_000 else None
        lt = g.iCurrentTime / 1000
        s.lap_time = lt if 0 <= lt < 3600 else None
        s.num_cars = max(1, int(st.numCars))
        s.position = min(max(1, int(g.position)), s.num_cars)
        s.class_position = s.position
        s.lap_invalid = False  # AC1 ne dit pas si le tour est valide

        s.fuel = float(p.fuel)
        s.fuel_capacity = float(st.maxFuel)
        s.energy = None
        s.limiter = bool(p.pitLimiterOn)
        s.speed = max(0.0, float(p.speedKmh) / 3.6)

        # pneus et freins (ordre AC1 : avant gauche, avant droit, arrière gauche, arrière droit)
        core = [float(x) for x in p.tyreCoreTemperature]
        surf = [(a + b + c) / 3 for a, b, c in zip(p.tyreTempI, p.tyreTempM, p.tyreTempO)]
        s.tyre_wear = [_wear(x) for x in p.tyreWear]
        s.wear_ok = TYRE_WEAR_TRUSTED
        if not TYRE_WEAR_TRUSTED or not any(s.tyre_wear):
            s.tyre_wear = [1.0] * 4  # « inconnu » : pas d'alerte, pas de prévision d'usure
        s.tyre_temp = core
        s.tyre_inner_temp = [float(x) for x in p.tyreTempI] if any(p.tyreTempI) else core
        s.tyre_carcass_temp = core
        s.tyre_surface_temp = surf if any(surf) else core
        s.tyre_pressure = [float(x) * PSI_TO_KPA for x in p.wheelsPressure]
        s.brake_temp = [float(x) for x in p.brakeTemp]
        s.compound = _txt(g.tyreCompound)
        low = s.compound.lower()
        s.wet_tyres = any(k in low for k in ("wet", "rain", "pluie", "inter"))
        s.tyre_opt = _tyre_opt(s.compound, s.wet_tyres)
        if not self._opt_said:
            self._opt_said = True
            print(f"  AC1 pneus « {s.compound} » : température idéale retenue {s.tyre_opt:.0f} °C")

        # stands
        in_lane = bool(g.isInPitLane)
        in_box = bool(g.isInPit)
        s.in_pits = in_lane or in_box
        s.pit_state = 3 if in_box else 2 if in_lane else 0
        if not in_lane:
            self._was_out = True
        if in_box and not self._was_box and self._was_out:
            self._stops += 1
            self._was_out = False
        self._was_box = in_box
        s.pit_stops = self._stops

        # météo et drapeaux
        s.air_temp = float(p.airTemp)
        s.track_temp = float(p.roadTemp)
        s.yellow = g.flag == FLAG_YELLOW
        s.blue = g.flag == FLAG_BLUE
        s.penalties = 1 if g.flag == FLAG_BLACK else 0
        s.pen_warning = g.flag == FLAG_PENALTY

        s.track_len = float(st.trackSPlineLength)

        # dégâts : AC1 en donne 5 (avant, arrière, gauche, droite, centre) ; Apex attend 0/1/2 sur 8 zones
        d = [float(x) for x in p.carDamage]
        s.dents = [_lvl(d[0]), _lvl(d[3]), _lvl(d[1]), _lvl(d[2]), _lvl(d[4]), 0, 0, 0]

        bias = float(p.brakeBias)
        s.car_state = {"limiter": bool(p.pitLimiterOn), "rpm": int(p.rpms), "bias": round(100 * bias, 1) if 0 < bias < 1 else None}

        # les voitures : ta voiture seule, ou tout le plateau si l'application ApexRadioAC1 tourne dans le jeu
        x, _, z = g.carCoordinates
        mx, mz = self._xz(x, z)
        feed = self._cars.get()
        if not feed:
            s.cars.append(
                {
                    "x": mx,
                    "z": mz,
                    "id": 0,
                    "spd": s.speed,
                    "off": False,
                    "f": s.lap_frac,
                    "s": 0,
                    "c": 0,
                    "cls": s.car_class,
                    "p": s.position,
                    "me": True,
                    "pits": s.in_pits,
                    "rel": "",
                    "best": s.best_lap,
                    "name": s.driver,
                }
            )
            return s
        if not self._cars_said:
            self._cars_said = True
            print(f"  AC1 : {len(feed['cars'])} voitures reçues de l'application ApexRadioAC1 (spotter et écarts actifs)")
        self._field(s, feed, (mx, mz))
        return s

    def _field(self, s, feed: dict, me_xz: tuple[float, float]) -> None:
        """Classement, écarts et rivaux à partir des positions de toutes les voitures."""
        cars = feed["cars"]
        s.num_cars = max(s.num_cars, len(cars))
        # place dans le classement du jeu (1 = premier ; certaines versions comptent à partir de 0)
        shift = 1 if min((c["lb"] for c in cars), default=1) <= 0 else 0
        ref = s.best_lap or s.last_lap
        my_prog = s.laps_done + s.lap_frac
        rows = []
        for c in cars:
            mine = c["id"] == 0
            f = s.lap_frac if mine else c["f"]
            pits = bool(c["pit"]) and not mine
            x, z = me_xz if mine else self._xz(c["x"], c["z"])
            best = c["best"] / 1000 if 0 < c["best"] < 3_600_000 else None
            last = c["last"] / 1000 if 0 < c["last"] < 3_600_000 else None
            place = (c["lb"] + shift) if (c["lb"] > 0 or shift) else 0
            if mine and place <= 0:
                place = s.position
            rows.append(
                {
                    "x": x,
                    "z": z,
                    "id": c["id"],
                    "spd": c["spd"],
                    "off": False,
                    "f": f,
                    "s": 0,
                    "c": 0,
                    "cls": s.car_class,
                    "p": place,
                    "me": mine,
                    "pits": pits,
                    "rel": "",
                    "best": best,
                    "name": s.driver if mine else c["name"],
                    "dnf": False,
                    "laps": (s.laps_done if mine else c["laps"]) + f,
                    "last": s.last_lap if mine else last,
                    "car": self._car_name(c["model"], c["disp"]),
                }
            )
        s.cars = rows

        L = s.track_len or 0
        if ref and L and not s.in_pits:
            ahead, behind = [], []
            for r in rows:
                if r["me"] or r["pits"]:
                    continue
                d = (r["f"] - s.lap_frac) % 1
                (ahead if d < 0.5 else behind).append(d * ref if d < 0.5 else (1 - d) * ref)
            s.gap_ahead = min(ahead) if ahead else None
            s.gap_behind = min(behind) if behind else None

        if s.session != "course":
            return
        same = sorted((r for r in rows if r["p"] > 0), key=lambda r: r["p"])
        me_k = next((k for k, r in enumerate(same) if r["me"]), None)
        if me_k is None:
            return

        def gap(r) -> float | None:
            """Écart en secondes (> 0 : devant toi), avec la progression dans la course et ton temps au tour."""
            if not ref:
                return None
            d = r["laps"] - my_prog
            return d * ref if abs(d) < 1 else None

        def other(r) -> dict:
            return {
                "name": r["name"],
                "car": r["car"],
                "laps": int(r["laps"]),
                "place": r["p"],
                "last_lap": r["last"],
                "sectors": None,
                "in_pits": r["pits"],
            }

        for k, r in enumerate(same):
            if r["me"]:
                continue
            o = other(r)
            o["cpos"] = k + 1
            o["gap"] = gap(r)
            o["laps_diff"] = int(r["laps"] - my_prog) if abs(r["laps"] - my_prog) >= 1 else 0
            o["best"] = r["best"]
            o["id"] = r["id"]
            s.rivals.append(o)
        if me_k > 0:
            a = same[me_k - 1]
            s.ahead = dict(other(a), cpos=me_k)
            a["rel"] = "ahead"
            g_a = gap(a)
            s.gap_class_ahead = g_a if g_a and g_a > 0 else None
        if me_k + 1 < len(same):
            b = same[me_k + 1]
            s.behind = dict(other(b), cpos=me_k + 2)
            b["rel"] = "behind"
            g_b = gap(b)
            s.gap_class_behind = -g_b if g_b and g_b < 0 else None
