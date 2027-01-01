"""
Lecture des données de rFactor 2 (module « rFactor2SharedMemoryMapPlugin64.dll » de The Iron Wolf, MIT,
le même qu'utilisent Crew Chief et SimHub).

rFactor 2 et Le Mans Ultimate partagent le même moteur (ISI / Studio 397) : les données ont presque les mêmes
noms. RF2Source réutilise donc toute la lecture de LMU (LMUSource) en lui présentant les données de rF2 sous la
même forme. Ce que rF2 n'a pas (énergie virtuelle, réglages TC/ABS, écarts devant/derrière…) vaut 0 et Apex
retombe sur ses calculs habituels.

Le module doit être dans « rFactor 2\\Bin64\\Plugins » et activé : plugin_status() le vérifie et le dit dans
le journal (Apex ne touche pas aux fichiers du jeu sans qu'on le lui demande).

Structures : vendor/pyRfactor2SharedMemory/rF2data.py (Tony Whitley, MIT).
"""

from __future__ import annotations

import ctypes as C
import time

from acevo import _Page

PROCESS = {"rfactor2.exe"}

# champs propres à LMU, absents de rF2 : valeur par défaut
DEFAULTS = {
    "mOptimalTemp": 0.0,  # Apex prend alors 85 °C
    "mSpeedLimiterAvailable": 1,
    "mVehicleModel": b"",
    "mVehicleClass": b"",
    "mTrackLimitsStepsPerPoint": 1,
}


def _rf2():
    import sys
    from pathlib import Path

    p = str(Path(__file__).resolve().parent / "vendor")
    if p not in sys.path:
        sys.path.insert(0, p)
    from pyRfactor2SharedMemory import rF2data

    return rF2data


class _P:
    """Présente une structure rF2 comme celle de LMU : un champ absent vaut sa valeur par défaut (0)."""

    # freins : rF2 donne des kelvins comme LMU (vérifié en jeu le 18/12 : 299 au stand = 26 °C), rien à convertir
    __slots__ = ["_o", "_kind"]

    def __init__(self, o, kind: str = "") -> None:
        self._o, self._kind = o, kind

    def __getattr__(self, name):
        try:
            v = getattr(self._o, name)
        except AttributeError:
            return DEFAULTS.get(name, 0)
        if name == "mWheels":
            return [_P(w, "wheel") for w in v]
        if isinstance(v, C.Structure):
            return _P(v)
        if isinstance(v, C.Array) and v._type_ is C.c_ubyte:
            return bytes(v)  # textes : tableaux d'octets dans rF2, de caractères dans LMU
        return v


class _NS:
    def __init__(self, **kw) -> None:
        self.__dict__.update(kw)


class _Data:
    """Lit les zones « $rFactor2SMMP_Telemetry$ » et « $rFactor2SMMP_Scoring$ » et les range comme LMU."""

    def __init__(self) -> None:
        self.tel = _Page("$rFactor2SMMP_Telemetry$")
        self.sco = _Page("$rFactor2SMMP_Scoring$")
        self.data = self._empty()

    @staticmethod
    def _empty():
        return _NS(
            generic=_NS(gameVersion=0),
            telemetry=_NS(activeVehicles=0, playerVehicleIdx=0, playerHasVehicle=False, telemInfo=[]),
            scoring=_NS(scoringInfo=_P(_rf2().rF2ScoringInfo()), vehScoringInfo=[]),
        )

    def opened(self) -> bool:
        return self.tel.open() and self.sco.open()

    def _read(self, page, cls):
        """Copie cohérente : on relit si le jeu écrivait pendant la copie (compteurs début / fin différents)."""
        for _ in range(4):
            b = page.read(cls)
            if b.mVersionUpdateBegin == b.mVersionUpdateEnd:
                return b
        return b

    def update(self) -> None:
        if not self.opened():
            self.data = self._empty()
            return
        R = _rf2()
        t = self._read(self.tel, R.rF2Telemetry)
        s = self._read(self.sco, R.rF2Scoring)
        info = s.mScoringInfo
        n = max(0, min(int(info.mNumVehicles), R.rFactor2Constants.MAX_MAPPED_VEHICLES))
        vs = [_P(s.mVehicles[i]) for i in range(n)]
        nt = max(0, min(int(t.mNumVehicles), R.rFactor2Constants.MAX_MAPPED_VEHICLES))
        tels = [_P(t.mVehicles[i]) for i in range(nt)]
        me = next((v.mID for v in vs if v.mIsPlayer), None)
        pi = next((i for i, v in enumerate(tels) if v.mID == me), None)
        self.data = _NS(
            generic=_NS(gameVersion=1 if n else 0),
            telemetry=_NS(activeVehicles=nt, playerVehicleIdx=pi or 0, playerHasVehicle=pi is not None, telemInfo=tels),
            scoring=_NS(scoringInfo=_P(info), vehScoringInfo=vs),
        )

    def close(self) -> None:
        pass


def _base():
    from telemetry import LMUSource

    return LMUSource


