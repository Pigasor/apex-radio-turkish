"""
Lecture des données d'Assetto Corsa EVO (mémoire partagée officielle "acevo_pmf_*", Kunos v0.6+).

ACEvoSource renvoie le même Snapshot que LMUSource : le reste d'Apex Radio (stratégie essence,
alertes, radio, carte, spotter) fonctionne sans savoir de quel jeu viennent les données.

Ce que AC EVO ne donne pas (et qu'on calcule ou qu'on laisse vide) :
- les écarts devant / derrière : calculés à partir de la position des voitures sur la piste ;
- le nom, les tours et les chronos des autres pilotes : inconnus ;
- l'usure des pneus : toujours à 0 dans le jeu, on considère les pneus neufs ;
- le menu des stands : ne se pilote pas (PitCrew est désactivé hors LMU).
"""

from __future__ import annotations

import ctypes as C
import math
import sys
import time

# ---------------------------------------------------------------- structures (doc Kunos, pack 4)
# D'après la documentation officielle Kunos (ACE_SharedFileOut, v. 0.6) :
# en-tête C avec "#pragma pack(4)".

PACK = 4


def S(name, fields, pack=PACK):
    return type(name, (C.Structure,), {"_pack_": pack, "_fields_": fields})


f32, i32, u32, i16, u16, i8, u8, u64, b = (
    C.c_float,
    C.c_int32,
    C.c_uint32,
    C.c_int16,
    C.c_uint16,
    C.c_int8,
    C.c_uint8,
    C.c_uint64,
    C.c_bool,
)


def A(t, n):
    return t * n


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
        ("P2PActivations", i32),
        ("P2PStatus", i32),
        ("currentMaxRpm", i32),
        ("mz", A(f32, 4)),
        ("fx", A(f32, 4)),
        ("fy", A(f32, 4)),
        ("slipRatio", A(f32, 4)),
        ("slipAngle", A(f32, 4)),
        ("tcinAction", i32),
        ("absInAction", i32),
        ("suspensionDamage", A(f32, 4)),
        ("tyreTemp", A(f32, 4)),
        ("waterTemp", f32),
        ("brakeTorque", A(f32, 4)),
        ("frontBrakeCompound", i32),
        ("rearBrakeCompound", i32),
        ("padLife", A(f32, 4)),
        ("discLife", A(f32, 4)),
        ("ignitionOn", i32),
        ("starterEngineOn", i32),
        ("isEngineRunning", i32),
        ("kerbVibration", f32),
        ("slipVibrations", f32),
        ("roadVibrations", f32),
        ("absVibrations", f32),
    ],
)

Tyre = S(
    "Tyre",
    [
        ("slip", f32),
        ("lock", b),
        ("pressure", f32),
        ("tempC", f32),
        ("brakeTempC", f32),
        ("brakePressure", f32),
        ("tempLeft", f32),
        ("tempCenter", f32),
        ("tempRight", f32),
        ("compoundFront", A(C.c_char, 33)),
        ("compoundRear", A(C.c_char, 33)),
        ("normPressure", f32),
        ("normTempLeft", f32),
        ("normTempCenter", f32),
        ("normTempRight", f32),
        ("normBrakeTemp", f32),
        ("normTempCore", f32),
        ("_pad", A(u8, 128)),
    ],
)
Damage = S(
    "Damage",
    [
        ("front", f32),
        ("rear", f32),
        ("left", f32),
        ("right", f32),
        ("center", f32),
        ("suspLF", f32),
        ("suspRF", f32),
        ("suspLR", f32),
        ("suspRR", f32),
        ("_pad", A(u8, 92)),
    ],
)
PitInfo = S(
    "PitInfo",
    [
        ("damage", i8),
        ("fuel", i8),
        ("tyresLF", i8),
        ("tyresRF", i8),
        ("tyresLR", i8),
        ("tyresRR", i8),
        ("_pad", A(u8, 58)),
    ],
)
Electronics = S(
    "Electronics",
    [
        ("tcLevel", i8),
        ("tcCutLevel", i8),
        ("absLevel", i8),
        ("escLevel", i8),
        ("ebbLevel", i8),
        ("brakeBias", f32),
        ("engineMapLevel", i8),
        ("turboLevel", f32),
        ("ersDeploymentMap", i8),
        ("ersRechargeMap", f32),
        ("ersHeatCharging", b),
        ("ersOvertake", b),
        ("drsOpen", b),
        ("diffPower", i8),
        ("diffCoast", i8),
        ("frontBump", i8),
        ("frontRebound", i8),
        ("rearBump", i8),
        ("rearRebound", i8),
        ("ignitionOn", b),
        ("pitLimiterOn", b),
        ("performanceMode", i8),
        ("_pad", A(u8, 88)),
    ],
)
Instr = S(
    "Instr",
    [
        ("mainLight", i8),
        ("specialLight", i8),
        ("cockpitLight", i8),
        ("wiper", i8),
        ("rainLights", b),
        ("dirLeft", b),
        ("dirRight", b),
        ("flashing", b),
        ("warning", b),
        ("display", i8),
        ("displayPage", A(i8, 16)),
        ("headlights", b),
        ("_pad", A(u8, 101)),
    ],
)
Session = S(
    "Session",
    [
        ("phaseName", A(C.c_char, 33)),
        ("timeLeft", A(C.c_char, 15)),
        ("timeLeftMs", i32),
        ("waitTime", A(C.c_char, 15)),
        ("totalLap", i32),
        ("currentLap", i32),
        ("lightsOn", i32),
        ("lightsMode", i32),
        ("lapLengthKm", f32),
        ("endSessionFlag", i32),
        ("timeToNextSession", A(C.c_char, 15)),
        ("disconnected", b),
        ("restartSeason", b),
        ("uiEnableDrive", b),
        ("uiEnableSetup", b),
        ("readyBlinking", b),
        ("waitingPlayers", b),
        ("_pad", A(u8, 143)),
    ],
)
Timing = S(
    "Timing",
    [
        ("currentLaptime", A(C.c_char, 15)),
        ("deltaCurrent", A(C.c_char, 15)),
        ("deltaCurrentP", i32),
        ("lastLaptime", A(C.c_char, 15)),
        ("deltaLast", A(C.c_char, 15)),
        ("deltaLastP", i32),
        ("bestLaptime", A(C.c_char, 15)),
        ("idealLaptime", A(C.c_char, 15)),
        ("totalTime", A(C.c_char, 15)),
        ("isInvalid", b),
        ("_pad", A(u8, 138)),
    ],
)
Assists = S(
    "Assists",
    [
        ("autoGear", u8),
        ("autoBlip", u8),
        ("autoClutch", u8),
        ("autoClutchStart", u8),
        ("manualIgnition", u8),
        ("autoPitLimiter", u8),
        ("standingStart", u8),
        ("autoSteer", f32),
        ("arcadeStability", f32),
        ("_pad", A(u8, 48)),
    ],
)


