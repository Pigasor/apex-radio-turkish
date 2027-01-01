"""
Lecture des données d'Assetto Corsa Competizione (mémoire partagée officielle « acpmf_* », Kunos, doc 1.8.12).

ACCSource renvoie le même Snapshot que LMUSource : le reste d'Apex Radio (stratégie essence, alertes, radio, carte,
spotter) fonctionne sans savoir de quel jeu viennent les données. Même famille que AC EVO : on reprend sa lecture
des autres voitures (coordonnées + tracé appris, voir acevo.py).

Ce que ACC ne donne pas dans la mémoire partagée (on calcule ou on laisse vide) :
- le nom, les tours et les chronos des autres pilotes (il faudrait l'API « broadcasting ») ;
- l'usure des pneus : toujours 0, on considère les pneus neufs ;
- le menu des stands : ne se pilote pas (PitCrew est désactivé hors LMU).

Structures : ordre des champs d'après la doc Kunos (et PyAccSharedMemory, licence MIT, R. Rennoir), textes en
wchar_t (2 octets), « pragma pack(4) » : les octets de bourrage sont écrits à la main (_padN).
"""

from __future__ import annotations

import ctypes as C
import time

from acevo import PSI_TO_KPA, ACEvoSource, TrackLine, _Page, _xz

PACK = 1  # bourrages explicites


def S(name, fields, pack=PACK):
    return type(name, (C.Structure,), {"_pack_": pack, "_fields_": fields})


f32, i32, u16, u8 = C.c_float, C.c_int32, C.c_uint16, C.c_uint8


def A(t, n):
    return t * n


Physics = S(
    "Physics",
    [
        ("packetID", i32),
        ("gas", f32),
        ("brake", f32),
        ("fuel", f32),
        ("gear", i32),
        ("rpm", i32),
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
        ("drs", i32),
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
        ("autoshifterOn", i32),
        ("rideHeight", A(f32, 2)),
        ("turboBoost", f32),
        ("ballast", f32),
        ("airDensity", f32),
        ("airTemp", f32),
        ("roadTemp", f32),
        ("localAngularVel", A(f32, 3)),
        ("FinalFF", f32),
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
        ("P2PActivation", i32),
        ("P2PStatus", i32),
        ("currentMaxRpm", i32),
        ("mz", A(f32, 4)),
        ("fz", A(f32, 4)),
        ("my", A(f32, 4)),
        ("slipRatio", A(f32, 4)),
        ("slipAngle", A(f32, 4)),
        ("tcinAction", i32),
        ("absinAction", i32),
        ("suspensionDamage", A(f32, 4)),
        ("tyreTemp", A(f32, 4)),
        ("waterTemp", f32),
        ("brakePressure", A(f32, 4)),
        ("frontBrakeCompound", i32),
        ("rearBrakeCompound", i32),
        ("padLife", A(f32, 4)),
        ("discLife", A(f32, 4)),
        ("ignitionOn", i32),
        ("starterEngineOn", i32),
        ("isEngineRunning", i32),
        ("kerbVibration", f32),
        ("slipVibrations", f32),
        ("gVibrations", f32),
        ("absVibrations", f32),
    ],
)