class RF2Source(_base()):
    """Lecture en direct de rFactor 2 : la lecture de LMU, sur les données du module de The Iron Wolf."""

    game = "rf2"

    def __init__(self) -> None:  # pas d'appel à LMUSource.__init__ : pas de mémoire LMU à ouvrir
        self._mm = _Data()
        self._fast = _Data()
        self._player_sc = 0
        self._alive_t = 0.0
        self._probe_t = 0.0
        self._last_et = None
        self._proc, self._proc_t = False, 0.0
        self._installed = False

    def _remember_team_car(self, vehicle: str, track: str) -> None:
        pass  # mode équipier : LMU seulement (ne pas écraser la voiture d'équipe LMU)

    def _team_watch(self, d, info):
        return None

    def alive(self) -> bool:
        now = time.time()
        if now - self._proc_t > 5:
            from raceroom import game_running

            self._proc_t, self._proc = now, game_running(PROCESS)
            if not self._installed:
                self._installed = True
                try:
                    msg = install_plugin()
                except Exception as e:
                    msg = f"installation du module impossible ({e.__class__.__name__})"
                if msg:
                    print(f"  rFactor 2 : {msg}" + (" : relance rFactor 2 pour qu'il le charge" if self._proc and "copié" in msg else ""))
            mem = self._mm.opened() if self._proc else False
            diag = (self._proc, mem)
            if diag != getattr(self, "_diag", None) and (self._proc or getattr(self, "_diag", None)):
                print(f"  rFactor 2 : programme lancé={'oui' if self._proc else 'non'}, module de données={'oui' if mem else 'non'}")
                if self._proc and not mem:
                    print("  rFactor 2 : module rFactor2SharedMemoryMapPlugin64.dll absent ou désactivé " + plugin_status())
            self._diag = diag
        return self._proc and self._mm.opened()

    def _game_alive(self, et: float | None = None) -> bool:
        return self.alive()

    def fast_sample(self):
        self._fast.update()
        return super().fast_sample()

    def spot_sample(self):
        self._fast.update()
        return super().spot_sample()

    def read(self):
        from telemetry import Snapshot

        if not self.alive():
            return Snapshot()
        s = super().read()
        s.game = "rf2"
        if s.track and not s.track.endswith("(rF2)"):
            s.track += " (rF2)"
        if not s.tyre_opt:
            s.tyre_opt = 85.0
        return s


DLL = "rFactor2SharedMemoryMapPlugin64.dll"
# réglages du module dans UserData\player\CustomPluginVariables.JSON (ceux que mettent Crew Chief / SimHub) ;
# « Enabled » commence par une espace dans rFactor 2
PLUGIN_VARS = {
    " Enabled": 1,
    "DebugISIInternals": 0,
    "DebugOutputLevel": 0,
    "DebugOutputSource": 1,
    "DedicatedServerMapGlobally": 0,
    "EnableDirectMemoryAccess": 0,
    "EnableHWControlInput": 1,
    "EnableRulesControlInput": 0,
    "EnableWeatherControlInput": 0,
    "UnsubscribedBuffersMask": 160,
}


def bundled_dll():
    """Le module fourni avec Apex (compilé par l'installateur dans plugins\rf2)."""
    from pathlib import Path

    f = Path(__file__).resolve().parent / "plugins" / "rf2" / DLL
    return f if f.exists() else None


def game_dirs() -> list:
    from pathlib import Path

    return [d for d in (Path(lib) / "steamapps" / "common" / "rFactor 2" for lib in _steam_libraries()) if (d / "Bin64").is_dir()]


def install_plugin(game_dir=None, dll=None) -> str:
    """Met le module dans rFactor 2 et l'active, s'il n'y est pas. Ne remplace jamais un module déjà là
    (Crew Chief ou SimHub en mettent parfois une autre version). Renvoie ce qui a été fait (pour le journal)."""
    import json
    import shutil

    dll = dll or bundled_dll()
    dirs = [game_dir] if game_dir else game_dirs()
    if not dirs:
        return ""
    d = dirs[0]
    done = []
    target = d / "Bin64" / "Plugins" / DLL
    if not target.exists():
        if not dll:
            return "module absent et pas fourni avec cette version d'Apex"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dll, target)
            done.append("module copié")
        except OSError as e:
            return f"impossible de copier le module dans {target.parent} ({e.__class__.__name__})"
    cfg = d / "UserData" / "player" / "CustomPluginVariables.JSON"
    try:
        data = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    except Exception:
        return ", ".join(done) or "CustomPluginVariables.JSON illisible : module à activer dans rFactor 2"
    cur = data.get(DLL)
    if not isinstance(cur, dict) or not cur.get(" Enabled"):
        new = dict(PLUGIN_VARS)
        if isinstance(cur, dict):
            new.update({k: v for k, v in cur.items() if k != " Enabled"})
        data[DLL] = new
        try:
            if cfg.exists():
                shutil.copy2(cfg, cfg.with_name(cfg.name + ".avant_apex"))  # sauvegarde, une fois de plus
            cfg.parent.mkdir(parents=True, exist_ok=True)
            cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")
            done.append("module activé")
        except OSError as e:
            done.append(f"activation impossible ({e.__class__.__name__})")
    return ", ".join(done)


def plugin_status() -> str:
    """Où en est le module dans le dossier de rF2 (pour le journal)."""
    try:
        from pathlib import Path

        for lib in _steam_libraries():
            d = Path(lib) / "steamapps" / "common" / "rFactor 2"
            if d.is_dir():
                dll = d / "Bin64" / "Plugins" / "rFactor2SharedMemoryMapPlugin64.dll"
                return f"({'présent' if dll.exists() else 'absent'} dans {dll.parent})"
    except Exception:
        pass
    return "(dossier de rFactor 2 non trouvé)"


def _steam_libraries() -> list[str]:
    """Bibliothèques Steam (libraryfolders.vdf)."""
    import re
    from pathlib import Path

    out = []
    bases = [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    try:  # où Steam est vraiment installé
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            bases.insert(0, str(winreg.QueryValueEx(k, "SteamPath")[0]).replace("/", "\\"))
    except Exception:
        pass
    for base in bases:
        f = Path(base) / "steamapps" / "libraryfolders.vdf"
        if f.exists():
            out.append(base)
            out += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', f.read_text(encoding="utf-8", errors="ignore"))]
    return list(dict.fromkeys(out))