def graphics_fields():
    return [
        ("packetId", i32),
        ("status", i32),
        ("focusedCarIdA", u64),
        ("focusedCarIdB", u64),
        ("playerCarIdA", u64),
        ("playerCarIdB", u64),
        ("rpm", u16),
        ("rpmLimiter", b),
        ("changeUp", b),
        ("changeDown", b),
        ("tcActive", b),
        ("absActive", b),
        ("escActive", b),
        ("launchActive", b),
        ("ignitionOn", b),
        ("engineRunning", b),
        ("kersCharging", b),
        ("wrongWay", b),
        ("drsAvailable", b),
        ("batteryCharging", b),
        ("maxKjLap", b),
        ("maxChargeKjLap", b),
        ("speedKmh", i16),
        ("speedMph", i16),
        ("speedMs", i16),
        ("pitSpeedingDelta", f32),
        ("gear", i16),
        ("rpmPercent", f32),
        ("gasPercent", f32),
        ("brakePercent", f32),
        ("handbrakePercent", f32),
        ("clutchPercent", f32),
        ("steeringPercent", f32),
        ("ffbStrength", f32),
        ("carFfbMult", f32),
        ("waterTempPercent", f32),
        ("waterPressure", f32),
        ("fuelPressure", f32),
        ("waterTempC", i8),
        ("airTempC", i8),
        ("oilTempC", f32),
        ("oilPressure", f32),
        ("exhaustTempC", f32),
        ("gX", f32),
        ("gY", f32),
        ("gZ", f32),
        ("turboBoost", f32),
        ("turboBoostLevel", f32),
        ("turboBoostPerc", f32),
        ("steerDegrees", i32),
        ("currentKm", f32),
        ("totalKm", u32),
        ("totalDrivingTime", u32),
        ("todH", i32),
        ("todM", i32),
        ("todS", i32),
        ("deltaTimeMs", i32),
        ("currentLapTimeMs", i32),
        ("predictedLapTimeMs", i32),
        ("fuelL", f32),
        ("fuelPercent", f32),
        ("fuelLPerKm", f32),
        ("kmPerFuelL", f32),
        ("torque", f32),
        ("bhp", i32),
        ("tyreLF", Tyre),
        ("tyreRF", Tyre),
        ("tyreLR", Tyre),
        ("tyreRR", Tyre),
        ("npos", f32),
        ("kersChargePerc", f32),
        ("kersCurrentPerc", f32),
        ("controlLockTime", f32),
        ("damage", Damage),
        ("carLocation", i32),
        ("pitInfo", PitInfo),
        ("fuelUsed", f32),
        ("fuelPerLapA", f32),
        ("lapsPossible", f32),
        ("batteryTemp", f32),
        ("batteryVoltage", f32),
        ("instFuelLPerKm", f32),
        ("instKmPerL", f32),
        ("gearRpmWindow", f32),
        ("instr", Instr),
        ("instrMin", Instr),
        ("instrMax", Instr),
        ("elec", Electronics),
        ("elecMin", Electronics),
        ("elecMax", Electronics),
        ("elecModifiable", Electronics),
        ("totalLapCount", i32),
        ("position", u32),
        ("totalDrivers", u32),
        ("lastLapMs", i32),
        ("bestLapMs", i32),
        ("flag", i32),
        ("globalFlag", i32),
        ("maxGears", u32),
        ("engineType", i32),
        ("hasKers", b),
        ("isLastLap", b),
        ("perfModeName", A(C.c_char, 33)),
        ("diffCoastRaw", f32),
        ("diffPowerRaw", f32),
        ("raceCutGainedMs", i32),
        ("distanceToDeadline", i32),
        ("raceCutDelta", f32),
        ("session", Session),
        ("timing", Timing),
        ("ping", i32),
        ("latency", i32),
        ("cpu", i32),
        ("cpuAvg", i32),
        ("qos", i32),
        ("qosAvg", i32),
        ("fps", i32),
        ("fpsAvg", i32),
        ("driverName", A(C.c_char, 33)),
        ("driverSurname", A(C.c_char, 33)),
        ("carModel", A(C.c_char, 33)),
        ("inPitBox", b),
        ("inPitLane", b),
        ("validLap", b),
        ("carCoords", A(A(f32, 3), 60)),
        ("gapAhead", f32),
        ("gapBehind", f32),
        ("activeCars", u8),
        ("fuelPerLap", f32),
        ("fuelEstimatedLaps", f32),
        ("assists", Assists),
        ("maxFuel", f32),
        ("maxTurboBoost", f32),
        ("singleCompound", b),
        ("carIds", A(A(u64, 2), 60)),
    ]


