"""
Lecture des données de Le Mans Ultimate (mémoire partagée native "LMU_Data").

Deux sources possibles :
- LMUSource  : lit le jeu en direct (Windows, LMU lancé).
- DemoSource : simule une course pour tester sans le jeu.

Les deux renvoient un objet Snapshot avec les mêmes champs.
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent / "vendor"))

WHEELS = ("AVG", "AVD", "ARG", "ARD")  # avant gauche, avant droit, arrière gauche, arrière droit


TEAM_DRIVERS: list[str] = []  # pilotes du planning de relais (app.py), pour retrouver la voiture d'équipe
TEAM_ON = False  # planning des relais activé pour cette course (app.py)


def _fold(t: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def tank_capacity(seen: dict, car: str, fuel: float, cap: float) -> float:
    """Réservoir donné par le jeu, jamais plus petit que l'essence déjà vue à bord de cette voiture (27/12 :
    Peugeot 9X8 avec 107 litres à bord et un réservoir lu plus petit : 2 arrêts annoncés au lieu d'un)."""
    f = float(fuel or 0)
    if car and f > seen.get(car, 0.0):
        seen[car] = f
    if car and cap and seen.get(car, 0.0) > cap + 0.5:
        return seen[car]
    return cap


def lmu_gap(a, b, lap: float, track_len: float) -> float | None:
    """Écart en secondes entre deux voitures LMU (b derrière a), via l'écart au leader.
    27/12 (journal d'un joueur, course multiclasse) : quand le leader général a pris un tour à l'une des deux voitures
    et pas à l'autre, cette formule se trompe d'un tour (« P2 à 129,6 secondes » au lieu de 7, ou rien du tout :
    « il me faut un tour complet » pendant toute la course). On la vérifie avec la position sur la piste."""
    g = (b.mTimeBehindLeader - a.mTimeBehindLeader) + (b.mLapsBehindLeader - a.mLapsBehindLeader) * lap
    if lap > 0 and track_len > 0:
        pa = getattr(a, "mTotalLaps", None), getattr(a, "mLapDist", None)
        pb = getattr(b, "mTotalLaps", None), getattr(b, "mLapDist", None)
        if None in pa or None in pb:
            return g if g > 0 else None
        est = ((pa[0] + pa[1] / track_len) - (pb[0] + pb[1] / track_len)) * lap
        if est > 0 and (g <= 0 or abs(g - est) > 0.5 * lap):
            g = est
    return g if g > 0 else None


@dataclass
class Snapshot:
    connected: bool = False  # le jeu est-il lancé
    game: str = (
        "lmu"  # jeu lu : "lmu" (Le Mans Ultimate), "acevo" (Assetto Corsa EVO), "ams2" (Automobilista 2), "r3e" (RaceRoom), "acc" (ACC)
    )
    on_track: bool = False  # le joueur est-il dans une voiture
    track: str = ""
    car: str = ""
    car_class: str = ""
    car_model: str = ""  # marque et modèle (« Ferrari 499P ») : records et tour de référence par voiture
    session: str = ""  # "course", "qualif", "essais", "warmup"
    game_phase: int = 0  # 5 = vert, 6 = FCY/SC, 7 = arrêtée, 8 = terminée (le 1er a fini)
    finish_status: int = 0  # pour TA voiture : 0 = en course, 1 = arrivée, 2 = abandon, 3 = disqualifié
    time_left: float | None = None  # secondes restantes (course au temps)
    max_laps: int | None = None  # course au nombre de tours
    fixed_setup: bool = False  # setup imposé (iRacing : ARCA, rookies…) : pas de conseils de réglages
    oval: bool = False  # circuit ovale
    pit_limit: float | None = None  # vitesse limite dans la voie des stands (m/s), si le jeu la donne
    pits_open: bool | None = None  # stands ouverts (sous caution en NASCAR), si le jeu le donne
    pace: dict | None = None  # rangement derrière la pace car (iRacing) : row, line, flags, follow
    one_to_green: bool = False  # la pace car rentre à la fin de ce tour
    pos_guess: bool = False  # place devinée (avant le départ, le jeu ne la donne pas encore)
    race_laps_known: int | None = None  # durée de la course du week-end donnée par le jeu dès les essais (iRacing)
    race_min_known: int | None = None
    elapsed: float = 0.0
    laps_done: int = 0
    lap_frac: float = 0.0  # progression dans le tour en cours (0..1)
    last_lap: float | None = None
    best_lap: float | None = None
    position: int = 0
    class_position: int = 0
    num_cars: int = 0
    gap_ahead: float | None = None
    gap_behind: float | None = None
    fuel: float = 0.0  # litres
    fuel_capacity: float = 0.0
    energy: float | None = None  # énergie virtuelle 0..1 (Hypercar / LMGT3), None si absente
    tyre_wear: list = field(default_factory=lambda: [1.0] * 4)  # 1.0 = neuf
    tyre_temp: list = field(default_factory=lambda: [0.0] * 4)  # °C (couche intérieure de la gomme)
    tyre_surface_temp: list = field(default_factory=lambda: [0.0] * 4)  # °C (surface, varie très vite)
    tyre_carcass_temp: list = field(default_factory=lambda: [0.0] * 4)  # °C (carcasse, la plus stable)
    freeroam: bool = False  # AC EVO en balade (monde ouvert) : Apex se tait
    class_alone: bool = False  # seul dans sa catégorie (positions et écarts comptés au général)
    tod: float | None = None  # heure dans le jeu (secondes depuis minuit, LMU) : frise des relais, heure en jeu
    tyre_zones: list | None = None  # °C par pneu : [gauche, centre, droite] (overlay pneus), si le jeu les donne
    tyre_inner_temp: list = field(default_factory=lambda: [0.0] * 4)  # °C (couche intérieure de la gomme)
    car_state: dict = field(default_factory=dict)  # phares, contact, limiteur, essuie-glaces, TC, ABS… (Stream Deck)
    tyre_opt: float = 0.0  # température idéale des pneus (°C)
    brake_temp: list = field(default_factory=lambda: [0.0] * 4)  # °C
    tyre_pressure: list = field(default_factory=lambda: [0.0] * 4)  # kPa
    compound: str = ""
    wet_tyres: bool = False
    in_pits: bool = False
    in_garage: bool = False  # voiture dans son box du garage (LMU : écran du garage / menus de la séance)
    pit_state: int = 0  # 0 rien, 1 demandé, 2 entrée, 3 arrêté, 4 sortie
    pit_stops: int = 0
    raining: float = 0.0  # 0..1
    wetness: float = 0.0  # humidité moyenne de la piste 0..1
    air_temp: float = 0.0
    track_temp: float = 0.0
    yellow: bool = False
    fcy_state: int = 0  # LMU : état du drapeau jaune général (2 stands fermés, 4 stands ouverts…)
    yellow_sectors: list = field(default_factory=list)  # drapeaux jaunes locaux : numéros de secteur (1, 2, 3)
    blue: bool = False  # drapeau bleu montré à ta voiture (plus rapide derrière qui va te doubler)
    lap_invalid: bool = False  # tour en cours invalidé (limites de piste…)
    sectors: list | None = None  # [S1, S2, S3] du dernier tour
    ahead: dict | None = None  # voiture devant dans ta catégorie
    behind: dict | None = None  # voiture derrière dans ta catégorie
    cars: list = field(default_factory=list)  # toutes les voitures, pour la carte
    rivals: list = field(default_factory=list)  # les autres voitures de ta catégorie (place, cpos, gap, tours…)
    session_code: int = 0  # code LMU de la session (0-13)
    track_len: float = 0.0  # longueur du tour (m)
    tl_steps: int = 0  # limites de piste : avertissements cumulés
    tl_per_penalty: int = 0  # ... avant pénalité
    tl_per_point: int = 1  # pas par point de limites de piste (pour parler en points)
    dents: list = field(default_factory=lambda: [0] * 8)  # dégâts carrosserie (0, 1, 2) sur 8 zones
    flat: list = field(default_factory=lambda: [False] * 4)
    wheel_off: list = field(default_factory=lambda: [False] * 4)
    part_off: bool = False  # une pièce s'est détachée
    repair: bool = False  # réparation conseillée au prochain arrêt (rempli par les alertes)
    no_repair: bool = False  # le pilote a demandé de ne pas réparer
    repair_all: bool = False  # mécanique touchée (suspension, roue) : « Tout réparer » plutôt que la carrosserie
    gap_class_ahead: float | None = None  # écart (s) avec la voiture devant dans ta catégorie
    gap_class_behind: float | None = None
    driver: str = ""
    team: dict | None = None  # mode équipier : ta voiture d'équipe quand c'est un coéquipier qui roule
    lap_time: float | None = None  # temps écoulé dans le tour en cours (s)
    penalties: int = 0  # pénalités à purger (drive-through / stop-go)
    pen_warning: bool = False  # avertissement de la direction de course (AC EVO : drapeau noir et blanc)
    meatball: bool = False  # drapeau noir à rond orange : voiture trop abîmée (AC EVO)
    cut_gain_ms: int = 0  # temps gagné en coupant, à rendre (AC EVO)
    limiter: bool | None = None  # limiteur de vitesse des stands (None : pas de limiteur sur cette voiture)
    offline: bool | None = None  # séance hors ligne contre l'IA (None : le jeu ne le dit pas)
    speed: float = 0.0  # ta vitesse (m/s)
    gear: int = 0  # rapport engagé : -1 marche arrière, 0 point mort, 1, 2… (Stream Deck)

    @property
    def done(self) -> bool:
        """TU as fini ta session (en course : quand toi tu passes le drapeau, pas le 1er)."""
        if self.session == "course":
            return self.finish_status >= 1
        return self.game_phase == 8 or self.finish_status >= 1