Graphics = S(
    "Graphics",
    [
        ("packetID", i32),
        ("status", i32),
        ("session", i32),
        ("currentTime", A(u16, 15)),
        ("lastTime", A(u16, 15)),
        ("bestTime", A(u16, 15)),
        ("split", A(u16, 15)),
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
        ("tyreCompound", A(u16, 33)),
        ("_pad1", A(u8, 2)),
        ("replayTimeMultiplier", f32),
        ("normalizedCarPosition", f32),
        ("activeCars", i32),
        ("carCoordinates", A(A(f32, 3), 60)),
        ("carID", A(i32, 60)),
        ("playerCarID", i32),
        ("penaltyTime", f32),
        ("flag", i32),
        ("penalty", i32),
        ("idealLineOn", i32),
        ("isInPitLane", i32),
        ("surfaceGrip", f32),
        ("mandatoryPitDone", i32),
        ("windSpeed", f32),
        ("windDirection", f32),
        ("isSetupMenuVisible", i32),
        ("mainDisplayIndex", i32),
        ("secondaryDisplyIndex", i32),
        ("TC", i32),
        ("TCCUT", i32),
        ("EngineMap", i32),
        ("ABS", i32),
        ("fuelXLap", f32),
        ("rainLights", i32),
        ("flashingLights", i32),
        ("lightStage", i32),
        ("exhaustTemperature", f32),
        ("wiperStage", i32),
        ("driverStintTotalTimeLeft", i32),
        ("driverStintTimeLeft", i32),
        ("rainTyres", i32),
        ("sessionIndex", i32),
        ("usedFuel", f32),
        ("deltaLapTime", A(u16, 15)),
        ("_pad2", A(u8, 2)),
        ("ideltaLapTime", i32),
        ("estimatedLapTime", A(u16, 15)),
        ("_pad3", A(u8, 2)),
        ("iestimatedLapTime", i32),
        ("isDeltaPositive", i32),
        ("iSplit", i32),
        ("isValidLap", i32),
        ("fuelEstimatedLaps", f32),
        ("trackStatus", A(u16, 33)),
        ("_pad4", A(u8, 2)),
        ("missingMandatoryPits", i32),
        ("Clock", f32),
        ("directionLightsLeft", i32),
        ("directionLightsRight", i32),
        ("GlobalYellow", i32),
        ("GlobalYellow1", i32),
        ("GlobalYellow2", i32),
        ("GlobalYellow3", i32),
        ("GlobalWhite", i32),
        ("GlobalGreen", i32),
        ("GlobalChequered", i32),
        ("GlobalRed", i32),
        ("mfdTyreSet", i32),
        ("mfdFuelToAdd", f32),
        ("mfdTyrePressureFL", f32),
        ("mfdTyrePressureFR", f32),
        ("mfdTyrePressureRL", f32),
        ("mfdTyrePressureRR", f32),
        ("trackGripStatus", i32),
        ("rainIntensity", i32),
        ("rainIntensityIn10min", i32),
        ("rainIntensityIn30min", i32),
        ("currentTyreSet", i32),
        ("strategyTyreSet", i32),
        ("gapAhead", i32),
        ("gapBehind", i32),
    ],
)


Static = S(
    "Static",
    [
        ("smVersion", A(u16, 15)),
        ("acVersion", A(u16, 15)),
        ("numberOfSessions", i32),
        ("numCars", i32),
        ("carModel", A(u16, 33)),
        ("track", A(u16, 33)),
        ("playerName", A(u16, 33)),
        ("playerSurname", A(u16, 33)),
        ("playerNick", A(u16, 33)),
        ("_pad1", A(u8, 2)),
        ("sectorCount", i32),
        ("maxTorque", f32),
        ("maxPower", f32),
        ("maxRpm", i32),
        ("maxFuel", f32),
        ("suspensionMaxTravel", A(f32, 4)),
        ("tyreRadius", A(f32, 4)),
        ("maxTurboBoost", f32),
        ("deprecated_1", f32),
        ("deprecated_2", f32),
        ("penaltiesEnabled", i32),
        ("aidFuelRate", f32),
        ("aidTireRate", f32),
        ("aidMechanicalDamage", f32),
        ("AllowTyreBlankets", f32),
        ("aidStability", f32),
        ("aidAutoClutch", i32),
        ("aidAutoBlip", i32),
        ("hasDRS", i32),
        ("hasERS", i32),
        ("hasKERS", i32),
        ("kersMaxJ", f32),
        ("engineBrakeSettingsCount", i32),
        ("ersPowerControllerCount", i32),
        ("trackSplineLength", f32),
        ("trackConfiguration", A(u16, 33)),
        ("_pad2", A(u8, 2)),
        ("ersMaxJ", f32),
        ("isTimedRace", i32),
        ("hasExtraLap", i32),
        ("carSkin", A(u16, 33)),
        ("_pad3", A(u8, 2)),
        ("reversedGridPositions", i32),
        ("PitWindowStart", i32),
        ("PitWindowEnd", i32),
        ("isOnline", i32),
        ("dryTyresName", A(u16, 33)),
        ("wetTyresName", A(u16, 33)),
    ],
)


PROCESS = {"ac2-win64-shipping.exe", "acc.exe"}


def _txt(a) -> str:
    """Texte wchar_t (UTF-16) -> str."""
    b = bytes(a)
    for k in range(0, len(b) - 1, 2):
        if b[k] == 0 and b[k + 1] == 0:
            b = b[:k]
            break
    return b.decode("utf-16-le", "replace").strip()