Graphics = S("Graphics", graphics_fields())

Static = S(
    "Static",
    [
        ("smVersion", A(C.c_char, 15)),
        ("acEvoVersion", A(C.c_char, 15)),
        ("session", i32),
        ("sessionName", A(C.c_char, 33)),
        ("eventId", u8),
        ("sessionId", u8),
        ("startingGrip", i32),
        ("ambientC", f32),
        ("groundC", f32),
        ("staticWeather", b),
        ("timedRace", b),
        ("online", b),
        ("numberOfSessions", i32),
        ("nation", A(C.c_char, 33)),
        ("longitude", f32),
        ("latitude", f32),
        ("track", A(C.c_char, 33)),
        ("trackConfig", A(C.c_char, 33)),
        ("trackLengthM", f32),
    ],
)


# ---------------------------------------------------------------- lecture


def _txt(v) -> str:
    if isinstance(v, bytes):
        return v.split(b"\0", 1)[0].decode("utf-8", "replace").strip()
    return str(v)


PSI_TO_KPA = 6.894757


def _tyre_line(acc: dict) -> str:
    """« AC EVO pneus, tour 3 : I/M/O AVG 0/0/0 … | G/C/D AVG 80/84/88 … » (moyennes du tour, en °C)."""
    n = max(1, acc["n"])

    def zones(rows):
        return " ".join(f"{w} " + "/".join(f"{v / n:.0f}" for v in r) for w, r in zip("AVG AVD ARG ARD".split(), rows))

    return f"  AC EVO pneus, tour {acc['lap']} : I/M/O {zones(acc['imo'])} | G/C/D {zones(acc['lcr'])}"


class _Page:
    """Une zone de mémoire partagée Windows, ouverte en lecture seule."""

    def __init__(self, name: str) -> None:
        self.name = "Local\\" + name
        self.ptr = None

    def open(self) -> bool:
        if self.ptr:
            return True
        import ctypes.wintypes as W

        k32 = C.WinDLL("kernel32", use_last_error=True)
        k32.OpenFileMappingW.restype = W.HANDLE
        k32.OpenFileMappingW.argtypes = [W.DWORD, W.BOOL, W.LPCWSTR]
        k32.MapViewOfFile.restype = C.c_void_p
        k32.MapViewOfFile.argtypes = [W.HANDLE, W.DWORD, W.DWORD, W.DWORD, C.c_size_t]
        h = k32.OpenFileMappingW(4, False, self.name)  # FILE_MAP_READ
        if not h:
            return False
        p = k32.MapViewOfFile(h, 4, 0, 0, 0)
        if not p:
            return False
        self.ptr = p
        return True

    def read(self, cls):
        return cls.from_buffer_copy(C.string_at(self.ptr, C.sizeof(cls)))


PIT_CELL = 6.0  # m : taille des cases de la zone des stands apprise sur tes passages
# 30/12 (Discord AC EVO : « le spotter détecte les voitures au stand, annoncées comme voitures arrêtées ») :
# une voiture à plus de 13 m de ta trajectoire n'est pas sur la piste (voie des stands le long de la ligne droite,
# garages, ou hors piste) : elle n'est pas « arrêtée sur la piste »
OFF_LINE = 13.0
SPOT_MIN_SPEED = 8.0  # m/s : une voiture plus lente (au garage, arrêtée) n'est pas annoncée par le spotter


def _xz(c) -> tuple[float, float]:
    """Coordonnées AC EVO -> repère d'Apex Radio (celui de LMU). L'axe x d'AC EVO est inversé :
    sans ça, le spotter annonçait « à droite » pour une voiture à gauche."""
    return -c[0], c[2]