def sector_index(m_sector: int) -> int:
    """LMU : 1 = secteur 1, 2 = secteur 2, 0 = secteur 3  ->  0, 1, 2."""
    return (m_sector + 2) % 3


def split_sectors(s1: float, s12: float, lap: float) -> list | None:
    """LMU donne S1, S1+S2 et le tour complet : on en tire les 3 secteurs."""
    if s1 > 0 and s12 > s1 and lap > s12:
        return [s1, s12 - s1, lap - s12]
    return None


def heading(ori) -> tuple | None:
    """Sens de la voiture sur le sol (x, z), tiré de sa matrice d'orientation : l'avant de la voiture est son -z local
    (LMU : z vers l'arrière), et chaque ligne de la matrice donne une coordonnée du monde."""
    try:
        hx, hz = -ori[0].z, -ori[2].z
    except (AttributeError, IndexError, TypeError):
        return None
    return (hx, hz) if hx * hx + hz * hz > 1e-6 else None


def dynamics_sample(tel, sc, info) -> dict:
    v = tel.mLocalVel
    speed = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
    alpha, ratio = [], []
    for w in tel.mWheels:
        lg = abs(w.mLongitudinalGroundVel)
        alpha.append(math.atan2(abs(w.mLateralGroundVel), max(lg, 1.0)))
        radius = (w.mStaticUndeflectedRadius or 33) / 100
        ratio.append((abs(w.mRotation) * radius - lg) / max(lg, 1.0))
    return {
        "lap": sc.mTotalLaps,
        "f": (sc.mLapDist / info.mLapDist) if info.mLapDist > 0 else 0.0,
        "pits": bool(sc.mInPits),
        "speed": speed,
        "lat": tel.mLocalAccel.x,
        "steer": tel.mUnfilteredSteering,
        "thr": tel.mUnfilteredThrottle,
        "brk": tel.mUnfilteredBrake,
        "gear": tel.mGear,  # compteur des overlays, 50 fois par seconde
        "rpm": tel.mEngineRPM,
        "rpm_max": tel.mEngineMaxRPM,
        "alpha": alpha,
        "ratio": ratio,
        "temps": [[t - 273.15 for t in w.mTemperature] for w in tel.mWheels],
        "opt": tel.mWheels[0].mOptimalTemp,
        "ride": [tel.mFrontRideHeight, tel.mRearRideHeight],
        "wride": [w.mRideHeight for w in tel.mWheels],  # garde au sol à chaque roue (fiche 7 : l'avant reste à 0 ?)
        # relevé suspension (suspension.py) : débattement par roue (m), accélération verticale, appui avant / arrière
        "defl": [w.mSuspensionDeflection for w in tel.mWheels],
        "load": [w.mTireLoad for w in tel.mWheels],  # N : roue qui décolle après une bosse (amortisseurs rapides)
        "vacc": tel.mLocalAccel.y,
        "dfa": [tel.mFrontDownforce, tel.mRearDownforce],
        "tc": tel.mTC,
        "abs": tel.mABS,
        "bias": tel.mRearBrakeBias,
        "tcslip": tel.mTCSlip,
        "tccut": tel.mTCCut,
        "map": tel.mMotorMap,
        "farb": tel.mFrontAntiSway,
        "rarb": tel.mRearAntiSway,
        "btemp": [w.mBrakeTemp - 273.15 for w in tel.mWheels],
        "eng": [float(tel.mEngineWaterTemp), float(tel.mEngineOilTemp)],  # °C (eau, huile)
        # trajectoire : position sur la largeur de la piste et roues sur un vibreur (conseils de ligne)
        "pl": sc.mPathLateral,
        "edge": sc.mTrackEdge,
        "curb": sum(1 for w in tel.mWheels if int(w.mSurfaceType) == 5),
    }