def _pretty(code: str) -> str:
    """« porsche_991ii_gt3_r » -> « Porsche 991ii Gt3 R » (ACC ne donne que le nom de code)."""
    return " ".join(
        w.upper() if w in {"gt", "gt3", "gt4", "gt2", "amg", "bmw", "evo", "rs"} else w.capitalize() for w in code.split("_") if w
    )


def car_class(code: str) -> str:
    c = code.lower()
    if "gt4" in c:
        return "GT4"
    if "gt2" in c:
        return "GT2"
    if "_cup" in c or c.endswith("cup"):
        return "Cup"
    if "challenge" in c:
        return "Challenge"
    if "huracan_st" in c:
        return "ST"
    if "m2_cs" in c:
        return "TCX"
    return "GT3"


TRACKS = {
    "spa": "Spa-Francorchamps", "monza": "Monza", "nurburgring": "Nürburgring", "nurburgring_24h": "Nordschleife 24h",
    "paul_ricard": "Paul Ricard", "silverstone": "Silverstone", "brands_hatch": "Brands Hatch", "barcelona": "Barcelone",
    "hungaroring": "Hungaroring", "misano": "Misano", "zandvoort": "Zandvoort", "zolder": "Zolder", "imola": "Imola",
    "kyalami": "Kyalami", "laguna_seca": "Laguna Seca", "suzuka": "Suzuka", "mount_panorama": "Bathurst",
    "oulton_park": "Oulton Park", "donington": "Donington", "snetterton": "Snetterton", "cota": "COTA",
    "indianapolis": "Indianapolis", "watkins_glen": "Watkins Glen", "valencia": "Valence", "red_bull_ring": "Red Bull Ring",
}  # fmt: skip


def track_name(code: str) -> str:
    return TRACKS.get(code.lower(), code.replace("_", " ").title())


def _session(code: int) -> tuple[str, int]:
    """Type de séance ACC -> (nom Apex, code LMU)."""
    if code == 2:
        return "course", 10
    if code in (1, 8):
        return "qualif", 5
    return "essais", 0


def _lvl(v: float) -> int:
    """Dégâts ACC (valeurs sans unité, 0 = intact) -> 0/1/2 comme LMU."""
    return 0 if v < 1 else 1 if v < 15 else 2


