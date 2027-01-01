"""
Lecture des données de RaceRoom Racing Experience (mémoire partagée officielle « $R3E », API Sector3, domaine public).

R3ESource renvoie le même Snapshot que LMUSource : le reste d'Apex Radio (stratégie essence, alertes, radio, carte,
spotter, overlays) fonctionne sans savoir de quel jeu viennent les données.

Ce que RaceRoom ne donne pas (ou pas encore ici) :
- la météo (pas de pluie dans le jeu) ;
- le menu des stands : il ne se pilote pas de l'extérieur (PitCrew est désactivé hors LMU) ;
- les noms des voitures et des catégories : seulement des numéros, traduits avec r3e_names.json (fichier Sector3).
Structures : vendor/r3e/r3e_struct.py, généré depuis vendor/r3e/r3e.h par tools/r3e_gen.py.
"""

from __future__ import annotations

import ctypes as C
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "vendor"))
from r3e import r3e_struct as R  # noqa: E402

MAP_NAME = "$R3E"
SESS_PRACTICE, SESS_QUALIFY, SESS_RACE, SESS_WARMUP = 0, 1, 2, 3
PHASE_GREEN, PHASE_CHECKERED = 5, 6
MTRL_RUMBLE = 5

try:
    NAMES = json.loads((Path(__file__).parent / "vendor" / "r3e" / "r3e_names.json").read_text(encoding="utf-8"))
except Exception:
    NAMES = {"cars": {}, "classes": {}}


def _txt(b) -> str:
    try:
        return bytes(b).split(b"\0", 1)[0].decode("utf-8", "replace").strip()
    except Exception:
        return ""


def car_name(model_id: int) -> str:
    return NAMES["cars"].get(str(model_id)) or (f"Voiture {model_id}" if model_id > 0 else "")


def class_name(class_id: int) -> str:
    return NAMES["classes"].get(str(class_id)) or (f"Catégorie {class_id}" if class_id > 0 else "RaceRoom")


def _xz(v) -> tuple[float, float]:
    """Coordonnées RaceRoom -> repère d'Apex Radio (celui de LMU). RaceRoom : +X à gauche de la voiture (doc), y en
    haut. À vérifier au premier test : si le spotter dit « à droite » pour une voiture à gauche, mettre -x ici."""
    return float(v.x), float(v.z)


def sectors_from(cum) -> list | None:
    """Temps de secteur : RaceRoom les donne cumulés (fin du S1, fin du S2, tour). On rend les 3 durées."""
    a, b, c = (float(x) for x in cum)
    if a <= 0 or b <= 0 or c <= 0:
        return None
    if a < b < c:
        return [a, b - a, c - b]
    return [a, b, c]


def _session(code: int) -> tuple[str, int]:
    if code == SESS_RACE:
        return "course", 10
    if code == SESS_QUALIFY:
        return "qualif", 5
    return "essais", 0