class TrackLine:
    """Tracé appris sur tes propres tours : position (x, z) -> progression dans le tour (0..1).
    Sert à placer les autres voitures, dont AC EVO ne donne que les coordonnées."""

    N = 400

    def __init__(self) -> None:
        self.pts: list = [None] * self.N
        self.track = ""

    def reset(self, track: str) -> None:
        self.pts = [None] * self.N
        self.track = track

    def learn(self, x: float, z: float, f: float) -> None:
        if 0 <= f < 1:
            self.pts[int(f * self.N) % self.N] = (x, z)

    def ready(self) -> bool:
        return sum(1 for p in self.pts if p) > self.N * 0.6

    def where(self, x: float, z: float) -> float | None:
        return self.where_d(x, z)[0]

    def where_d(self, x: float, z: float) -> tuple[float | None, float]:
        """(progression dans le tour, distance en m à ta trajectoire)."""
        best, bf = None, None
        for i, p in enumerate(self.pts):
            if p:
                d = (p[0] - x) ** 2 + (p[1] - z) ** 2
                if best is None or d < best:
                    best, bf = d, (i + 0.5) / self.N
        if best is None or best > 60**2:  # trop loin du tracé (voie des stands, garage…)
            return None, 999.0
        return bf, math.sqrt(best)


def freeroam(session_name: str, track: str = "", config: str = "") -> bool:
    """Mode free roam (monde ouvert) d'AC EVO, reconnu à son nom. « Free Practice » reste des essais."""
    n = f"{session_name} {track} {config}".lower()
    if "roam" in n or "open world" in n or "openworld" in n or "open_world" in n:
        return True
    return "free" in n and "practice" not in n and "pratique" not in n


def _session(name: str, code: int) -> tuple[str, int]:
    n = name.lower()
    if "race" in n or "course" in n or code == 1:
        return "course", 10
    if "qual" in n:
        return "qualif", 5
    if "warm" in n:
        return "warmup", 9
    return "essais", 0


def _phase(name: str) -> int:
    """Phase AC EVO -> code de phase LMU utilisé par Apex Radio (5 = vert, 8 = terminée)."""
    n = name.lower()
    if not n:
        return 0
    if n.startswith("start") or "countdown" in n or "formation" in n:
        return 4
    if "ended" in n or "pitbox" in n or "finish" in n or "results" in n:
        return 8
    return 5