class ACCSource(ACEvoSource):
    """Lecture en direct d'Assetto Corsa Competizione."""

    game = "acc"
    # 15/12 : « je ne vois que la voiture devant et derrière » toute la course : le classement calculé n'était jamais
    # exactement celui d'ACC (voitures au garage, départ). On recale sur la place donnée par le jeu.
    PLACE_TOL = 3

    def __init__(self) -> None:
        super().__init__()
        self.pages = {k: _Page("acpmf_" + k) for k in ("physics", "graphics", "static")}
        self.line = TrackLine()
        self._green = False
        self._proc, self._proc_t = False, 0.0

    def alive(self) -> bool:
        """ACC est lancé (même mémoire partagée qu'Assetto Corsa 1 : on vérifie le programme). Dans les menus aussi,
        comme RaceRoom (15/12 : ACC lancé mais Apex restait sur LMU) : read() dit seulement « pas en piste »."""
        now = time.time()
        if now - self._proc_t > 5:
            from raceroom import game_running

            self._proc_t, self._proc = now, game_running(PROCESS)
            if self._proc:
                self._start_broadcast()
            mem = self._open()
            diag = (self._proc, mem)
            if diag != getattr(self, "_diag", None) and (self._proc or getattr(self, "_diag", None)):
                print(f"  ACC : programme lancé={'oui' if self._proc else 'non'}, mémoire partagée={'oui' if mem else 'non'}")
            self._diag = diag
        return self._proc and self._open()

    def _start_broadcast(self) -> None:
        """Classement complet par l'API broadcasting (une seule fois par lancement d'Apex)."""
        if getattr(self, "bc", None) is not None or getattr(self, "_bc_tried", False):
            return
        self._bc_tried = True
        try:
            from acc_broadcast import Broadcast, ensure_config

            cfg = ensure_config()
            if cfg:
                self.bc = Broadcast(*cfg)
                self.bc.start()
            else:
                print("  ACC : pas de broadcasting.json, classement calculé avec les positions sur la carte")
        except Exception as e:
            print(f"  ACC : classement complet indisponible ({e})")

    @staticmethod
    def _car_key(g, i):
        return int(g.carID[i]) if i < 60 else i

    def _player_index(self, g) -> int | None:
        for i in range(min(60, max(1, int(g.activeCars)))):
            if g.carID[i] == g.playerCarID:
                return i
        return None

    def spot_sample(self) -> dict | None:
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != 2:
            return None
        pi = self._player_index(g)
        if pi is None:
            return None
        n = min(60, max(1, int(g.activeCars)))
        mx, mz = _xz(g.carCoordinates[pi])
        if not (g.isInPitLane or g.isInPit):
            self.line.learn(mx, mz, float(g.normalizedCarPosition))
        ids = [i for i in range(n) if i != pi and any(g.carCoordinates[i])]
        others = [_xz(g.carCoordinates[i]) for i in ids]
        cars = [{"id": int(g.carID[i]), "x": o[0], "z": o[1]} for i, o in zip(ids, others)]
        return {"me": (mx, mz), "others": others, "t": time.monotonic() - self._t0, "cars": cars}

    def fast_sample(self) -> dict | None:
        if not self._open():
            return None
        g = self.pages["graphics"].read(Graphics)
        if g.status != 2:
            return None
        p = self.pages["physics"].read(Physics)
        core = [float(x) for x in p.tyreCoreTemperature]
        bias = float(p.brakeBias)
        return {
            "lap": int(g.completedLaps),
            "f": min(1.0, max(0.0, float(g.normalizedCarPosition))),
            "pits": bool(g.isInPitLane or g.isInPit),
            "speed": max(0.0, float(p.speedKmh) / 3.6),
            "lat": float(p.accG[0]) * 9.81,
            "steer": float(p.steerAngle),
            "thr": float(p.gas),
            "brk": float(p.brake),
            "alpha": [abs(float(x)) for x in p.slipAngle],
            "ratio": [float(x) for x in p.slipRatio],
            "temps": [[t, t, t] for t in core],
            "opt": 85.0,
            "ride": [float(p.rideHeight[0]) / 1000, float(p.rideHeight[1]) / 1000],
            "tc": float(g.TC),
            "abs": float(g.ABS),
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
        s.game = "acc"
        if g.status not in (2, 3):
            return s
        if p.fuel <= 0 and p.rpm <= 0 and st.maxFuel > 0:
            # 15/12 : en quittant la course, ACC remet l'essence à 0 un instant (« box box, 0,0 tour d'autonomie »)
            return s
        s.on_track = True
        code = _txt(st.track)
        s.track = track_name(code) + " (ACC)"
        model = _txt(st.carModel)
        s.car = _pretty(model)
        s.car_class = car_class(model)
        s.session, s.session_code = _session(int(g.session))

        key = (code, int(g.session), int(g.sessionIndex))
        if key != self._sess_key:
            self._sess_key = key
            self._t0 = time.monotonic()
            self._stops = 0
            self._prev.clear()
            self._prog.clear()
            self._green = False
            print(f"  ACC : séance {int(g.session)} ({s.session}), circuit « {code} », voiture « {model} »")
            if self.line.track != code:
                self.line.reset(code)
        s.elapsed = time.monotonic() - self._t0

        # ACC ne donne pas la phase de la séance : en course, on attend le drapeau vert (ou le 1er tour bouclé)
        if s.session == "course" and not self._green and (g.GlobalGreen or g.flag == 7 or g.completedLaps > 0):
            self._green = True
        done = bool(g.GlobalChequered) and s.session == "course" and g.flag == 5
        s.game_phase = 8 if done else 4 if s.session == "course" and not self._green else 5
        bc = getattr(self, "bc", None)
        ph = bc.session.get("phase") if bc is not None and bc.fresh() else None
        if ph and s.session == "course":
            # phase donnée par ACC (broadcasting) : 1-4 avant le départ, 5 course, 6 fin du temps, 7-8 après l'arrivée
            s.game_phase = 4 if ph < 5 else 8 if ph >= 7 else 5
            self._green = self._green or ph >= 5

        tl = float(g.sessionTimeLeft)
        if s.session == "course" and not st.isTimedRace and g.numberOfLaps > 0:
            s.max_laps = int(g.numberOfLaps)
        elif tl > 0:
            s.time_left = tl / 1000

        s.laps_done = max(0, int(g.completedLaps))
        s.lap_frac = min(1.0, max(0.0, float(g.normalizedCarPosition)))
        s.last_lap = g.iLastTime / 1000 if 0 < g.iLastTime < 3_600_000 else None
        s.best_lap = g.iBestTime / 1000 if 0 < g.iBestTime < 3_600_000 else None
        lt = g.iCurrentTime / 1000
        s.lap_time = lt if 0 <= lt < 3600 else None
        s.num_cars = max(1, int(g.activeCars))
        s.position = max(1, int(g.position))
        s.class_position = s.position
        s.lap_invalid = not bool(g.isValidLap) and s.game_phase == 5
        s.driver = (_txt(st.playerName) + " " + _txt(st.playerSurname)).strip()
        s.finish_status = 1 if done else 0

        s.fuel = float(p.fuel)
        s.fuel_capacity = float(st.maxFuel)
        s.energy = None
        s.limiter = bool(p.pitLimiterOn)
        s.speed = max(0.0, float(p.speedKmh) / 3.6)
        s.gear = int(p.gear) - 1  # 0 = marche arrière, 1 = point mort

        s.tyre_wear = [1.0] * 4  # ACC ne donne pas l'usure
        core = [float(x) for x in p.tyreCoreTemperature]
        s.tyre_temp = s.tyre_inner_temp = s.tyre_carcass_temp = s.tyre_surface_temp = core
        s.tyre_pressure = [float(x) * PSI_TO_KPA for x in p.wheelsPressure]
        s.brake_temp = [float(x) for x in p.brakeTemp]
        s.wet_tyres = bool(g.rainTyres)
        s.compound = _txt(st.wetTyresName if s.wet_tyres else st.dryTyresName) or _txt(g.tyreCompound)
        s.tyre_opt = 60.0 if s.wet_tyres else 85.0

        s.in_pits = bool(g.isInPitLane or g.isInPit)
        s.pit_state = 3 if g.isInPit else 2 if g.isInPitLane else 0
        if g.isInPit and not self._was_box:
            self._stops += 1
        self._was_box = bool(g.isInPit)
        s.pit_stops = self._stops

        s.air_temp = float(p.airTemp)
        s.track_temp = float(p.roadTemp)
        s.raining = int(g.rainIntensity) >= 2
        s.yellow = g.flag == 2 or bool(g.GlobalYellow)
        s.yellow_sectors = [k for k, y in ((1, g.GlobalYellow1), (2, g.GlobalYellow2), (3, g.GlobalYellow3)) if y]
        s.blue = g.flag == 1
        s.penalties = 1 if g.flag in (3, 6) or int(g.penalty) not in (0,) else 0
        s.pen_warning = g.flag == 4 and s.session != "course"
        s.meatball = g.flag == 8
        s.track_len = float(st.trackSplineLength)

        d = [float(x) for x in p.carDamage]  # avant, arrière, gauche, droite, centre
        s.dents = [_lvl(d[0]), _lvl(d[3]), _lvl(d[1]), _lvl(d[2]), _lvl(d[4]), 0, 0, 0]
        sig = tuple(round(x) for x in d) + tuple(round(float(x), 2) for x in p.suspensionDamage)
        if sig != getattr(self, "_dmg_sig", None):
            if getattr(self, "_dmg_sig", None) is not None and any(sig):
                print(f"  ACC dégâts : carrosserie {sig[:5]} suspension {sig[5:]}")  # pour régler les seuils
            self._dmg_sig = sig

        try:
            s.car_state = {
                "lights": g.lightStage > 0,
                "limiter": bool(p.pitLimiterOn),
                "wipers": int(g.wiperStage),
                "tc": int(g.TC),
                "abs": int(g.ABS),
                "map": int(g.EngineMap),
                "rpm": int(p.rpm),
                "rpm_max": int(st.maxRpm),
                "thr": round(float(p.gas), 2),
                "brk": round(float(p.brake), 2),
                "bias": round(100 * float(p.brakeBias), 1) if 0 < p.brakeBias < 1 else None,
            }
        except Exception:
            s.car_state = {}

        self._cars(g, s)
        bc = getattr(self, "bc", None)
        if bc is not None and bc.fresh() and s.session == "course":
            self._standings(bc, int(g.playerCarID), s)
        # écarts donnés par ACC (ms), plus justes que ceux calculés
        if 0 < g.gapAhead < 600_000 and s.position > 1:
            s.gap_ahead = g.gapAhead / 1000
        if 0 < g.gapBehind < 600_000:
            s.gap_behind = g.gapBehind / 1000
        return s

    def _standings(self, bc, me_id: int, s) -> None:
        """Classement complet donné par ACC (broadcasting) : remplace celui calculé avec la carte."""
        from acc_broadcast import location_in_pits

        cars = dict(bc.cars)
        if me_id not in cars:
            me_id = next((k for k, c in cars.items() if c["pos"] == s.position), None)
            if me_id is None:
                return
        mine = cars[me_id]
        ref = s.best_lap or s.last_lap or mine.get("best") or mine.get("last")
        if not ref and s.lap_time and s.lap_frac > 0.15:
            ref = s.lap_time / s.lap_frac
        my_prog = mine["laps"] + mine["f"]

        def cls(cid: int) -> str:
            m = (bc.entries.get(cid) or {}).get("model")
            return "GT4" if m is not None and 50 <= m <= 61 else s.car_class if cid == me_id else "GT3" if m is not None else s.car_class

        my_cls = cls(me_id)
        same = sorted((k for k, c in cars.items() if c["pos"] > 0 and cls(k) == my_cls), key=lambda k: cars[k]["pos"])
        rivals = []
        for k_, cid in enumerate(same, 1):
            if cid == me_id:
                s.class_position = k_
                continue
            c = cars[cid]
            d = c["laps"] + c["f"] - my_prog
            rivals.append(
                {
                    "name": bc.name(cid),
                    "car": "",
                    "laps": c["laps"],
                    "place": c["pos"],
                    "cpos": k_,
                    "last_lap": c["last"],
                    "best": c["best"],
                    "sectors": None,
                    "in_pits": location_in_pits(c["loc"]),
                    "gap": d * ref if ref and abs(d) < 1 else None,
                    "laps_diff": int(d) if abs(d) >= 1 else 0,
                    "id": cid,
                }
            )
        s.rivals = rivals
        cp = s.class_position
        s.ahead = next((dict(r) for r in rivals if r["cpos"] == cp - 1), None)
        s.behind = next((dict(r) for r in rivals if r["cpos"] == cp + 1), None)
        ga = s.ahead and s.ahead["gap"]
        gb = s.behind and s.behind["gap"]
        s.gap_class_ahead = ga if ga and ga > 0 else None
        s.gap_class_behind = -gb if gb and gb < 0 else None
        for c in s.cars:  # noms et places sur la carte / le relatif
            st = cars.get(self._id_of.get(c["id"])) if hasattr(self, "_id_of") else None
            if st:
                c["p"], c["name"] = st["pos"], bc.name(self._id_of[c["id"]])

    def _cars(self, g, s) -> None:
        """Autres voitures : coordonnées -> progression grâce au tracé appris (comme AC EVO)."""
        import math

        pi = self._player_index(g)
        n = min(60, max(1, int(g.activeCars)))
        now = time.monotonic()
        if pi is not None and not s.in_pits:
            self.line.learn(*_xz(g.carCoordinates[pi]), s.lap_frac)
        ref = s.best_lap or s.last_lap
        if not ref and s.lap_time and s.lap_frac > 0.15:
            ref = s.lap_time / s.lap_frac
        ahead, behind = [], []
        self._id_of = {i: int(g.carID[i]) for i in range(n)}
        for i in range(n):
            if not any(g.carCoordinates[i]):
                continue
            x, z = _xz(g.carCoordinates[i])
            mine = i == pi
            f = s.lap_frac if mine else (self.line.where(x, z) if self.line.ready() else None)
            cid = int(g.carID[i])
            prev = self._prev.get(cid)
            spd = math.hypot(x - prev[0], z - prev[1]) / max(1e-3, now - prev[2]) if prev else 0.0
            self._prev[cid] = (x, z, now)
            s.cars.append(
                {
                    "x": x, "z": z, "id": i, "spd": spd if spd < 120 else 0.0, "off": False,
                    "f": f if f is not None else 0.0, "s": 0, "c": 0, "cls": s.car_class,
                    "p": s.position if mine else 0, "me": mine, "pits": f is None and not mine, "rel": "",
                    "best": s.best_lap if mine else None, "name": "",
                }
            )  # fmt: skip
            if not mine and f is not None and ref and not s.in_pits:
                dd = (f - s.lap_frac) % 1
                (ahead if dd < 0.5 else behind).append(dd * ref if dd < 0.5 else (1 - dd) * ref)
        if self.line.ready():
            s.gap_ahead = min(ahead) if ahead else None
            s.gap_behind = min(behind) if behind else None
            if s.session == "course" and ref:
                self._field(g, s, pi, n, now, ref)