class _Page:
    """La mémoire partagée de Windows, ouverte en lecture seule."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.ptr = None

    def open(self) -> bool:
        if self.ptr:
            return True
        if sys.platform != "win32":
            return False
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

    def read(self):
        return R.r3e_shared.from_buffer_copy(C.string_at(self.ptr, C.sizeof(R.r3e_shared)))


def game_running(names=frozenset({"rrre64.exe", "rrre.exe"})) -> bool:
    """Un de ces programmes tourne-t-il (par défaut RaceRoom : RRRE64.exe / RRRE.exe) ? Windows seulement."""
    if sys.platform != "win32":
        return False
    import ctypes.wintypes as W

    class PE(C.Structure):
        _fields_ = [
            ("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("th32ProcessID", W.DWORD), ("th32DefaultHeapID", C.c_void_p),
            ("th32ModuleID", W.DWORD), ("cntThreads", W.DWORD), ("th32ParentProcessID", W.DWORD),
            ("pcPriClassBase", C.c_long), ("dwFlags", W.DWORD), ("szExeFile", C.c_wchar * 260),
        ]  # fmt: skip

    k32 = C.WinDLL("kernel32")
    k32.CreateToolhelp32Snapshot.restype = W.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
    k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [W.HANDLE, C.POINTER(PE)]
    k32.CloseHandle.argtypes = [W.HANDLE]
    snap = k32.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == W.HANDLE(-1).value:
        return False
    try:
        e = PE(dwSize=C.sizeof(PE))
        ok = k32.Process32FirstW(snap, C.byref(e))
        while ok:
            if e.szExeFile.lower() in names:
                return True
            ok = k32.Process32NextW(snap, C.byref(e))
        return False
    finally:
        k32.CloseHandle(snap)


class R3ESource:
    """Lecture en direct de RaceRoom."""

    game = "r3e"

    def __init__(self) -> None:
        self.page = _Page(MAP_NAME)
        self._t0 = time.monotonic()
        self._sm = None
        self._sm_t = 0.0
        self._tick = None
        self._tick_t = 0.0
        self._version_said = False
        self._sess_key = None

    def _get(self):
        if not self.page.open():
            return None
        now = time.monotonic()
        if self._sm is not None and now - self._sm_t < 0.015:
            return self._sm
        try:
            sm = self.page.read()
        except Exception:
            return None
        self._sm, self._sm_t = sm, now
        if not self._version_said and sm.version_major:
            self._version_said = True
            ok = sm.version_major == R.R3E_VERSION_MAJOR
            note = "" if ok else f" (Apex attend la version {R.R3E_VERSION_MAJOR} : certaines infos peuvent être fausses)"
            print(f"  RaceRoom : mémoire partagée version {sm.version_major}.{sm.version_minor}{note}")
        return sm

    def alive(self) -> bool:
        """Le jeu tourne. Le temps de simulation avance en piste, mais pas dans les menus ni en pause : là, on regarde
        si le jeu est lancé (15/12 : Apex passait de RaceRoom à LMU et retour à chaque passage dans les menus)."""
        sm = self._get()
        if sm is None or sm.version_major <= 0:
            return False
        now = time.time()
        tick = sm.player.game_simulation_ticks
        if tick != self._tick:
            # 1re lecture : la mémoire peut rester d'une partie fermée (15/12 : « RaceRoom » détecté au lancement d'Apex)
            self._tick_t = now if self._tick is not None else 0.0
            self._tick = tick
        if now - self._tick_t < 10:
            return True
        if now - getattr(self, "_proc_t", 0) > 5:
            self._proc_t, self._proc = now, game_running()
        return self._proc

    def close(self) -> None:
        pass

    @staticmethod
    def _playing(sm) -> bool:
        return not sm.game_in_menus and not sm.game_in_replay and sm.session_type >= 0 and sm.num_cars > 0

    @staticmethod
    def _me(sm) -> int | None:
        slot = sm.vehicle_info.slot_id
        n = max(0, min(sm.num_cars, R.R3E_NUM_DRIVERS_MAX))
        for i in range(n):
            if sm.all_drivers_data_1[i].driver_info.slot_id == slot:
                return i
        return None

    # ------------------------------------------------------------ lectures rapides
    def spot_sample(self) -> dict | None:
        sm = self._get()
        if sm is None or not self._playing(sm):
            return None
        pi = self._me(sm)
        if pi is None:
            return None
        n = max(0, min(sm.num_cars, R.R3E_NUM_DRIVERS_MAX))
        dd = sm.all_drivers_data_1
        me = _xz(dd[pi].position)
        ids = [i for i in range(n) if i != pi and not dd[i].in_pitlane]
        others = [_xz(dd[i].position) for i in ids]
        # radar : identifiant et angle de cap (orientation.y = lacet) de chaque voiture
        cars = [{"id": i, "x": o[0], "z": o[1], "yaw": float(dd[i].orientation.y)} for i, o in zip(ids, others)]
        return {"me": me, "others": others, "t": time.monotonic() - self._t0, "cars": cars, "me_yaw": float(dd[pi].orientation.y)}

    def fast_sample(self) -> dict | None:
        """Dynamique de ta voiture (~50 fois/s) pour l'analyse du pilotage. Mêmes clés et unités que LMU."""
        sm = self._get()
        if sm is None or not self._playing(sm):
            return None
        temps = [[float(t.current_temp[k]) for k in range(3)] for t in sm.tire_temp]
        bias = float(sm.brake_bias)
        return {
            "lap": int(max(0, sm.completed_laps)),
            "f": min(1.0, max(0.0, float(sm.lap_distance_fraction))) if sm.lap_distance_fraction >= 0 else 0.0,
            "pits": bool(sm.in_pitlane == 1),
            "speed": max(0.0, float(sm.car_speed)),
            "lat": -float(sm.local_acceleration.x),  # RaceRoom : +X à gauche ; LMU : +X à droite
            "steer": float(sm.steer_input_raw),
            "thr": float(sm.throttle),
            "brk": float(sm.brake),
            "alpha": [0.0] * 4,  # dérive des pneus : pas donnée par RaceRoom (pas de faux survirage)
            "ratio": [0.0] * 4,
            "temps": temps,
            "opt": float(sm.tire_temp[0].optimal_temp) if sm.tire_temp[0].optimal_temp > 0 else 85.0,
            "ride": [float(sm.player.ride_height[0]), float(sm.player.ride_height[2])],
            "tc": float(sm.traction_control_setting),
            "abs": float(sm.abs_setting),
            "bias": bias if 0.2 < bias < 0.8 else None,
            "farb": None,
            "rarb": None,
            "btemp": [float(b.current_temp) for b in sm.brake_temp],
            "curb": sum(1 for m in sm.tire_on_mtrl if int(m) == MTRL_RUMBLE),
        }

    # ------------------------------------------------------------ lecture complète
    def read(self):
        from telemetry import Snapshot

        s = Snapshot()
        sm = self._get()
        if sm is None or not self.alive():
            return s
        s.connected = True
        s.game = "r3e"
        if not self._playing(sm):
            return s
        pi = self._me(sm)
        if pi is None:
            return s
        s.on_track = not sm.game_player_in_garage
        n = max(0, min(sm.num_cars, R.R3E_NUM_DRIVERS_MAX))
        dd = sm.all_drivers_data_1

        track, layout = _txt(sm.track_name), _txt(sm.layout_name)
        name = track + (f" {layout}" if layout and layout.lower() not in track.lower() else "")
        s.track = name.strip() + " (R3E)"
        s.car = car_name(sm.vehicle_info.model_id)
        s.car_model = s.car
        s.car_class = class_name(sm.vehicle_info.class_id)
        s.session, s.session_code = _session(sm.session_type)
        ph = sm.session_phase
        s.game_phase = 8 if ph == PHASE_CHECKERED else 5 if ph == PHASE_GREEN else 4
        key = (track, layout, sm.session_type, sm.session_iteration, s.car)
        if key != self._sess_key:
            self._sess_key, self._t0 = key, time.monotonic()
        s.elapsed = float(sm.player.game_simulation_time) or time.monotonic() - self._t0

        # durée : au temps ou au nombre de tours
        if sm.session_time_remaining >= 0 and sm.session_length_format in (0, 2):
            s.time_left = float(sm.session_time_remaining)
            if s.session == "course" and sm.session_time_duration > 0:
                s.race_min_known = int(round(sm.session_time_duration / 60))
        elif sm.number_of_laps > 0:
            s.max_laps = int(sm.number_of_laps)

        L = float(sm.layout_length) or 0.0
        s.track_len = L
        s.laps_done = int(max(0, sm.completed_laps))
        s.lap_frac = min(1.0, max(0.0, float(sm.lap_distance_fraction))) if sm.lap_distance_fraction >= 0 else 0.0
        s.last_lap = float(sm.lap_time_previous_self) if 0 < sm.lap_time_previous_self < 3600 else None
        s.best_lap = float(sm.lap_time_best_self) if 0 < sm.lap_time_best_self < 3600 else None
        s.lap_time = float(sm.lap_time_current_self) if 0 <= sm.lap_time_current_self < 3600 else None
        s.position = int(sm.position) if sm.position > 0 else 1
        s.class_position = int(sm.position_class) if sm.position_class > 0 else s.position
        s.num_cars = n
        # avant le feu vert (tour de formation), RaceRoom marque le tour invalide : on ne le compte pas (15/12)
        s.lap_invalid = sm.current_lap_valid == 0 and ph == PHASE_GREEN
        s.sectors = sectors_from(sm.sector_time_previous_self)
        s.driver = _txt(sm.player_name)
        s.finish_status = {1: 1, 2: 2, 4: 2, 5: 3}.get(int(sm.finish_status), 0)

        # essence (litres) et énergie virtuelle (MJ -> fraction)
        s.fuel_capacity = float(sm.fuel_capacity) if sm.fuel_capacity > 0 else 0.0
        s.fuel = max(0.0, float(sm.fuel_left))
        cap_e = float(sm.virtual_energy_capacity)
        s.energy = max(0.0, float(sm.virtual_energy_left)) / cap_e if cap_e > 0 else None
        s.limiter = sm.pit_limiter == 1
        s.speed = max(0.0, float(sm.car_speed))
        s.gear = int(sm.gear) if sm.gear >= -1 else 0

        # pneus et freins (usure : 1 = neuf, comme Apex)
        s.tyre_wear = [max(0.0, min(1.0, float(w))) if w >= 0 else 1.0 for w in sm.tire_wear]
        temps = [[float(t.current_temp[k]) for k in range(3)] for t in sm.tire_temp]
        mid = [sum(t) / 3 for t in temps]
        s.tyre_surface_temp = mid
        s.tyre_temp = mid
        s.tyre_inner_temp = [t[1] for t in temps]
        s.tyre_carcass_temp = mid
        s.tyre_pressure = [float(p) for p in sm.tire_pressure]
        s.brake_temp = [float(b.current_temp) for b in sm.brake_temp]
        s.tyre_opt = float(sm.tire_temp[0].optimal_temp) if sm.tire_temp[0].optimal_temp > 0 else 85.0
        sub = {2: "Soft", 3: "Medium", 4: "Hard"}.get(int(sm.tire_subtype_front), "")
        s.compound = sub
        s.wet_tyres = False

        # dégâts (1.0 = intact) -> 0/1/2 sur les 8 zones d'Apex
        def lvl(v: float) -> int:
            if v < 0:
                return 0
            loss = 1.0 - v
            return 0 if loss < 0.1 else 1 if loss < 0.5 else 2

        a = lvl(float(sm.car_damage.aerodynamics))
        s.dents = [a, 0, a, 0, 0, 0, 0, 0]
        if 0 <= sm.car_damage.suspension < 0.85:
            s.dents[4] = 2

        # stands
        s.in_pits = sm.in_pitlane == 1
        s.pit_state = {2: 2, 3: 3, 4: 4, 1: 1}.get(int(sm.pit_state), 0)
        s.pit_stops = int(max(0, sm.num_pitstops))
        s.penalties = int(max(0, sm.num_penalties))

        # drapeaux (pas de météo dans RaceRoom)
        f = sm.flags
        s.yellow = f.yellow == 1
        s.yellow_sectors = [k + 1 for k in range(3) if f.sector_yellow[k] == 1]
        s.blue = f.blue == 1
        s.pen_warning = f.black_and_white in (1, 2, 4)
        s.raining = 0.0
        s.wetness = 0.0

        try:
            s.car_state = {
                "lights": sm.headlights == 1,
                "limiter": s.limiter,
                "tc": int(sm.traction_control_setting),
                "abs": int(sm.abs_setting),
                "rpm": int(sm.engine_rps * 60 / (2 * math.pi)),
                "rpm_max": int(sm.max_engine_rps * 60 / (2 * math.pi)),
                "thr": round(float(sm.throttle), 2),
                "brk": round(float(sm.brake), 2),
                "bias": round(100 * (1 - sm.brake_bias), 1) if 0 < sm.brake_bias < 1 else None,
            }
        except Exception:
            s.car_state = {}

        # toutes les voitures
        classes, rows = [], []
        for i in range(n):
            d = dd[i]
            cls = class_name(d.driver_info.class_id)
            if cls not in classes:
                classes.append(cls)
            x, z = _xz(d.position)
            fr = min(1.0, max(0.0, float(d.lap_distance_fraction))) if d.lap_distance_fraction >= 0 else 0.0
            secs = sectors_from(d.sector_time_previous_self)
            rows.append(
                {
                    "x": x,
                    "z": z,
                    "id": i,
                    "spd": float(d.car_speed),
                    "off": False,
                    "f": fr,
                    "s": max(0, min(2, int(d.track_sector) - 1)) if d.track_sector > 0 else 0,
                    "c": classes.index(cls),
                    "cls": cls,
                    "p": int(d.place),
                    "cp": int(d.place_class),
                    "me": i == pi,
                    "pits": d.in_pitlane == 1,
                    "rel": "",
                    "best": None,
                    "name": _txt(d.driver_info.name),
                    "dnf": int(d.finish_status) in (2, 4, 5),
                    "laps": int(max(0, d.completed_laps)) + fr,
                    "last": sum(secs) if secs else None,
                    "car": car_name(d.driver_info.model_id),
                }
            )
        s.cars = rows
        my_cls = class_name(sm.vehicle_info.class_id)
        same = sorted((r for r in rows if r["cls"] == my_cls and r["p"] > 0), key=lambda r: r["p"])
        me_k = next((k for k, r in enumerate(same) if r["me"]), None)
        ref = s.best_lap or s.last_lap
        if not ref and s.lap_time and s.lap_frac > 0.15:
            ref = s.lap_time / s.lap_frac  # 1er tour : temps estimé d'après le tour en cours (15/12 : « pas dans le même tour »)
        my_prog = s.laps_done + s.lap_frac

        def gap(r) -> float | None:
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

        if me_k is not None:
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
                a_ = same[me_k - 1]
                s.ahead = dict(other(a_), cpos=me_k)
                a_["rel"] = "ahead"
                g = gap(a_)
                s.gap_class_ahead = g if g and g > 0 else None
            if me_k + 1 < len(same):
                b_ = same[me_k + 1]
                s.behind = dict(other(b_), cpos=me_k + 2)
                b_["rel"] = "behind"
                g = gap(b_)
                s.gap_class_behind = -g if g and g < 0 else None
        # écarts sur la piste : RaceRoom les donne directement
        s.gap_ahead = float(sm.time_delta_front) if sm.time_delta_front > 0 else None
        s.gap_behind = float(sm.time_delta_behind) if sm.time_delta_behind > 0 else None
        return s