class ACEvoSource:
    """Lecture en direct d'Assetto Corsa EVO."""

    game = "acevo"
    PLACE_TOL = 0  # écart toléré entre notre classement calculé et la place donnée par le jeu

    def __init__(self) -> None:
        self.pages = {k: _Page("acevo_pmf_" + k) for k in ("physics", "graphics", "static")}
        self.line = TrackLine()
        self._pkt = None
        self._pkt_t = 0.0
        self._t0 = time.monotonic()
        self._sess_key = None
        self._raw_seen = None
        self._run = 0  # courses relancées dans la même séance (« Recommencer ») : chacune est une nouvelle course
        self._laps_seen = 0
        self._phase_seen = None
        self._finished = False  # tu as passé le damier de cette course
        self._roam_said = False
        self._prev = {}  # dernière position de chaque voiture (vitesse)
        self._stops = 0
        self._was_box = False
        self._last_spd = {}
        self._prog = {}  # course : progression cumulée de chaque voiture (tours + fraction), pour le classement
        self._tyre_acc = None  # moyennes du tour des 3 zones de chaque pneu (journal, voir _tyre_log)

    def _open(self) -> bool:
        return sys.platform == "win32" and all(p.open() for p in self.pages.values())

    def alive(self) -> bool:
        """Le jeu tourne et une séance est chargée (la mémoire reste après la fermeture : on vérifie que ça bouge)."""
        if not self._open():
            return False
        try:
            g = self.pages["graphics"].read(Graphics)
        except Exception:
            return False
        now = time.time()
        if g.packetId != self._pkt:
            self._pkt, self._pkt_t = g.packetId, now
        return g.status != 0 and now - self._pkt_t < 10

    def close(self) -> None:
        pass

    @staticmethod
    def _car_key(g, i):
        return (g.carIds[i][0], g.carIds[i][1]) if i < 60 else i

    def _in_pit_zone(self, x: float, z: float) -> bool:
        """La voiture est-elle là où tu es passé aux stands (case de 6 m, et ses voisines) ?"""
        cells = getattr(self, "pit_cells", None)
        if not cells:
            return False
        cx, cz = round(x / PIT_CELL), round(z / PIT_CELL)
        return any((cx + a, cz + b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1))

    def _player_index(self, g) -> int | None:
        me = (g.playerCarIdA, g.playerCarIdB)
        for i in range(60):
            if (g.carIds[i][0], g.carIds[i][1]) == me and (me[0] or me[1]):
                return i
        return None

    def _roam_trace(self, g) -> None:
        """Free roam : la position de la voiture dans le journal toutes les 15 s (28/12 : on regarde si un GPS à la voix
        est faisable, idée d'un joueur). Rien d'autre n'est fait dans ce mode."""
        now = time.monotonic()
        if now - getattr(self, "_roam_t", -1e9) < 15:
            return
        self._roam_t = now
        try:
            pi = self._player_index(g)
            if pi is None:
                print("  AC EVO free roam : pas de voiture du joueur trouvée")
                return
            x, y, z = g.carCoords[pi]
            print(f"  AC EVO free roam : position x={x:.1f} y={y:.1f} z={z:.1f}, voitures {int(g.activeCars)}, état {int(g.status)}")
        except Exception as e:
            print(f"  AC EVO free roam : position illisible ({e!r})")

    def spot_sample(self) -> dict | None:
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != 2:
            return None
        pi = self._player_index(g)
        if pi is None:
            return None
        n = max(1, int(g.activeCars))
        mx, mz = _xz(g.carCoords[pi])
        if not (g.inPitLane or g.carLocation in (1, 2, 3)):
            self.line.learn(mx, mz, float(g.npos))  # apprend le tracé ~25 fois/s
        now = time.monotonic()
        if g.inPitLane or g.carLocation in (1, 2, 3):
            return None  # toi aux stands : personne à annoncer (les voitures dans leur garage à côté de toi)
        prev = self.__dict__.setdefault("_sprev", {})
        ids, others = [], []
        for i in range(min(n, 60)):
            if i == pi:
                continue
            o = _xz(g.carCoords[i])
            p = prev.get(i)
            prev[i] = (o[0], o[1], now)
            if p and now - p[2] > 0.01:
                if math.hypot(o[0] - p[0], o[1] - p[1]) / (now - p[2]) < SPOT_MIN_SPEED:
                    continue  # à l'arrêt ou presque : au garage, dans la voie des stands, ou arrêtée (dite ailleurs)
            ids.append(i)
            others.append(o)
        # radar : un identifiant par voiture, pour voir celles qui arrivent vite derrière (pas de cap des autres ici)
        cars = [{"id": i, "x": o[0], "z": o[1]} for i, o in zip(ids, others)]
        return {"me": (mx, mz), "others": others, "t": time.monotonic() - self._t0, "cars": cars}

    def _tyre_log(self, lap: int, speed: float, pits: bool, imo: list, lcr: list) -> None:
        """Une ligne par tour dans le journal : la moyenne des 3 zones de chaque pneu, telles que le jeu les donne
        (physique : intérieur / milieu / extérieur ; graphique : gauche / centre / droite). Sert à savoir dans quel sens
        les lire avant d'en tirer des conseils de carrossage et de pression (24/12)."""
        acc = self._tyre_acc
        if acc is None or acc["lap"] != lap:
            if acc and acc["n"] >= 100:
                print(_tyre_line(acc))
            acc = self._tyre_acc = {"lap": lap, "n": 0, "imo": [[0.0] * 3 for _ in range(4)], "lcr": [[0.0] * 3 for _ in range(4)]}
        if pits or speed < 15:
            return
        acc["n"] += 1
        for k in range(4):
            for j in range(3):
                acc["imo"][k][j] += imo[k][j]
                acc["lcr"][k][j] += lcr[k][j]

    def fast_sample(self) -> dict | None:
        """Dynamique de ta voiture (~50 fois/s) pour l'analyse du pilotage : blocages, patinage, sous/survirage.
        Mêmes clés et mêmes unités que LMU (voir telemetry.dynamics_sample)."""
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != 2:
            return None
        p = self.pages["physics"].read(Physics)
        core = [float(x) for x in p.tyreCoreTemperature]
        self._tyre_log(
            int(g.totalLapCount),
            float(p.speedKmh) / 3.6,
            bool(g.inPitLane),
            [(float(a), float(b), float(c)) for a, b, c in zip(p.tyreTempI, p.tyreTempM, p.tyreTempO)],
            [(float(t.tempLeft), float(t.tempCenter), float(t.tempRight)) for t in (g.tyreLF, g.tyreRF, g.tyreLR, g.tyreRR)],
        )
        bias = float(p.brakeBias)  # part à l'avant (0,62) ; LMU donne la part à l'arrière
        return {
            "lap": int(g.totalLapCount),
            "f": min(1.0, max(0.0, float(g.npos))),
            "pits": bool(g.inPitLane) or int(g.carLocation) in (1, 2, 3),
            "speed": max(0.0, float(p.speedKmh) / 3.6),
            "lat": float(p.accG[0]) * 9.81,  # AC EVO : en g ; LMU : en m/s²
            "steer": float(p.steerAngle),
            "thr": float(p.gas),
            "brk": float(p.brake),
            "alpha": [abs(float(x)) for x in p.slipAngle],  # radians, comme LMU
            "ratio": [float(x) for x in p.slipRatio],  # négatif = roue qui bloque, comme LMU
            # AC EVO ne donne pas la température intérieur/milieu/extérieur : on prend le cœur du pneu partout
            "temps": [[t, t, t] for t in core],
            "opt": 85.0,
            "ride": [float(p.rideHeight[0]) / 1000, float(p.rideHeight[1]) / 1000],  # mm -> m
            "tc": float(g.elec.tcLevel),
            "abs": float(g.elec.absLevel),
            "bias": (1 - bias) if 0.2 < bias < 0.8 else None,
            "farb": None,
            "rarb": None,
            "btemp": [float(x) for x in p.brakeTemp],
        }

    def read(self):
        from telemetry import Snapshot

        s = Snapshot()
        if not self.alive():
            return s
        g = self.pages["graphics"].read(Graphics)
        p = self.pages["physics"].read(Physics)
        st = self.pages["static"].read(Static)
        s.connected = True
        s.game = "acevo"
        if g.status not in (2, 3):
            return s
        sname0, track0, cfg0 = _txt(st.sessionName), _txt(st.track), _txt(st.trackConfig)
        raw = (sname0, int(st.session), track0, cfg0)
        if raw != self._raw_seen:
            self._raw_seen = raw
            # nom exact de la séance dans le journal : sert à reconnaître les modes d'AC EVO (free roam, 10/12)
            print(f"  AC EVO : séance « {sname0} » (code {st.session}), lieu « {track0} » / « {cfg0} »")
        if freeroam(sname0, track0, cfg0):
            # balade en monde ouvert : pas de tour, pas de course, rien à dire. Apex attend comme hors piste
            if not self._roam_said:
                self._roam_said = True
                print("  AC EVO : free roam (balade), Apex se met en pause")
            s.freeroam = True
            self._roam_trace(g)
            return s
        self._roam_said = False
        s.on_track = True

        track = _txt(st.track)
        cfg = _txt(st.trackConfig)
        s.track = track + (f" {cfg}" if cfg and cfg.lower() not in ("gp", "default", track.lower()) else "")
        # nom propre à AC EVO : la carte, la conso et les records ne se mélangent pas avec le Monza de LMU
        s.track += " (AC EVO)"
        s.car = _txt(g.carModel)
        s.car_class = s.car or "AC EVO"
        sname = _txt(st.sessionName)
        s.session, s.session_code = _session(sname, st.session)
        phase_name = _txt(g.session.phaseName)
        s.game_phase = _phase(phase_name)
        if phase_name != self._phase_seen:
            self._phase_seen = phase_name  # nom exact de la phase dans le journal (grille, départ, fin…)
            print(f"  AC EVO : phase « {phase_name} »")

        key = (track, sname, st.sessionId, st.eventId)
        if key != self._sess_key:
            self._sess_key = key
            self._laps_seen = 0
            self._finished = False
            self._t0 = time.monotonic()
            self._stops = 0
            self._prev.clear()
            self._prog.clear()
            self._opt_said = False
            # 27/12 (Laurent, Brands Hatch Indy puis GP) : comparé au nom sans la configuration, le tracé appris sur
            # Indy servait encore sur le GP : les autres voitures étaient mal placées et la carte était fausse
            if self.line.track != s.track:
                self.line.reset(s.track)
                self.pit_cells = set()
        s.elapsed = time.monotonic() - self._t0

        ms = g.session.timeLeftMs
        if s.session == "course" and g.session.totalLap > 0:
            # course de 4 tours annoncée « 12 minutes, environ 6 tours » (20/11) : timedRace était vrai
            s.max_laps = int(g.session.totalLap)
        elif st.timedRace or s.session != "course":
            if "overtime" in phase_name.lower():
                s.time_left = 0.0
            elif ms > 0:
                s.time_left = ms / 1000
        elif g.session.totalLap > 0:
            s.max_laps = int(g.session.totalLap)

        s.laps_done = max(0, int(g.totalLapCount))
        if s.session == "course" and s.laps_done < self._laps_seen:
            # 26/12 : deux courses de suite à Brands Hatch, la 2e sans briefing ni départ (même séance pour le jeu)
            self._run += 1
            self._finished = False
            self._t0 = time.monotonic()
            self._stops = 0
            self._prev.clear()
            self._prog.clear()
            s.elapsed = 0.0
            print(f"  AC EVO : course relancée (n° {self._run + 1} dans cette séance)")
        self._laps_seen = s.laps_done
        s.session_code += 100 * self._run  # clé de course nouvelle : départ, briefing, pneus froids refont leur travail
        s.lap_frac = min(1.0, max(0.0, float(g.npos)))
        s.last_lap = g.lastLapMs / 1000 if 0 < g.lastLapMs < 3_600_000 else None
        s.best_lap = g.bestLapMs / 1000 if 0 < g.bestLapMs < 3_600_000 else None
        lt = g.currentLapTimeMs / 1000
        s.lap_time = lt if 0 <= lt < 3600 else None
        s.num_cars = int(g.activeCars or g.totalDrivers)
        # AC EVO compte la place à partir de 0 (le leader est 0) : 4e annoncé « P3 » au test du 19/11
        s.position = min(int(g.position) + 1, max(1, s.num_cars))
        s.class_position = s.position
        s.lap_invalid = not bool(g.validLap)
        s.driver = (_txt(g.driverName) + " " + _txt(g.driverSurname)).strip()
        s.finish_status = 1 if s.game_phase == 8 or (g.flag == 8 and s.session == "course") else 0
        if s.session == "course":
            # 26/12 : après le damier, le drapeau d'AC EVO repasse à 0 (puis 8, puis 0) et Apex croyait la course
            # repartie (« les pneus ont du mal à monter en température » au tour de décélération) : fini, c'est fini
            self._finished = self._finished or bool(s.finish_status)
            s.finish_status = 1 if self._finished else 0

        s.fuel = float(g.fuelL)
        s.fuel_capacity = float(g.maxFuel)
        s.energy = None
        s.limiter = bool(g.elec.pitLimiterOn)
        s.speed = max(0.0, float(p.speedKmh) / 3.6)
        s.gear = int(p.gear) - 1  # AC : 0 = marche arrière, 1 = point mort, 2 = 1re

        # pneus et freins
        tyres = (g.tyreLF, g.tyreRF, g.tyreLR, g.tyreRR)
        s.tyre_wear = [1.0] * 4  # AC EVO ne donne pas l'usure
        core = [float(x) for x in p.tyreCoreTemperature]
        surf = [(t.tempLeft + t.tempCenter + t.tempRight) / 3 for t in tyres]
        s.tyre_temp = core
        s.tyre_inner_temp = core
        s.tyre_carcass_temp = core
        s.tyre_surface_temp = surf
        s.tyre_pressure = [float(x) * PSI_TO_KPA for x in p.wheelsPressure]
        s.brake_temp = [float(x) for x in p.brakeTemp]
        s.compound = _txt(g.tyreLF.compoundFront) or _txt(g.tyreLF.compoundRear)
        low = s.compound.lower()
        s.wet_tyres = any(k in low for k in ("wet", "rain", "pluie", "inter"))
        s.tyre_opt = _tyre_opt(tyres, core, s.compound, s.wet_tyres)
        if s.tyre_opt and not getattr(self, "_opt_said", False):
            self._opt_said = True
            print(f"  AC EVO pneus « {s.compound} » : température idéale retenue {s.tyre_opt:.0f} °C")

        # stands
        loc = int(g.carLocation)
        s.in_pits = bool(g.inPitLane) or loc in (1, 2, 3)
        s.pit_state = 3 if g.inPitBox else 2 if loc == 2 else 4 if loc == 3 else 0
        if g.inPitBox and not self._was_box:
            self._stops += 1
        self._was_box = bool(g.inPitBox)
        s.pit_stops = self._stops

        # météo et drapeaux
        s.air_temp = float(p.airTemp)
        s.track_temp = float(p.roadTemp)
        s.yellow = g.flag == 5 or g.globalFlag == 5
        # 4 = drapeau bleu (doc AC EVO : AC_BLUE_FLAG) : radio « laisse passer » et Écran Apex du Stream Deck.
        # AC EVO n'a pas de safety car (pas de drapeau pour ça dans la doc).
        s.blue = g.flag == 4
        # drapeaux de la direction de course (doc AC EVO) : 6 = noir (pénalité, passer au stand),
        # 7 = noir et blanc (avertissement conduite)
        s.penalties = 1 if g.flag == 6 else 0
        s.pen_warning = g.flag == 7
        # 9 = drapeau noir à rond orange (voiture trop abîmée : réparer au stand)
        s.meatball = g.flag == 9
        # temps gagné en coupant la piste : à rendre (lever le pied) avant une échéance, sinon pénalité
        s.cut_gain_ms = max(0, int(g.raceCutGainedMs))
        # pour comprendre les pénalités d'AC EVO : on note dans le journal quand ces valeurs changent
        sig = (int(g.flag), int(g.globalFlag), int(g.raceCutGainedMs), round(float(g.raceCutDelta), 1))
        if sig != getattr(self, "_pen_sig", None):
            if getattr(self, "_pen_sig", None) is not None:
                print(
                    f"  AC EVO drapeau={sig[0]} global={sig[1]} coupe gagnée={sig[2]} ms delta={sig[3]} "
                    f"échéance={int(g.distanceToDeadline)}"
                )
            self._pen_sig = sig
        s.track_len = float(st.trackLengthM) or (g.session.lapLengthKm * 1000)

        # dégâts carrosserie : AC EVO donne 0..1 par zone, Apex attend 0/1/2 sur 8 zones
        def lvl(v):
            return 0 if v < 0.15 else 1 if v < 0.6 else 2

        d = g.damage
        s.dents = [lvl(d.front), lvl(d.right), lvl(d.rear), lvl(d.left), lvl(d.center), 0, 0, 0]

        try:
            s.car_state = {
                "lights": g.instr.mainLight > 0,
                "limiter": bool(g.elec.pitLimiterOn),
                "wipers": int(g.instr.wiper),
                "tc": int(g.elec.tcLevel),
                "abs": int(g.elec.absLevel),
                "map": int(g.elec.engineMapLevel),
                "rpm": int(p.rpms),
                "rpm_max": int(p.currentMaxRpm),
                "thr": round(float(p.gas), 2),
                "brk": round(float(p.brake), 2),
                "bias": round(100 * g.elec.brakeBias, 1) if 0 < g.elec.brakeBias < 1 else None,
            }
        except Exception:
            s.car_state = {}

        # voitures : coordonnées -> progression dans le tour grâce au tracé appris
        pi = self._player_index(g)
        n = min(60, max(1, int(g.activeCars)))
        now = time.monotonic()
        if pi is not None and not s.in_pits:
            self.line.learn(*_xz(g.carCoords[pi]), s.lap_frac)
        elif pi is not None:
            # 21/12 (pilotes AC EVO) : AC EVO ne dit pas qui est aux stands. On retient par où TU passes quand tu es
            # aux stands (voie des stands, garage) : une voiture arrêtée là n'est pas « arrêtée sur la piste ».
            px, pz = _xz(g.carCoords[pi])
            self.__dict__.setdefault("pit_cells", set()).add((round(px / PIT_CELL), round(pz / PIT_CELL)))
        L = s.track_len or 0
        ref = s.best_lap or s.last_lap
        gaps_ahead, gaps_behind = [], []
        for i in range(n):
            x, y, z = g.carCoords[i]
            if not (x or y or z):
                continue
            x, z = _xz(g.carCoords[i])
            mine = i == pi
            fd = (s.lap_frac, 0.0) if mine else (self.line.where_d(x, z) if self.line.ready() else (None, 999.0))
            f, dline = fd
            prev = self._prev.get(i)
            spd = math.hypot(x - prev[0], z - prev[1]) / max(1e-3, now - prev[2]) if prev else 0.0
            self._prev[i] = (x, z, now)
            if spd > 120:  # téléportation (retour au stand)
                spd = 0.0
            s.cars.append(
                {
                    "x": x,
                    "z": z,
                    "id": i,
                    "spd": spd,
                    "off": False,
                    "f": f if f is not None else 0.0,
                    "s": 0,
                    "c": 0,
                    "cls": s.car_class,
                    "p": s.position if mine else 0,
                    "me": mine,
                    "pits": not mine and (f is None or dline > OFF_LINE or self._in_pit_zone(x, z)),
                    "rel": "",
                    "best": s.best_lap if mine else None,
                    "name": "",
                }
            )
            if not mine and f is not None and L and ref and not s.in_pits:
                d = (f - s.lap_frac) % 1
                t = d * ref
                if d < 0.5:
                    gaps_ahead.append(t)
                else:
                    gaps_behind.append((1 - d) * ref)
        if self.line.ready():
            s.gap_ahead = min(gaps_ahead) if gaps_ahead else None
            s.gap_behind = min(gaps_behind) if gaps_behind else None
            if s.session == "course":
                self._field(g, s, pi, n, now, ref)
        return s

    def _field(self, g, s, pi, n, now, ref) -> None:
        """Classement complet en course : AC EVO ne donne que les coordonnées des voitures. On suit la progression
        de chacune (tours + fraction du tour) pour connaître la place et l'écart de tout le monde."""
        mine = s.laps_done + s.lap_frac
        seen = set()
        for c in s.cars:
            i = c["id"]
            key = self._car_key(g, i)
            seen.add(key)
            f = s.lap_frac if c["me"] else (None if c["pits"] else c["f"])
            st = self._prog.get(key)
            if f is None:
                if st:
                    st["pits"] = True
                continue
            if st is None:
                # 1re fois qu'on la voit : on la place à moins d'un demi-tour de toi
                laps = round(mine - f)
                st = self._prog[key] = {"laps": laps, "f": f, "t": None, "last": None, "pits": False}
            else:
                if st["f"] > 0.8 and f < 0.2:
                    st["laps"] += 1
                    if st["t"] is not None and ref and 0.7 * ref < now - st["t"] < 2.5 * ref:
                        st["last"] = now - st["t"]
                    st["t"] = now
                elif st["f"] < 0.2 and f > 0.8:
                    st["laps"] -= 1
                st["f"], st["pits"] = f, False
            if c["me"]:
                st["laps"], st["f"] = s.laps_done, s.lap_frac
            c["prog"] = st["laps"] + st["f"]
        for k in list(self._prog):
            if k not in seen:
                del self._prog[k]
        cars = [c for c in s.cars if "prog" in c]
        me = next((c for c in cars if c["me"]), None)
        if not me or not ref or len(cars) < 2:
            return
        order = sorted(cars, key=lambda c: -c["prog"])
        my_place = order.index(me) + 1
        # on ne s'en sert que si notre classement colle à celui du jeu (sinon un départ raté fausse tout)
        shift = s.position - my_place
        if abs(shift) > self.PLACE_TOL:
            return
        for place, c in enumerate(order, 1 + shift):
            if place < 1:
                continue
            c["p"] = place
            if c["me"]:
                continue
            d = c["prog"] - me["prog"]
            st = self._prog.get(self._car_key(g, c["id"]))
            s.rivals.append(
                {
                    "place": place,
                    "cpos": place,
                    "name": "",
                    "gap": d * ref if abs(d) < 1 else None,
                    "laps_diff": int(d) if abs(d) >= 1 else 0,
                    "in_pits": bool(st and st["pits"]),
                    "last_lap": st["last"] if st else None,
                    "id": c["id"],
                }
            )


def _tyre_opt(tyres, core, compound: str, wet: bool) -> float:
    """Température idéale des pneus. AC EVO donne la température « normalisée » (1,0 = idéale ?) : si elle est
    cohérente sur les 4 roues, on en déduit la vraie valeur ; sinon on prend une valeur connue selon le type de pneu."""
    try:
        est = [c / t.normTempCore for c, t in zip(core, tyres) if c > 40 and 0.3 < t.normTempCore < 2.5]
        if len(est) == 4 and max(est) - min(est) < 8 and 55 < sum(est) / 4 < 120:
            return round(sum(est) / 4)
    except Exception:
        pass
    low = (compound or "").lower()
    if wet:
        return 60.0
    if any(k in low for k in ("street", "road", "eco", "touring", "pilot sport 4", "ps4", "p zero ", "semi", "cup 2", "trofeo", "r888")):
        return 75.0
    return 85.0