def _txt(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def _session_name(code: int) -> str:
    if code >= 10:
        return "course"
    if code == 9:
        return "warmup"
    if code >= 5:
        return "qualif"
    return "essais"


class LMUSource:
    """Lecture en direct de la mémoire partagée de LMU."""

    game = "lmu"

    def __init__(self) -> None:
        from pyLMUSharedMemory import lmu_data, lmu_mmap

        self._mm = lmu_mmap.MMapControl(lmu_data.LMUConstants.LMU_SHARED_MEMORY_FILE, lmu_data.LMUObjectOut)
        self._mm.create(0)  # copie : évite les données à moitié écrites
        # 2e accès, direct (sans copie), pour la lecture rapide de la dynamique
        self._fast = lmu_mmap.MMapControl(lmu_data.LMUConstants.LMU_SHARED_MEMORY_FILE, lmu_data.LMUObjectOut)
        self._fast.create(1)
        self._player_sc = 0
        self._alive_t = 0.0  # dernière fois où l'interface web de LMU (port 6397) a répondu
        self._probe_t = 0.0
        self._last_et = None  # temps de séance : s'il avance, le jeu tourne

    def _game_alive(self, et: float | None = None) -> bool:
        """La mémoire partagée garde les dernières données après la fermeture du jeu :
        on vérifie aussi que LMU répond encore sur son port local (6397)."""
        now = time.time()
        if et is not None and et != self._last_et:
            if self._last_et is not None:
                self._alive_t = now  # secours si le port est bloqué : la séance avance
            self._last_et = et
        if now - self._probe_t > 3:
            self._probe_t = now
            try:
                import socket

                socket.create_connection(("127.0.0.1", 6397), timeout=0.3).close()
                self._alive_t = now
            except OSError:
                pass
        return now - self._alive_t < 20

    def close(self) -> None:
        self._mm.close()
        self._fast.close()

    def fast_sample(self) -> dict | None:
        """Lecture légère (~50 fois/s) de la dynamique de ta voiture."""
        d = self._fast.data
        if not d.generic.gameVersion or not d.telemetry.playerHasVehicle:
            return None
        tel = d.telemetry.telemInfo[d.telemetry.playerVehicleIdx]
        info = d.scoring.scoringInfo
        vs = d.scoring.vehScoringInfo
        if not vs[self._player_sc].mIsPlayer:
            n = min(info.mNumVehicles, len(vs))
            self._player_sc = next((i for i in range(n) if vs[i].mIsPlayer), 0)
        sc = vs[self._player_sc]
        return dynamics_sample(tel, sc, info)

    def spot_sample(self) -> dict | None:
        """Positions de toutes les voitures (lecture rapide) pour le spotter."""
        d = self._fast.data
        t = d.telemetry
        if not d.generic.gameVersion or not t.playerHasVehicle:
            return None
        me = t.telemInfo[t.playerVehicleIdx]
        others, cars = [], []
        for i in range(min(t.activeVehicles, len(t.telemInfo))):
            if i == t.playerVehicleIdx:
                continue
            v = t.telemInfo[i]
            p = v.mPos
            others.append((p.x, p.z))
            cars.append({"id": v.mID, "x": p.x, "z": p.z, "h": heading(v.mOri)})  # pour le radar
        return {"me": (me.mPos.x, me.mPos.z), "others": others, "t": me.mElapsedTime, "me_h": heading(me.mOri), "cars": cars}

    # ------------------------------------------------------------ mode équipier
    _team_car = None  # nom de la voiture d'équipe (tel que LMU l'écrit, avec le numéro)

    def _remember_team_car(self, vehicle: str, track: str) -> None:
        if vehicle and vehicle != self._team_car:
            self._team_car = vehicle
            try:
                from paths import DATA

                (DATA / "equipe.json").write_text(json.dumps({"vehicle": vehicle, "track": track, "t": time.time()}), encoding="utf-8")
            except Exception:
                pass

    def _team_watch(self, d, info) -> dict | None:
        """Quand ce n'est pas toi qui roules : retrouve ta voiture d'équipe dans le classement
        (la dernière voiture que tu as pilotée, ou celle d'un pilote de ton planning de relais)."""
        n = min(info.mNumVehicles, len(d.scoring.vehScoringInfo))
        if n <= 0:
            return None
        # course finie : au retour au garage, LMU rend ta voiture à un pilote IA (« Haerdter roule », 23/11)
        if int(getattr(info, "mGamePhase", 0)) == 8:
            return None
        # un coéquipier, ça n'existe qu'en ligne (client d'un serveur) ou avec le planning des relais activé
        mode = int(getattr(info, "mGameMode", 0) or 0)
        if mode != getattr(self, "_mode_logged", None):
            self._mode_logged = mode
            print(f"  LMU : mode de jeu {mode} ({'en ligne' if mode == 2 else 'hors ligne ou hôte'})")
        if mode != 2 and not TEAM_ON:
            return None
        # seulement les voitures pilotées par un autre humain (en ligne) : hors ligne, la voiture que tu
        # as pilotée hier peut être conduite par l'IA (ex. TDS #14 hors ligne -> « Mode équipier » en solo)
        vs = [d.scoring.vehScoringInfo[i] for i in range(n)]
        # jamais ta propre voiture, même si ton nom en jeu n'est pas celui que j'ai retenu (« l jeorgelin »)
        vs = [v for v in vs if int(getattr(v, "mControl", 2)) == 2 and not getattr(v, "mIsPlayer", False)]
        if not vs:
            return None
        if self._team_car is None:
            try:
                from paths import DATA

                j = json.loads((DATA / "equipe.json").read_text(encoding="utf-8"))
                # la voiture d'équipe retenue ne vaut que pour CETTE course : même circuit et notée il y a moins de 30 h.
                # Avant, celle d'une course précédente restait, et si un autre joueur avait ce nom de voiture,
                # Apex suivait ce joueur au lieu du coéquipier (retour d'Akira, 28/11)
                fresh = j.get("track") == _txt(info.mTrackName) and time.time() - float(j.get("t") or 0) < 30 * 3600
                self._team_car = (j.get("vehicle") or "") if fresh else ""
            except Exception:
                self._team_car = ""
        me = getattr(self, "_me_name", "")
        car = None
        if TEAM_DRIVERS:
            # d'abord les noms du planning des relais : c'est ce que le pilote a indiqué lui-même
            def words(x):
                return {w for w in re.split(r"[^a-z0-9]+", _fold(x)) if len(w) >= 3}

            mates = [words(x) for x in TEAM_DRIVERS]
            hits = [v for v in vs if _txt(v.mDriverName) != me and any(m & words(_txt(v.mDriverName)) for m in mates if m)]
            if len(hits) > 1 and self._team_car:  # deux pilotes au nom proche : la voiture d'équipe départage
                hits = [v for v in hits if _txt(v.mVehicleName) == self._team_car] or hits
            car = hits[0] if hits else None
        if car is None:
            # même séance : ta voiture garde son numéro (mID) quand un coéquipier prend le volant
            # Le numéro peut être repris par un autre joueur quand tu quittes ta voiture (11/12 : Laurent en LMP2,
            # « Mode équipier : c'est Khames qui roule » dans une BMW GT3) : il faut aussi la même voiture.
            tid = getattr(self, "_team_id", None)
            if tid and tid[0] == int(info.mSession):
                car = next((v for v in vs if v.mID == tid[1] and (not self._team_car or _txt(v.mVehicleName) == self._team_car)), None)
        if car is None and self._team_car and TEAM_ON:
            # sinon par le nom de la voiture, seulement si le planning des relais est activé (on court en équipe)
            # et s'il n'y en a qu'une : en ligne, plusieurs joueurs prennent souvent la même voiture (même nom,
            # même numéro), et Apex annonçait au départ « Mode équipier : c'est X qui roule » pour un inconnu
            # alors qu'on roule seul (retour du 06/12)
            same_name = [v for v in vs if _txt(v.mVehicleName) == self._team_car]
            car = same_name[0] if len(same_name) == 1 else None
            if car is not None and re.search(r"custom team", self._team_car, re.I):
                # 27/12 (joueur en ligne) : « 9x8 Wing Custom Team 2026 #397 » est le nom générique des voitures
                # aux couleurs perso : un inconnu avec le même nom passait pour le coéquipier (« c'est Personne qui roule »)
                car = None
        if car is None or (getattr(self, "_me_name", "") and _txt(car.mDriverName) == self._me_name):
            return None  # personne d'autre au volant (c'est toi, au garage ou en spectateur)
        if not getattr(self, "_team_logged", False) or self._team_logged != _txt(car.mDriverName):
            self._team_logged = _txt(car.mDriverName)
            print(f"  Mode équipier : {self._team_logged} roule ({_txt(car.mVehicleName)}, P{car.mPlace})")
        cls = car.mVehicleClass
        allv = [d.scoring.vehScoringInfo[i] for i in range(n)]
        same = sorted((v for v in allv if v.mVehicleClass == cls), key=lambda v: v.mPlace)
        k = next((i for i, v in enumerate(same) if v.mID == car.mID), 0)
        lap = car.mLastLapTime if car.mLastLapTime > 0 else (car.mBestLapTime if car.mBestLapTime > 0 else 0)

        def gap(a, b):
            g = lmu_gap(a, b, lap, getattr(info, "mLapDist", 0) or 0)
            return round(g, 1) if g is not None else None

        ahead = same[k - 1] if k > 0 else None
        behind = same[k + 1] if k + 1 < len(same) else None
        # relais en cours : tours depuis son dernier arrêt (le jeu donne le nombre d'arrêts, on note le tour de l'arrêt)
        stint = getattr(self, "_team_stint", None)
        if stint is None or stint[0] != (_txt(car.mDriverName), car.mNumPitstops):
            stint = self._team_stint = ((_txt(car.mDriverName), car.mNumPitstops), car.mTotalLaps)
        # gomme des pneus : le jeu la donne pour toutes les voitures (comme dans TinyPedal)
        compound = dmg = None
        try:
            tall = d.telemetry
            for i in range(min(int(tall.activeVehicles), len(tall.telemInfo))):
                tv = tall.telemInfo[i]
                if tv.mID == car.mID:
                    fr, rr = _txt(tv.mFrontTireCompoundName), _txt(tv.mRearTireCompoundName)
                    compound = fr if not rr or rr == fr else f"{fr} / {rr}"
                    try:  # 20/12 : dégâts de la voiture d'équipe aussi (schéma sur le tableau de bord en mode équipier)
                        from overlays import damage_pct, damage_zones

                        dz = damage_zones(SimpleNamespace(game="lmu", dents=list(tv.mDentSeverity), part_off=bool(tv.mDetached)))
                        dmg = {
                            "zones": dz,
                            "pct": damage_pct(dz),
                            "flat": [bool(w.mFlat) for w in tv.mWheels],
                            "off": [bool(w.mDetached) for w in tv.mWheels],
                        }
                    except Exception:
                        dmg = None
                    break
        except Exception:
            compound = dmg = None

        def secs(s1, s2, lap):
            # le jeu donne le secteur 1, puis secteur 1 + 2 cumulés, puis le tour : on remet chaque secteur à part
            if s1 <= 0 or s2 <= s1 or lap <= s2:
                return None
            return [round(s1, 3), round(s2 - s1, 3), round(lap - s2, 3)]

        return {
            "driver": _txt(car.mDriverName),
            "car": _txt(car.mVehicleName),
            "track": _txt(info.mTrackName),
            "session": _session_name(info.mSession),
            "place": car.mPlace,
            "cpos": k + 1,
            "class": _txt(cls),
            "laps": car.mTotalLaps,
            "last": car.mLastLapTime if car.mLastLapTime > 0 else None,
            "best": car.mBestLapTime if car.mBestLapTime > 0 else None,
            "pits": bool(car.mInPits),
            "stops": car.mNumPitstops,
            "stint_laps": max(0, car.mTotalLaps - stint[1]),
            "compound": compound or None,
            "sectors": secs(car.mLastSector1, car.mLastSector2, car.mLastLapTime),
            "blue": int(getattr(car, "mFlag", 0) or 0) == 6,
            "penalties": car.mNumPenalties,
            "time_left": max(0.0, info.mEndET - info.mCurrentET) if info.mEndET > 0 else None,
            "damage": dmg,
            "elapsed": info.mCurrentET,  # planning des relais : il suit aussi les relais du coéquipier
            "phase": info.mGamePhase,
            "ahead": {"name": _txt(ahead.mDriverName), "cpos": k, "gap": gap(ahead, car)} if ahead else None,
            "behind": {"name": _txt(behind.mDriverName), "cpos": k + 2, "gap": gap(car, behind)} if behind else None,
        }

    @staticmethod
    def _spectator_fill(s, d, info) -> None:
        """Mode équipier : la météo et la position des voitures (carte du planning des relais), que LMU donne aussi
        quand ce n'est pas toi qui roules. 20/12 (Laurent, 6 h) : carte sans voitures et météo à 0°."""
        s.raining, s.wetness = info.mRaining, info.mAvgPathWetness
        s.air_temp, s.track_temp = info.mAmbientTemp, info.mTrackTemp
        n = min(info.mNumVehicles, len(d.scoring.vehScoringInfo))
        for i in range(n):
            v = d.scoring.vehScoringInfo[i]
            s.cars.append(
                {
                    "x": v.mPos.x,
                    "z": v.mPos.z,
                    "id": v.mID,
                    "cls": _txt(v.mVehicleClass),
                    "p": v.mPlace,
                    "me": False,
                    "pits": bool(v.mInPits),
                    "name": _txt(v.mDriverName),
                    "f": (v.mLapDist / info.mLapDist) if info.mLapDist > 0 else 0.0,
                    "s": sector_index(v.mSector),  # la carte apprend aussi les secteurs (trackmap)
                }
            )

    def read(self) -> Snapshot:
        self._mm.update()
        d = self._mm.data
        s = Snapshot()
        if not d.generic.gameVersion or not self._game_alive(float(d.scoring.scoringInfo.mCurrentET)):
            return s
        s.connected = True

        tel_all = d.telemetry
        info = d.scoring.scoringInfo
        if not tel_all.playerHasVehicle:
            s.team = self._team_watch(d, info)
            if s.team:
                self._spectator_fill(s, d, info)
            return s

        tel = tel_all.telemInfo[tel_all.playerVehicleIdx]
        n = min(info.mNumVehicles, len(d.scoring.vehScoringInfo))
        sc = None
        for i in range(n):
            v = d.scoring.vehScoringInfo[i]
            if v.mIsPlayer:
                sc = v
                break
        if sc is None:
            s.team = self._team_watch(d, info)
            if s.team:
                self._spectator_fill(s, d, info)
            return s
        s.on_track = True
        self._remember_team_car(_txt(sc.mVehicleName), _txt(info.mTrackName))
        self._team_id = (int(info.mSession), sc.mID)
        self._me_name = _txt(sc.mDriverName)

        s.track = _txt(info.mTrackName)
        s.car = _txt(sc.mVehicleName)
        s.car_class = _txt(sc.mVehicleClass)
        s.car_model = _txt(getattr(tel, "mVehicleModel", b"")) or s.car
        s.session = _session_name(info.mSession)
        s.game_phase = info.mGamePhase
        s.elapsed = info.mCurrentET
        tod = float(getattr(info, "mTimeOfDay", -1) or 0)
        s.tod = tod if 0 <= tod <= 86400 else None
        if 0 < info.mMaxLaps < 10000:
            s.max_laps = info.mMaxLaps
        if info.mEndET > 0:
            s.time_left = max(0.0, info.mEndET - info.mCurrentET)

        s.laps_done = sc.mTotalLaps
        if info.mLapDist > 0:
            s.lap_frac = min(1.0, max(0.0, sc.mLapDist / info.mLapDist))
        s.last_lap = sc.mLastLapTime if sc.mLastLapTime > 0 else None
        s.best_lap = sc.mBestLapTime if sc.mBestLapTime > 0 else None
        s.position = sc.mPlace
        s.blue = int(getattr(sc, "mFlag", 0) or 0) == 6
        s.num_cars = n

        # position dans la catégorie
        cls = sc.mVehicleClass
        if sum(1 for i in range(n) if d.scoring.vehScoringInfo[i].mVehicleClass == cls) <= 1 < n:
            # seul dans sa catégorie (Camaro « Innovative » à Indianapolis, 08/12 : Apex disait « P1, tu es en tête »
            # au milieu du peloton GT3) : on compte au général, comme si tout le monde était dans la même catégorie
            cls = None
        s.class_alone = cls is None
        s.class_position = 1 + sum(
            1
            for i in range(n)
            if (cls is None or d.scoring.vehScoringInfo[i].mVehicleClass == cls) and d.scoring.vehScoringInfo[i].mPlace < sc.mPlace
        )

        s.lap_invalid = bool(tel.mLapInvalidated)
        s.sectors = split_sectors(sc.mLastSector1, sc.mLastSector2, sc.mLastLapTime)
        same = sorted(
            (d.scoring.vehScoringInfo[i] for i in range(n) if cls is None or d.scoring.vehScoringInfo[i].mVehicleClass == cls),
            key=lambda v: v.mPlace,
        )
        me = next((k for k, v in enumerate(same) if v.mIsPlayer), None)

        def gap(a, b):
            """Écart en secondes entre deux voitures (b derrière a), via l'écart au leader."""
            lap = sc.mLastLapTime if sc.mLastLapTime > 0 else (sc.mBestLapTime if sc.mBestLapTime > 0 else 0)
            return lmu_gap(a, b, lap, info.mLapDist)

        def other(v):
            return {
                "id": v.mID,
                "name": _txt(v.mDriverName),
                "car": _txt(v.mVehicleName),
                "laps": v.mTotalLaps,
                "place": v.mPlace,
                "last_lap": v.mLastLapTime if v.mLastLapTime > 0 else None,
                "sectors": split_sectors(v.mLastSector1, v.mLastSector2, v.mLastLapTime),
                "in_pits": bool(v.mInPits),
            }

        # toute ta catégorie, pour les questions sur une position précise (« où est P6 ? »)
        if me is not None:
            for k, v in enumerate(same):
                if v.mIsPlayer:
                    continue
                o = other(v)
                o["cpos"] = k + 1
                g = gap(v, sc) if k < me else gap(sc, v)
                o["gap"] = (g if k < me else -g) if g is not None else None  # > 0 : devant toi
                o["best"] = v.mBestLapTime if v.mBestLapTime > 0 else None
                s.rivals.append(o)
        if me is not None:
            s.ahead = dict(other(same[me - 1]), cpos=me) if me > 0 else None
            s.behind = dict(other(same[me + 1]), cpos=me + 2) if me + 1 < len(same) else None
            if s.ahead:
                s.gap_class_ahead = gap(same[me - 1], sc)
            if s.behind:
                s.gap_class_behind = gap(sc, same[me + 1])

        # hors ligne contre l'IA (aucun autre humain, mControl 2 = joueur distant) : mode découverte plus rapide
        try:
            s.offline = not any(int(getattr(d.scoring.vehScoringInfo[i], "mControl", 1)) == 2 for i in range(n))
        except Exception:
            s.offline = None
        # toutes les voitures pour la carte
        ahead_id = same[me - 1].mID if me is not None and me > 0 else None
        behind_id = same[me + 1].mID if me is not None and me + 1 < len(same) else None
        classes = []
        for i in range(n):
            v = d.scoring.vehScoringInfo[i]
            c = _txt(v.mVehicleClass)
            if c not in classes:
                classes.append(c)
            spd = math.sqrt(v.mLocalVel.x**2 + v.mLocalVel.y**2 + v.mLocalVel.z**2)
            edge = abs(v.mTrackEdge)
            s.cars.append(
                {
                    "x": v.mPos.x,
                    "z": v.mPos.z,
                    "id": v.mID,
                    "spd": spd,
                    "off": edge > 2 and abs(v.mPathLateral) > edge + 1.5,
                    "f": (v.mLapDist / info.mLapDist) if info.mLapDist > 0 else 0.0,
                    "s": sector_index(v.mSector),
                    "c": classes.index(c),
                    "cls": c,
                    "p": v.mPlace,
                    "me": bool(v.mIsPlayer),
                    "pits": bool(v.mInPits),
                    "rel": "ahead" if v.mID == ahead_id else "behind" if v.mID == behind_id else "",
                    "best": v.mBestLapTime if v.mBestLapTime > 0 else None,
                    "name": _txt(v.mDriverName),
                    "dnf": int(v.mFinishStatus) in (2, 3),  # abandon / disqualifié
                    "laps": v.mTotalLaps + ((v.mLapDist / info.mLapDist) if info.mLapDist > 0 else 0.0),
                    # mode pitwall : classement détaillé
                    "car": _txt(v.mVehicleName),
                    "stops": int(v.mNumPitstops),
                    "last": v.mLastLapTime if v.mLastLapTime > 0 else None,
                    "sec": split_sectors(v.mLastSector1, v.mLastSector2, v.mLastLapTime),
                    "tbl": float(v.mTimeBehindLeader),
                    "lbl": int(v.mLapsBehindLeader),
                }
            )
        s.session_code = info.mSession
        s.track_len = info.mLapDist
        s.tl_steps = tel.mTrackLimitsSteps
        s.tl_per_penalty = info.mTrackLimitsStepsPerPenalty
        s.tl_per_point = max(1, int(getattr(info, "mTrackLimitsStepsPerPoint", 1) or 1))
        s.dents = list(tel.mDentSeverity)
        s.flat = [bool(w.mFlat) for w in tel.mWheels]
        s.wheel_off = [bool(w.mDetached) for w in tel.mWheels]
        s.part_off = bool(tel.mDetached)
        s.driver = _txt(sc.mDriverName)
        s.penalties = max(0, int(sc.mNumPenalties))
        s.finish_status = int(sc.mFinishStatus)
        lt = tel.mElapsedTime - tel.mLapStartET
        s.lap_time = lt if 0 <= lt < 3600 else None

        s.gap_ahead = tel.mTimeGapCarAhead if tel.mTimeGapCarAhead > 0 else None
        s.gap_behind = tel.mTimeGapCarBehind if tel.mTimeGapCarBehind > 0 else None

        s.limiter = bool(tel.mSpeedLimiter) if getattr(tel, "mSpeedLimiterAvailable", 1) else None
        s.speed = math.sqrt(tel.mLocalVel.x**2 + tel.mLocalVel.y**2 + tel.mLocalVel.z**2)
        s.gear = int(tel.mGear)

        s.fuel = tel.mFuel
        try:
            s.car_state = {
                "lights": bool(tel.mHeadlights),
                "ign": int(tel.mIgnitionStarter),
                "rpm": int(tel.mEngineRPM),
                "rpm_max": int(tel.mEngineMaxRPM),
                "thr": round(float(tel.mUnfilteredThrottle), 2),
                "brk": round(float(tel.mUnfilteredBrake), 2),
                "limiter": bool(tel.mSpeedLimiter),
                "wipers": int(tel.mWiperState),
                "tc": int(tel.mTC),
                "tc_max": int(tel.mTCMax),
                "tcslip": int(tel.mTCSlip),
                "tccut": int(tel.mTCCut),
                "abs": int(tel.mABS),
                "abs_max": int(tel.mABSMax),
                "map": int(tel.mMotorMap),
                "map_max": int(tel.mMotorMapMax),
                "bias": round(100 * (1 - tel.mRearBrakeBias), 1) if 0 < tel.mRearBrakeBias < 1 else None,
            }
        except (AttributeError, ValueError):
            s.car_state = {}
        s.fuel_capacity = tel.mFuelCapacity
        # 27/12 (Peugeot 9X8 à Monza, 90 min) : LMU donnait un réservoir plus petit que l'essence dans la voiture
        # (107 litres à bord) ; Apex croyait le relais limité à ~17 tours et annonçait 2 arrêts au lieu d'un.
        # Le réservoir ne peut pas être plus petit que ce qu'on y a déjà vu pour cette voiture
        if getattr(self, "_fuel_seen", None) is None:
            self._fuel_seen = {}
        s.fuel_capacity = tank_capacity(self._fuel_seen, s.car, s.fuel, s.fuel_capacity)
        s.energy = tel.mVirtualEnergy if tel.mVirtualEnergy > 0 else None

        w = tel.mWheels
        s.tyre_wear = [w[i].mWear for i in range(4)]
        # température annoncée : couche de gomme intérieure (stable, c'est elle qui donne le grip et
        # c'est ce qu'affichent le jeu et les outils). La surface refroidit très vite dans les lignes droites
        # (un joueur avait 60 °C annoncés pour 85 °C en jeu) ; on la garde seulement en secours.
        surf = [sum(w[i].mTemperature) / 3 - 273.15 for i in range(4)]
        inner = [sum(w[i].mTireInnerLayerTemperature) / 3 - 273.15 for i in range(4)]
        carc = [w[i].mTireCarcassTemperature - 273.15 for i in range(4)]
        # la couche intérieure correspond à ce qu'affiche le jeu (vérifié en GT3 : 69 °C des deux côtés)
        s.tyre_temp = [n if -30 < n < 250 else t for n, t in zip(inner, surf)]
        s.tyre_surface_temp = surf
        s.tyre_carcass_temp = carc
        s.tyre_inner_temp = inner
        s.tyre_zones = [[round(t - 273.15, 1) for t in w[i].mTireInnerLayerTemperature] for i in range(4)]
        s.tyre_pressure = [w[i].mPressure for i in range(4)]
        s.tyre_opt = float(w[0].mOptimalTemp)
        s.brake_temp = [float(w[i].mBrakeTemp) - 273.15 for i in range(4)]  # LMU donne des kelvins, comme les pneus
        s.compound = _txt(tel.mFrontTireCompoundName)
        name = s.compound.lower()
        s.wet_tyres = any(k in name for k in ("wet", "rain", "pluie", "inter"))

        s.in_pits = bool(sc.mInPits)
        s.in_garage = bool(getattr(sc, "mInGarageStall", False))
        s.pit_state = sc.mPitState
        s.pit_stops = sc.mNumPitstops

        s.raining = info.mRaining
        s.wetness = info.mAvgPathWetness
        s.air_temp = info.mAmbientTemp
        s.track_temp = info.mTrackTemp
        y = info.mYellowFlagState
        if isinstance(y, bytes):
            y = y[0] if y else 0
        if y > 127:
            y -= 256
        s.yellow = 1 <= y <= 6 or s.game_phase == 6
        s.fcy_state = y  # 2 = stands fermés, 3 = voie des stands ouverte aux leaders, 4 = stands ouverts
        # jaunes locaux par secteur. L'ordre des cases n'est pas documenté : on pensait « comme mSector »
        # (case 0 = secteur 3), mais un pilote sorti au secteur 1 s'est entendu dire « jaune secteur 3 ».
        # On part donc de l'ordre direct (case 0 = secteur 1) et on vérifie à chaque nouveau jaune avec les
        # voitures arrêtées ou très lentes : l'ordre qui tombe dans leur secteur gagne un point.
        try:
            raw = [int(v) for v in info.mSectorFlag]
            old = getattr(self, "_sf_raw", raw)
            votes = self.__dict__.setdefault("_sf_votes", {"direct": 0, "decale": 0})
            slow = {c["s"] for c in s.cars if not c.get("pits") and c.get("spd", 99) < 10}
            for i, v in enumerate(raw):
                if v == 1 and old[i] != 1 and slow:
                    ok_d, ok_r = i in slow, sector_index(i) in slow
                    if ok_d != ok_r:
                        votes["direct" if ok_d else "decale"] += 1
                        print(
                            f"  Drapeaux de secteur : case {i}, voitures lentes au secteur "
                            f"{sorted(x + 1 for x in slow)} -> ordre {'direct' if ok_d else 'décalé'} ({votes})"
                        )
            order = (lambda i: sector_index(i)) if votes["decale"] > votes["direct"] else (lambda i: i)
            s.yellow_sectors = sorted(order(i) + 1 for i, v in enumerate(raw) if v == 1)
            if raw != old:
                print(f"  Drapeaux de secteur : {raw} -> secteurs {s.yellow_sectors}")
            self._sf_raw = raw
        except Exception:
            pass
        return s


GAME_LABELS = {
    "lmu": "Le Mans Ultimate",
    "acevo": "Assetto Corsa EVO",
    "ams2": "Automobilista 2",
    "r3e": "RaceRoom",
    "acc": "Assetto Corsa Competizione",
    "rf2": "rFactor 2",
    "ac1": "Assetto Corsa",
    "iracing": "iRacing",
}


class AutoSource:
    """Choisit tout seul le jeu lancé : Assetto Corsa EVO ou Automobilista 2 s'il tourne, sinon Le Mans Ultimate."""

    def __init__(self) -> None:
        from acc import ACCSource
        from ac1 import AC1Source
        from rf2 import RF2Source
        from acevo import ACEvoSource
        from ams2 import AMS2Source
        from iracing import IRacingSource
        from raceroom import R3ESource

        self.lmu = LMUSource()
        self.acevo = ACEvoSource()
        self.ams2 = AMS2Source()
        self.r3e = R3ESource()
        self.acc = ACCSource()
        self.rf2 = RF2Source()
        self.ac1 = AC1Source()
        self.iracing = IRacingSource()
        self.cur = self.lmu
        self._check = 0.0

    def _pick(self):
        now = time.time()
        if now - self._check > 2:
            self._check = now
            new = self.lmu
            for src in (self.ac1, self.acevo, self.ams2, self.r3e, self.acc, self.rf2, self.iracing):
                try:
                    if src.alive():
                        new = src
                        break
                except Exception:
                    pass
            if new is not self.cur:
                if new is self.lmu:  # aucun autre jeu : LMU par défaut, qu'il tourne ou non (18/12 : « LMU détecté » trompeur)
                    print("  Plus d'autre jeu lancé : Apex lit Le Mans Ultimate (ou attend un jeu)")
                else:
                    print(f"  Jeu détecté : {GAME_LABELS.get(new.game, 'Le Mans Ultimate')}")
                self.cur = new
        return self.cur

    STALE_S = 6.0  # s sans que le temps de séance avance (en piste) = données figées

    def read(self) -> Snapshot:
        s = self._pick().read()
        # serveur planté / éjecté de la session : le jeu laisse la dernière image en mémoire, et Apex
        # répétait « voiture arrêtée avant le virage 5 » pendant 7 minutes (19/11). Temps figé = plus en piste.
        now = time.monotonic()
        # au lancement d'Apex (ou au changement de jeu), la mémoire peut contenir la séance d'avant :
        # tant que le temps de séance n'a pas bougé une fois, on ne fait rien (pas de vieux drapeau ni de vieux tour invalidé)
        if self.cur is not getattr(self, "_moved_src", None):
            self._moved_src, self._moved, self._el0 = self.cur, False, s.elapsed
        if not self._moved:
            if s.elapsed and s.elapsed != self._el0:
                self._moved = True
            else:
                s.on_track, s.cars = False, []
                return s
        if s.on_track and s.elapsed and s.elapsed == getattr(self, "_el", None):
            if now - self._el_t > self.STALE_S:
                if not getattr(self, "stale", False):
                    print("  Données du jeu figées (session quittée, serveur planté ou pause) : Apex se met en attente")
                self.stale = True
                s.on_track, s.cars = False, []
        else:
            if getattr(self, "stale", False) and s.on_track:
                print("  Données du jeu reprises")
            self._el, self._el_t, self.stale = s.elapsed, now, False
        return s

    def fast_sample(self) -> dict | None:
        return None if getattr(self, "stale", False) else self.cur.fast_sample()

    def spot_sample(self) -> dict | None:
        return None if getattr(self, "stale", False) else self.cur.spot_sample()

    def close(self) -> None:
        for src in (self.lmu, self.acevo, self.ams2, self.r3e, self.acc, self.rf2, self.ac1, self.iracing):
            try:
                src.close()
            except Exception:
                pass


def demo_track(f: float) -> tuple[float, float]:
    """Circuit imaginaire pour la démo (coordonnées en mètres)."""
    a = 2 * math.pi * f
    x = 900 * math.sin(a) + 160 * math.sin(2 * a)
    z = 480 * math.cos(a) + 110 * math.cos(3 * a) + 60 * math.sin(2 * a)
    return x, z


# Course de démo (24/12) : un vrai plateau, inventé. Pour chaque voiture : nom, catégorie, avance au départ sur toi (s),
# temps au tour (s), tours où elle s'arrête au stand, temps perdu par l'arrêt (s). Weber (juste devant, un peu plus lent)
# et Dupont (juste derrière, un peu plus rapide) se battent avec toi ; Tanaka et Novak font deux arrêts, les autres un.
# Les LMGT3, plus lentes, sont devant toi sur la piste mais un tour derrière au classement : tu les rattrapes une à une.
DEMO_FIELD = [
    ["M. Rossi", "Hypercar", 9.0, 97.7, [21], 34.0],
    ["K. Tanaka", "Hypercar", 6.0, 97.9, [9, 18], 32.0],
    ["S. Weber", "Hypercar", 2.6, 98.6, [20], 34.0],
    ["J. Dupont", "Hypercar", -1.6, 98.0, [19], 33.0],
    ["A. García", "Hypercar", -5.0, 98.3, [21], 34.0],
    ["T. Novak", "Hypercar", -9.0, 98.6, [10, 20], 33.0],
    ["E. Moreau", "Hypercar", -14.0, 98.9, [22], 35.0],
    ["R. Silva", "Hypercar", -18.0, 99.2, [20], 34.0],
    ["L. Bianchi", "LMGT3", 20.0, 110.4, [12], 38.0],
    ["P. Jansen", "LMGT3", 29.0, 110.9, [11], 39.0],
    ["C. Evans", "LMGT3", 38.0, 111.3, [12], 38.0],
    ["H. Sato", "LMGT3", 47.0, 111.6, [11], 38.0],
    ["F. Keller", "LMGT3", 56.0, 110.7, [13], 40.0],
    ["N. Petit", "LMGT3", 65.0, 112.0, [12], 39.0],
    ["D. Costa", "LMGT3", 74.0, 111.1, [13], 38.0],
]
DEMO_SPLIT = [0.326, 0.392, 0.282]  # part de chaque secteur dans le tour du circuit de démo
DEMO_CORNERS = [[0.172, 0.25], [0.466, 0.512], [0.757, 0.826]]  # virages du tracé de démo (là où il tourne fort)
DEMO_COSTLY = 2  # le virage qui ne passe pas pareil à chaque tour (« où je perds du temps ? »)


class DemoSource:
    """Course simulée (accélérée x10) pour tester l'appli sans lancer le jeu.

    Hypercar, 45 minutes, réservoir 90 L, énergie virtuelle ~22 tours, la pluie arrive vers la mi-course. La voiture
    rentre au stand quand l'ingénieur annonce "box". 24/12 : un vrai plateau (DEMO_FIELD) pour montrer les nouveautés :
    les autres s'arrêtent vraiment (stratégie des rivaux, « où je ressors »), Weber (noté propre) qu'on rattrape,
    Keller en LMGT3 (noté dangereux) qu'on prend un tour, un virage qui ne passe pas pareil à chaque tour (virages qui
    coûtent) ; ton arrêt au stand coûte enfin du temps, comme dans le jeu.
    """

    SPEED = 10.0  # 1 seconde réelle = 10 secondes de course
    LAP = 98.0  # temps au tour de base (s)
    PIT = 34.0  # s perdues par ton arrêt
    NOTED = {"dangereux": ["F. Keller"], "propre": ["S. Weber"]}  # pilotes déjà notés dans la démo (pilotes.py)

    def __init__(self) -> None:
        self.clock = time.monotonic  # les tests le remplacent pour faire avancer la course
        self.t0 = self.clock()
        self.race_len = 45 * 60
        self.fuel = 90.0
        self.energy = 1.0
        self.wear = [1.0, 1.0, 1.0, 1.0]
        self.wet_tyres = False
        self.laps = 0
        self.lap_start = 0.0
        self.pause = 0.0  # temps passé arrêté au stand pendant ce tour
        self.lap_time = self._lap_time()  # temps à rouler pour boucler ce tour (sans l'arrêt)
        self.last_lap = None
        self.best_lap = None
        self.pit_t0 = 0.0
        self.pit_until = None
        self.pit_requested = False
        self.stops = 0
        self.last_et = 0.0
        self.pending_fuel = 0.0
        self.pending_energy = 1.0
        self.pending_tyres = True
        self.my_sec = None
        self.invalid = False
        self.field = []
        for i, (name, cls, ahead, lap, stops, loss) in enumerate(DEMO_FIELD):
            self.field.append(
                {
                    "name": name,
                    "cls": cls,
                    "lap": lap,
                    "stops_at": list(stops),
                    "loss": loss,
                    # tours parcourus (négatif : derrière la ligne au départ ; LMGT3 : un tour de moins)
                    "prog": ahead / self.LAP - (0 if cls == "Hypercar" else 1),
                    "pit_left": 0.0,
                    "stops": 0,
                    "last": None,
                    "best": None,
                    "sec": None,
                    "t_line": 0.0,
                    "noise": 0.0,
                    "id": 100 + i,
                    "car": f"{cls} #{i + 2}",
                }
            )

    def _et(self) -> float:
        return (self.clock() - self.t0) * self.SPEED

    def _lap_time(self) -> float:
        return self.LAP + random.uniform(-0.6, 0.9)

    def _run(self, et: float) -> float:
        """Temps passé à rouler dans ce tour (l'arrêt au stand ne compte pas)."""
        stop = (min(et, self.pit_until) - self.pit_t0) if self.pit_until is not None else 0.0
        return max(0.0, et - self.lap_start - self.pause - stop)

    def _rain(self, et: float) -> float:
        # pluie entre 40 % et 75 % de la course
        a, b = 0.40 * self.race_len, 0.75 * self.race_len
        if et < a or et > b:
            return 0.0
        return 0.7 * math.sin(math.pi * (et - a) / (b - a))

    # appelé par l'ingénieur quand il décide l'arrêt (pour la démo seulement)
    def request_pit(self, fuel_to_add: float, energy_target: float | None, tyres: bool) -> None:
        self.pit_requested = True
        self.pending_fuel = fuel_to_add
        self.pending_energy = energy_target if energy_target is not None else 1.0
        self.pending_tyres = tyres

    def close(self) -> None:
        pass

    # zones à problème simulées pour la démo
    DEMO_ISSUES = [((0.14, 0.17), "lock"), ((0.18, 0.215), "under_entry"), ((0.785, 0.82), "over_exit")]

    def spot_sample(self) -> dict | None:
        """Démo : une voiture vient se mettre à côté de toi de temps en temps (gauche puis droite)."""
        et = self._et()
        f = (self._run(et) / self.lap_time) % 1
        x, z = demo_track(f)
        x2, z2 = demo_track(f + 0.001)
        n = math.hypot(x2 - x, z2 - z) or 1
        fx, fz = (x2 - x) / n, (z2 - z) / n
        lx, lz = -fz, fx  # vecteur "gauche"
        others = []
        cyc = et % 60
        if 10 < cyc < 25:  # voiture à gauche qui remonte puis repart
            along = (cyc - 17.5) * 1.2
            others.append((x + lx * 2.8 + fx * along, z + lz * 2.8 + fz * along))
        if 35 < cyc < 45:  # voiture à droite
            along = (cyc - 40) * 1.5
            others.append((x - lx * 2.8 + fx * along, z - lz * 2.8 + fz * along))
        return {"me": (x, z), "others": others, "t": et}

    def fast_sample(self) -> dict | None:
        et = self._et()
        if self.pit_until is not None and et < self.pit_until:
            return {
                "lap": self.laps,
                "f": 0.0,
                "pits": True,
                "speed": 15,
                "lat": 0,
                "steer": 0,
                "thr": 0.2,
                "brk": 0,
                "alpha": [0.0] * 4,
                "ratio": [0.0] * 4,
                "temps": [[80] * 3] * 4,
                "opt": 85,
                "ride": [0.03, 0.05],
                "tc": 3,
                "abs": 2,
                "bias": 0.44,
                "farb": 4,
                "rarb": 3,
            }
        f = min(0.999, self._run(et) / self.lap_time)
        # courbure du tracé de démo -> virages
        x0, z0 = demo_track(f - 0.003)
        x1, z1 = demo_track(f)
        x2, z2 = demo_track(f + 0.003)
        h1, h2 = math.atan2(z1 - z0, x1 - x0), math.atan2(z2 - z1, x2 - x1)
        dh = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
        ds = math.hypot(x2 - x1, z2 - z1) or 1
        curv = abs(dh) / ds
        cornering = curv > 1 / 300
        speed = 45 if cornering else 75
        if cornering:  # chaque virage passe un peu différemment à chaque tour ; DEMO_COSTLY beaucoup plus
            k = next((i for i, (a, b) in enumerate(DEMO_CORNERS) if a <= f <= b), None)
            if k is not None:
                speed *= 1 - random.Random(self.laps * 10 + k).uniform(0, 0.12 if k == DEMO_COSTLY else 0.02)
        lat = min(25, speed * speed * curv) if cornering else 0.5
        thr, brk = (0.15, 0.0) if cornering else (1.0, 0.0)
        a = [0.07 + random.uniform(-0.01, 0.01) for _ in range(4)] if cornering else [0.01] * 4
        ratio = [random.uniform(-0.03, 0.03) for _ in range(4)]
        for (lo, hi), kind in self.DEMO_ISSUES:
            if lo <= f <= hi:
                if kind == "lock":
                    brk, thr = 0.9, 0.0
                    ratio[0] = -0.35
                elif kind == "under_entry":
                    brk, thr, lat = 0.4, 0.0, 14
                    a[0] = a[1] = 0.13
                elif kind == "over_exit":
                    thr, brk, lat = 0.8, 0.0, 13
                    a[2] = a[3] = 0.13
                    ratio[2] = ratio[3] = 0.2
        hot = [[84, 90, 97], [97, 90, 84], [88, 89, 88], [88, 89, 88]]  # avant : trop de carrossage
        return {
            "lap": self.laps,
            "f": f,
            "pits": False,
            "speed": speed,
            "lat": lat,
            "steer": 0.2 if cornering else 0,
            "thr": thr,
            "brk": brk,
            "alpha": a,
            "ratio": ratio,
            "temps": hot,
            "opt": 85,
            "ride": [0.03, 0.05],
            "tc": 3,
            "abs": 2,
            "bias": 0.44,
            "farb": 4,
            "rarb": 3,
        }

    def _move(self, r: dict, et: float, dt: float, rain: float) -> None:
        """Fait rouler une autre voiture pendant dt secondes : passages de la ligne (tour, secteurs), arrêts au stand."""
        while dt > 1e-9:
            if r["pit_left"] > 0:
                used = min(dt, r["pit_left"])
                r["pit_left"] -= used
                dt -= used
                continue
            lap_eff = r["lap"] * (1.0 + 0.04 * rain) + r["noise"]
            k = math.floor(r["prog"]) + 1  # prochaine ligne
            need = (k - r["prog"]) * lap_eff
            if need > dt:
                r["prog"] += dt / lap_eff
                return
            r["prog"], dt = float(k), dt - need
            t_line = et - dt
            if k >= 1:
                last = t_line - r["t_line"]
                r["last"] = round(last, 3)
                if k >= 2 and not r.get("out"):  # pas le 1er tour (départ lancé), pas le tour de l'arrêt
                    r["best"] = min(r["best"] or 9e9, r["last"])
                rr = random.Random(f"{r['name']}|{k}")
                raw = [last * b + rr.uniform(-0.25, 0.25) for b in DEMO_SPLIT]
                r["sec"] = [round(x * last / sum(raw), 3) for x in raw]
            r["t_line"], r["out"] = t_line, False
            r["noise"] = random.Random(f"{r['name']}#{k}").uniform(-0.3, 0.4)
            if r["stops_at"] and k >= r["stops_at"][0]:  # il rentre au stand en passant la ligne
                r["stops_at"].pop(0)
                r["stops"] += 1
                r["pit_left"], r["out"] = r["loss"], True

    def read(self) -> Snapshot:
        et = self._et()
        dt = max(0.0, et - self.last_et)
        self.last_et = et
        rain = self._rain(et)

        if self.pit_until is not None and et >= self.pit_until:
            self.pause += self.pit_until - self.pit_t0
            self.pit_until = None
        if self.pit_until is None:
            frac_dt = dt / self.lap_time
            wet_penalty = 1.0 + (0.6 * rain if not self.wet_tyres else 0.15 * (0.4 - rain))
            self.fuel -= 3.6 * frac_dt
            self.energy -= 0.045 * frac_dt
            for i in range(4):
                self.wear[i] -= (0.022 if i < 2 else 0.018) * frac_dt * wet_penalty
        for r in self.field:
            self._move(r, et, dt, rain)

        lap_frac = self._run(et) / self.lap_time
        if lap_frac >= 1.0 and self.pit_until is None:
            self.laps += 1
            end = self.lap_start + self.pause + self.lap_time  # l'instant exact du passage de la ligne
            self.last_lap = round(end - self.lap_start, 3)  # le vrai temps du tour, arrêt au stand compris
            jit = [random.uniform(-0.25, 0.25) for _ in range(3)]
            raw = [self.last_lap * b + j for b, j in zip(DEMO_SPLIT, jit)]
            k = self.last_lap / sum(raw)
            self.my_sec = [r * k for r in raw]
            self.invalid = random.random() < 0.1
            if not self.pause:  # le tour de ton arrêt ne compte pas pour le meilleur tour
                self.best_lap = min(self.best_lap or 999, self.last_lap)
            self.lap_start, self.pause = end, 0.0
            self.lap_time = self._lap_time() * (1 + 0.08 * rain * (0 if self.wet_tyres else 1))
            lap_frac = self._run(et) / self.lap_time
            if self.pit_requested:
                self.pit_requested = False
                self.stops += 1
                self.fuel = min(90.0, self.fuel + self.pending_fuel)
                self.energy = max(self.energy, self.pending_energy)
                if self.pending_tyres:
                    self.wear = [1.0] * 4
                    self.wet_tyres = rain > 0.25
                self.pit_t0, self.pit_until = end, end + self.PIT
                lap_frac = 0.0

        s = Snapshot(connected=True, on_track=True)
        s.track, s.car, s.car_class = "Circuit de démo", "Hypercar démo", "Hypercar"
        s.session = "course"
        s.game_phase = 5
        s.elapsed = et
        s.time_left = max(0.0, self.race_len - et)
        s.laps_done = self.laps
        s.lap_frac = min(1.0, lap_frac)
        s.last_lap, s.best_lap = self.last_lap, self.best_lap
        s.fuel, s.fuel_capacity = max(0.0, self.fuel), 90.0
        s.energy = max(0.0, self.energy)
        s.tyre_wear = [max(0.0, w) for w in self.wear]
        s.tyre_temp = [86, 88, 82, 83] if not rain else [70, 71, 68, 68]
        warm = min(1.0, et / 90)  # démo : pneus et freins froids au départ, chauds au bout d'1 min 30
        s.tyre_temp = [40 + (t - 40) * warm for t in s.tyre_temp]
        s.tyre_opt = 88.0
        s.brake_temp = [120 + 380 * warm] * 2 + [100 + 300 * warm] * 2
        s.tyre_pressure = [168, 169, 165, 166]
        s.wet_tyres = self.wet_tyres
        s.compound = "Pluie" if self.wet_tyres else "Medium"
        s.in_pits = self.pit_until is not None
        s.pit_state = 3 if s.in_pits else (1 if self.pit_requested else 0)
        s.pit_stops = self.stops
        s.raining = rain
        s.wetness = min(1.0, rain * 1.2)
        s.air_temp, s.track_temp = 21.0 - 4 * rain, 31.0 - 10 * rain
        s.sectors = self.my_sec
        my_total = self.laps + min(1.0, lap_frac)
        mx, mz = demo_track(my_total % 1)
        me = {
            "x": mx,
            "z": mz,
            "f": my_total % 1,
            "s": min(2, int((my_total % 1) * 3)),
            "c": 0,
            "cls": "Hypercar",
            "me": True,
            "pits": s.in_pits,
            "rel": "",
            "id": 1,
            "spd": 15 if s.in_pits else 60,
            "off": False,
            "best": self.best_lap,
            "name": "Toi",
            "laps": my_total,
            "stops": self.stops,
            "last": self.last_lap,
            "car": "Hypercar #1",
        }
        s.cars = [me]
        for i, r in enumerate(self.field):
            f = r["prog"] % 1
            x, z = demo_track(f)
            # démo : de temps en temps une voiture part à la faute pendant ~3 s de course
            off = int(et / 45) % len(self.field) == i and (et % 45) < 12 and r["pit_left"] <= 0
            s.cars.append(
                {
                    "x": x,
                    "z": z,
                    "f": f,
                    "s": min(2, int(f * 3)),
                    "c": 0 if r["cls"] == "Hypercar" else 1,
                    "cls": r["cls"],
                    "me": False,
                    "pits": r["pit_left"] > 0,
                    "rel": "",
                    "id": r["id"],
                    "spd": 15 if r["pit_left"] > 0 else 8 if off else 60,
                    "off": off,
                    "best": r["best"] or r["lap"],
                    "name": r["name"],
                    "car": r["car"],
                    "laps": r["prog"],
                    "stops": r["stops"],
                    "last": r["last"],
                    "sec": r["sec"],
                }
            )
        # classement : au général et dans ta catégorie, d'après les tours parcourus
        order = sorted(s.cars, key=lambda c: -c["laps"])
        lead = order[0]["laps"]
        for k, c in enumerate(order):
            c["p"] = k + 1
            c["lbl"] = int(lead - c["laps"])
            c["tbl"] = round(((lead - c["laps"]) % 1) * self.LAP, 3)
        hyper = [c for c in order if c["cls"] == "Hypercar"]
        mine = hyper.index(me)
        ref = self.last_lap or self.LAP
        s.position, s.class_position, s.num_cars = me["p"], mine + 1, len(s.cars)

        def other(c, cpos):
            r = self.field[c["id"] - 100]
            return {
                "id": c["id"],
                "name": c["name"],
                "car": c["car"],
                "laps": int(c["laps"]),
                "place": c["p"],
                "cpos": cpos,
                "last_lap": r["last"],
                "sectors": r["sec"],
                "in_pits": c["pits"],
            }

        s.rivals = []
        for k, c in enumerate(hyper):
            if c is not me:
                s.rivals.append(dict(other(c, k + 1), gap=round((c["laps"] - my_total) * ref, 3), best=c["best"]))
        ahead = hyper[mine - 1] if mine > 0 else None
        behind = hyper[mine + 1] if mine + 1 < len(hyper) else None
        s.ahead = other(ahead, mine) if ahead else None
        s.behind = other(behind, mine + 2) if behind else None
        if ahead:
            ahead["rel"] = "ahead"
        if behind:
            behind["rel"] = "behind"
        s.gap_class_ahead = round((ahead["laps"] - my_total) * ref, 3) if ahead else None
        s.gap_class_behind = round((my_total - behind["laps"]) * ref, 3) if behind else None
        s.gap_ahead, s.gap_behind = s.gap_class_ahead, s.gap_class_behind
        # démo : données pour les alertes
        s.session_code, s.track_len, s.driver = 10, 5200.0, "Toi"
        s.tl_per_penalty = 4
        s.tl_steps = min(4, int(et // 400))
        s.dents = [1, 0, 0, 0, 0, 0, 0, 1] if et > 700 else [0] * 8
        s.lap_invalid = self.invalid and lap_frac > 0.5
        s.lap_time = None if s.in_pits else et - self.lap_start
        s.penalties = 1 if 900 < et < 1150 else 0  # démo : une pénalité à purger
        if s.time_left <= 0:
            s.game_phase = 8
            s.finish_status = 1
        # démo : la voiture partie à la faute met son secteur en drapeau jaune (comme les jaunes locaux de LMU)
        s.yellow_sectors = sorted({c["s"] + 1 for c in s.cars if c.get("off")})
        # démo : compteur (vitesse, rapport, régime, pédales) pour les overlays et le Stream Deck
        ph = (lap_frac * 6.0) % 1.0
        s.speed = 0.0 if s.in_pits else 30.0 + 50.0 * ph
        s.gear = 0 if s.in_pits else min(7, 2 + int(ph * 6))
        s.car_state = {
            "rpm": int(4000 + 4800 * ((ph * 6) % 1.0)),
            "rpm_max": 9000,
            "thr": 1.0 if ph < 0.85 else 0.0,
            "brk": 0.0 if ph < 0.85 else 0.9,
            "tc": 3,
            "abs": 2,
            "bias": 54.0,
        }
        return s
