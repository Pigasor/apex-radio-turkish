"""
Atelier setup (partie 3) : setups sur mesure par circuit.

- Lit les fichiers .svm de LMU (dossier UserData\\player\\Settings\\<circuit>).
- Apprend, voiture par voiture, à quoi correspond chaque cran (index ↔ valeur
  affichée) à partir de TOUS tes fichiers, pour savoir dans quel sens tourner.
- Transforme les problèmes détectés en piste (behavior.py) en changements
  précis : "barre antiroulis avant : D18 H-H -> D18 S-H".
- Écrit UN fichier par voiture, circuit et mode ("APEX Porsche 911 GT3 R Bahrain Course.svm") : tes fichiers
  ne sont jamais modifiés. Les versions (v1 + les 3 dernières) sont gardées hors du dossier LMU.
- Garde l'historique des versions et le meilleur tour fait avec chacune.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import time
import unicodedata
from pathlib import Path

from i18n import L, dec

HERE = Path(__file__).parent
from paths import DATA  # noqa: E402

HISTORY = DATA / "setups_history.json"
BACKUPS = DATA / "setup_backups"  # anciennes versions, gardées hors du dossier LMU
DEFAULT_DIR = r"C:\Program Files (x86)\Steam\steamapps\common\Le Mans Ultimate\UserData\player\Settings"
LMU_APPID = 2399420
WHEEL_SECTIONS = ["FRONTLEFT", "FRONTRIGHT", "REARLEFT", "REARRIGHT"]
FIXED = ("n/a", "non-adjustable", "non adjustable")

# Pour reconnaître le dossier de setup à partir du nom de circuit donné par le jeu
ALIASES = {
    "lemans": ["sarthe", "le mans"],
    "paulricard": ["ricard", "castellet"],
    "daytonarc": ["daytona"],
    "lagunaseca": ["laguna"],
    "longbeach": ["long beach"],
    "circuitoftheamericas": ["americas", "cota"],
    "circuitdebarcelona": ["barcelona", "catalunya"],
    "imola": ["imola", "enzo"],
    "interlagos": ["interlagos", "pace"],
    "portimao": ["portimao", "algarve"],
    "bahrain": ["bahrain", "sakhir"],
    "spa": ["spa", "francorchamps"],
    "qatar": ["lusail", "qatar", "losail"],
    "sebring": ["sebring"],
    "fuji": ["fuji"],
    "monza": ["monza"],
}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if c.isalnum() or c == " ")


def _num(display: str) -> float | None:
    m = re.search(r"-?\d+(?:\.\d+)?", display)
    if not m:
        return None
    v = float(m.group())
    if " mm" in display and "cm" not in display:
        v /= 10
    return v


LABELS = {
    "RearBrakeSetting": "Répartition de freinage",
    "FrontAntiSwaySetting": "Barre antiroulis avant",
    "RearAntiSwaySetting": "Barre antiroulis arrière",
    "FWSetting": "Aileron avant",
    "RWSetting": "Aileron arrière",
    "TractionControlMapSetting": "Contrôle de traction",
    "DiffPowerSetting": "Différentiel (accélération)",
    "DiffCoastSetting": "Différentiel (lever de pied)",
    "CamberSetting": "Carrossage",
    "PressureSetting": "Pression",
    "RideHeightSetting": "Hauteur de caisse",
    "AntilockBrakeSystemMapSetting": "ABS",
    "BrakePressureSetting": "Pression de freinage",
    "BrakeDuctSetting": "Écopes de frein avant",
    "BrakeDuctRearSetting": "Écopes de frein arrière",
    "SpringSetting": "Ressort",
    "SlowBumpSetting": "Compression lente",
    "FastBumpSetting": "Compression rapide",
    "SlowReboundSetting": "Détente lente",
    "FastReboundSetting": "Détente rapide",
    "PackerSetting": "Butée",
    "FrontToeInSetting": "Pincement avant",
    "RearToeInSetting": "Pincement arrière",
    "TCPowerCutMapSetting": "TC Cut",
    "TCSlipAngleMapSetting": "TC Slip",
    "DiffPreloadSetting": "Précharge du différentiel",
    "WaterRadiatorSetting": "Radiateur eau",
    "OilRadiatorSetting": "Radiateur huile",
    "Front3rdSpringSetting": "Ressort du 3e élément avant",
    "Rear3rdSpringSetting": "Ressort du 3e élément arrière",
    "Front3rdPackerSetting": "Butée du 3e élément avant",
    "Rear3rdPackerSetting": "Butée du 3e élément arrière",
}
SECTION_FR = {"FRONTLEFT": "AVG", "FRONTRIGHT": "AVD", "REARLEFT": "ARG", "REARRIGHT": "ARD"}
LABELS_EN = {
    "RearBrakeSetting": "Brake bias",
    "FrontAntiSwaySetting": "Front anti-roll bar",
    "RearAntiSwaySetting": "Rear anti-roll bar",
    "FWSetting": "Front wing",
    "RWSetting": "Rear wing",
    "TractionControlMapSetting": "Traction control",
    "DiffPowerSetting": "Diff (power)",
    "DiffCoastSetting": "Diff (coast)",
    "CamberSetting": "Camber",
    "PressureSetting": "Pressure",
    "RideHeightSetting": "Ride height",
    "AntilockBrakeSystemMapSetting": "ABS",
    "BrakePressureSetting": "Brake pressure",
    "BrakeDuctSetting": "Front brake ducts",
    "BrakeDuctRearSetting": "Rear brake ducts",
    "SpringSetting": "Spring",
    "SlowBumpSetting": "Slow bump",
    "FastBumpSetting": "Fast bump",
    "SlowReboundSetting": "Slow rebound",
    "FastReboundSetting": "Fast rebound",
    "PackerSetting": "Packer",
    "FrontToeInSetting": "Front toe",
    "RearToeInSetting": "Rear toe",
    "TCPowerCutMapSetting": "TC cut",
    "TCSlipAngleMapSetting": "TC slip",
    "DiffPreloadSetting": "Diff preload",
    "WaterRadiatorSetting": "Water radiator",
    "OilRadiatorSetting": "Oil radiator",
    "Front3rdSpringSetting": "Front third spring",
    "Rear3rdSpringSetting": "Rear third spring",
    "Front3rdPackerSetting": "Front third packer",
    "Rear3rdPackerSetting": "Rear third packer",
}
SECTION_EN = {"FRONTLEFT": "FL", "FRONTRIGHT": "FR", "REARLEFT": "RL", "REARRIGHT": "RR"}


def label(section: str, key: str) -> str:
    l = L(LABELS.get(key, key), LABELS_EN.get(key, key))
    sec = L(SECTION_FR.get(section, ""), SECTION_EN.get(section, ""))
    return f"{l} {sec}" if section in SECTION_FR else l


# ===================================================================== fichiers
def _safe_note(note: str) -> str:
    """LMU ne montre plus du tout un setup dont les notes contiennent certains caractères (ex. « ≈ ») :
    on ne garde que des caractères latins simples (les accents français passent, vérifié sur Interlagos)."""
    note = note.replace('"', "'").replace("≈", "~").replace("→", "->").replace("−", "-")
    return "".join(ch if ord(ch) < 256 else "?" for ch in note)


class Setup:
    """Un fichier .svm : on garde les lignes telles quelles pour pouvoir le réécrire."""

    LINE = re.compile(r"^(\w+)=(-?\d+)(//(.*))?$")

    def __init__(self, path: Path) -> None:
        self.path = path
        raw = path.read_bytes().decode("utf-8", errors="replace")
        self.newline = "\r\n" if "\r\n" in raw else "\n"
        self.lines = raw.splitlines()
        self.vehicle = ""
        self.values = {}  # (section, clé) -> (index, affichage, n° de ligne)
        section = ""
        for n, line in enumerate(self.lines):
            if line.startswith("VehicleClassSetting="):
                self.vehicle = line.split("=", 1)[1].strip().strip('"')
            elif line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
            else:
                m = self.LINE.match(line.strip())
                if m and section:
                    self.values[(section, m.group(1))] = (int(m.group(2)), (m.group(4) or "").strip(), n)

    def get(self, section: str, key: str):
        return self.values.get((section, key))

    def write_copy(self, dest: Path, changes: list[dict], note: str, overwrite: bool = False, vehicle: str | None = None) -> None:
        lines = list(self.lines)
        if vehicle:
            for i, line in enumerate(lines):
                if line.startswith("VehicleClassSetting="):
                    lines[i] = f'VehicleClassSetting="{vehicle}"'
                    break
        for c in changes:
            idx, disp, n = self.values[(c["section"], c["key"])]
            shown = c["to_disp"] if not (str(c["to_disp"]).startswith("cran") or c.get("est")) else f"APEX (avant : {c['from_disp']})"
            lines[n] = f"{c['key']}={c['to']}//{shown}"
        for i, line in enumerate(lines):
            if line.startswith("Notes="):
                lines[i] = 'Notes="' + _safe_note(note) + '"'
                break
        text = self.newline.join(lines) + self.newline
        if not overwrite:
            with open(dest, "x", encoding="utf-8", newline="") as f:  # "x" : jamais d'écrasement
                f.write(text)
            return
        tmp = dest.with_name(dest.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, dest)

    def is_apex(self) -> bool:
        """Fichier créé par Apex Radio (on n'a le droit de modifier que ceux-là)."""
        return any(l.startswith('Notes="Apex Radio') for l in self.lines)


def FACTORY_MSG() -> str:
    return L(
        "Tu roules avec le setup d'usine : il n'existe pas en fichier, donc Apex ne peut pas le modifier. "
        "Dans le garage de LMU, clique sur Enregistrer et donne-lui un nom (par exemple « Base »). "
        "Apex le détectera tout seul et pourra créer le setup modifié.",
        "You're driving the default setup: it isn't saved as a file, so Apex can't change it. "
        "In the LMU garage, click Save and give it a name (for example \"Base\"). "
        "Apex will pick it up automatically and can then create the modified setup.",
    )


# ===================================================================== voiture
KNOWN_CLASSES = {"HYPERCAR", "LMP2", "LMP2_ELMS", "LMP3", "GTE", "GT3", "LMGT3"}


def series_tag(car_class: str, car: str = "") -> str:
    """« ELMS » ou « WEC » : la LMP2 existe en deux versions dans LMU (LMP2 et LMP2_ELMS)."""
    c, v = (car_class or "").upper(), (car or "").upper()
    if "ELMS" in c or ":ELMS" in v:
        return "ELMS"
    if c == "LMP2":
        return "WEC"
    return ""


_MODEL_SKIP = {"LMGT3", "EVO", "LMH", "LMDH", "LMP2", "LMP3", "HYPERCAR", "GTE"}


def car_model(vehicle: str) -> str:
    """Modèle de la voiture écrit dans un .svm : "GT3 Porsche_911_GT3_R_LMGT3 WEC2025" -> "Porsche 911 GT3 R",
    "ELMS2025 LMP2_ELMS Oreca_07" -> "Oreca 07". Vide si on ne trouve pas."""
    toks = (vehicle or "").replace('"', " ").split()
    for tok in toks:
        if "_" not in tok or tok.upper() in KNOWN_CLASSES:
            continue
        words = [re.sub(r"(?<=\w)L[TM]P\d$", "", w) for w in tok.split("_") if w and w.upper() not in _MODEL_SKIP]
        name = " ".join(words[:4])
        name = re.sub(r"[^\w .-]", "", name).strip()
        if name:
            return name
    return ""


def game_limits(vehicle: str) -> dict | None:
    """Vraies limites des réglages de cette voiture, relevées dans le garage de LMU :
    {"SECTION/Clé": [premier cran, dernier cran]}. None si la voiture n'a pas encore été relevée."""
    try:
        from garage_limits import all_limits

        table = all_limits()
    except Exception:
        return None
    for tok in (vehicle or "").replace('"', " ").split():
        c = table.get(re.sub(r"[^a-z0-9]", "", tok.lower()))
        if c:
            return c["limits"]
    return None


def setup_class(vehicle: str) -> str:
    """Catégorie écrite dans un fichier .svm : VehicleClassSetting="ELMS2025 LMP2_ELMS Oreca_07" -> LMP2_ELMS."""
    for tok in (vehicle or "").replace('"', " ").split():
        if tok.upper() in KNOWN_CLASSES:
            return tok.upper()
    return ""


def find_settings_dir() -> str:
    """Dossier des setups de LMU, où que soit installé le jeu : bibliothèques Steam
    (libraryfolders.vdf, appmanifest de LMU), puis emplacements courants, sinon l'emplacement par défaut."""
    import re as _re

    cands: list[Path] = []
    roots: list[Path] = []
    try:
        import winreg

        for hive, key, name in (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
        ):
            try:
                with winreg.OpenKey(hive, key) as k:
                    roots.append(Path(str(winreg.QueryValueEx(k, name)[0])))
            except OSError:
                pass
    except Exception:
        pass
    roots.append(Path(r"C:\Program Files (x86)\Steam"))
    libs: list[Path] = []
    for r in roots:
        libs.append(r)
        try:
            vdf = (r / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="ignore")
            libs += [Path(m.replace("\\\\", "\\")) for m in _re.findall(r'"path"\s+"([^"]+)"', vdf)]
        except OSError:
            pass
    for lib in libs:
        sa = lib / "steamapps"
        name = "Le Mans Ultimate"
        try:
            acf = (sa / f"appmanifest_{LMU_APPID}.acf").read_text(encoding="utf-8", errors="ignore")
            m = _re.search(r'"installdir"\s+"([^"]+)"', acf)
            if m:
                name = m.group(1)
        except OSError:
            pass
        cands.append(sa / "common" / name / "UserData" / "player" / "Settings")
    for d in "CDEFGH":
        for base in (r"SteamLibrary", r"Steam", r"Program Files (x86)\Steam", r"Program Files\Steam", r"Games\Steam", r"Jeux\Steam"):
            cands.append(Path(f"{d}:\\") / base / "steamapps" / "common" / "Le Mans Ultimate" / "UserData" / "player" / "Settings")
    seen = set()
    for c in cands:
        k = str(c).lower()
        if k in seen:
            continue
        seen.add(k)
        try:
            if c.is_dir():
                return str(c)
        except OSError:
            continue
    return DEFAULT_DIR


# ===================================================================== atelier
MAX_BALANCE = 3  # au plus 3 changements d'équilibre à la fois : on doit pouvoir savoir lequel a aidé


class Workshop:
    def __init__(self, cfg: dict) -> None:
        self.cfg = cfg
        own = cfg.get("setups_dir")
        self.dir = Path(own) if own and Path(own).is_dir() else Path(find_settings_dir())
        try:
            self.history = json.loads(HISTORY.read_text(encoding="utf-8"))
        except Exception:
            self.history = {}
        self.catalog = {}  # (véhicule, section, clé) -> {index: affichage}
        self.mode = "Course"  # "Qualif" ou "Course" : un fichier APEX pour chacun
        self._scanned = 0.0
        self.factory = False  # LMU roule avec le setup d'usine (pas de fichier à copier)
        self._last_active = None
        self.car_class = ""  # catégorie de la voiture en piste (LMP2, LMP2_ELMS…), mise à jour par app.py
        self.car = ""
        self.model = (
            cfg.get("last_setup_model", "") if isinstance(cfg, dict) else ""
        )  # modèle du setup en cours (« Porsche 911 GT3 R ») : un historique par voiture
        self.mismatch = None  # dernier écart setup / voiture détecté (pour le tableau de bord)

    # ----------------------------------------------------------- inventaire
    def ok(self) -> bool:
        return self.dir.is_dir()

    def scan(self, force: bool = False) -> None:
        if not force and time.time() - self._scanned < 30:
            return
        self._scanned = time.time()
        self.catalog = {}
        if not self.ok():
            return
        for f in self.dir.glob("*/*.svm"):
            try:
                s = Setup(f)
            except Exception:
                continue
            for (sec, key), (idx, disp, _) in s.values.items():
                if disp and not disp.startswith("APEX") and not re.match(r"^(V\d|index)", disp):
                    self.catalog.setdefault((s.vehicle, sec, key), {})[idx] = disp

    def folders(self) -> list[dict]:
        if not self.ok():
            return []
        out = []
        for d in sorted(p for p in self.dir.iterdir() if p.is_dir()):
            files = sorted(f.name for f in d.glob("*.svm"))
            if files:
                tags = {}
                for fn in files:
                    try:
                        with open(d / fn, encoding="utf-8", errors="ignore") as fh:
                            for _, line in zip(range(40), fh):
                                if line.startswith("VehicleClassSetting="):
                                    tags[fn] = series_tag(setup_class(line.split("=", 1)[1].strip().strip('"')))
                                    break
                    except OSError:
                        pass
                out.append({"name": d.name, "files": files, "tags": tags})
        return out

    def guess_folder(self, track: str) -> str | None:
        if not track or not self.ok():
            return None
        t = _norm(track)
        for d in self.dir.iterdir():
            if not d.is_dir():
                continue
            key = _norm(d.name).replace(" ", "")
            words = ALIASES.get(key, [_norm(d.name)])
            if any(w in t for w in words) or key in t.replace(" ", ""):
                return d.name
        return None

    # ----------------------------------------------------------- état
    def set_mode(self, mode: str) -> None:
        if mode in ("Qualif", "Course"):
            self.mode = mode

    def tag(self) -> str:
        return series_tag(self.car_class, self.car)

    def _hkey(self, folder: str | None, model: str | None = None) -> str:
        if not folder:
            return ""
        m = self.model if model is None else model
        return " · ".join(x for x in (folder, m, self.tag(), self.mode) if x)

    def _migrate(self, folder: str | None) -> None:
        """Avant (≤ 1.4) : un seul historique et un seul fichier « APEX <circuit> … » par circuit, toutes voitures
        confondues. Maintenant c'est par voiture : on rattache l'ancien historique à la bonne voiture et on renomme
        son fichier APEX (« APEX Porsche 911 GT3 R Bahrain Course.svm »)."""
        if not folder or not self.model:
            return
        new, old = self._hkey(folder), self._hkey(folder, "")
        if new in self.history or old not in self.history:
            return
        h = self.history[old]
        src = None
        for f in [self.dir / folder / h["apex_file"]] if h.get("apex_file") else []:
            if f.exists():
                src = f
        if src is None:
            vers = [v for v in h.get("versions", []) if v.get("backup") and Path(v["backup"]).exists()]
            src = Path(vers[-1]["backup"]) if vers else None
        try:
            if src is None or car_model(Setup(src).vehicle) != self.model:
                return  # l'ancien historique est celui d'une autre voiture : on n'y touche pas
        except Exception:
            return
        self.history[new] = self.history.pop(old)
        af = h.get("apex_file")
        if af and (self.dir / folder / af).exists():
            try:
                cur = Setup(self.dir / folder / af)
                target = self.apex_name(folder, cur)
                if cur.is_apex() and target != af and not (self.dir / folder / target).exists():
                    (self.dir / folder / af).rename(self.dir / folder / target)
                    print(f"  Setup renommé avec la voiture : {af} -> {target}")
                    if h.get("current") == af:
                        h["current"] = target
                    h["apex_file"] = target
            except Exception as e:
                print(f"  Renommage du setup APEX impossible : {e!r}")
        self._save()

    LMP2_FAMILY = {"LMP2", "LMP2_ELMS"}
    VEHICLE_DEFAULT = {"LMP2_ELMS": "ELMS2025 LMP2_ELMS Oreca_07", "LMP2": "LMP2 Oreca_07 WEC2026"}

    def target_vehicle(self, base: "Setup") -> str | None:
        """Setup WEC alors qu'on roule en LMP2 ELMS (ou l'inverse) : même voiture (Oreca 07), on convertit
        la copie APEX vers la version en piste. Renvoie la ligne VehicleClassSetting à écrire, sinon None."""
        car = (self.car_class or "").upper()
        sc = setup_class(base.vehicle)
        if not sc or sc == car or car not in self.LMP2_FAMILY or sc not in self.LMP2_FAMILY:
            return None
        seen: dict = {}
        try:
            for f in self.dir.glob("*/*.svm"):
                try:
                    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines()[:40]:
                        if line.startswith("VehicleClassSetting="):
                            v = line.split("=", 1)[1].strip().strip('"')
                            if setup_class(v) == car:
                                seen[v] = seen.get(v, 0) + 1
                            break
                except OSError:
                    continue
        except OSError:
            pass
        if seen:
            # la version la plus récente (année dans le nom), puis la plus fréquente
            return max(seen, key=lambda v: (max([int(y) for y in re.findall(r"20\d\d", v)] or [0]), seen[v]))
        return self.VEHICLE_DEFAULT.get(car)

    def apex_name(self, folder: str, base: "Setup | None" = None) -> str:
        """Nom du fichier APEX. La version (ELMS / WEC) est celle du setup de départ, pas celle de la voiture :
        un setup WEC reste un setup WEC, même créé pendant qu'on roule en LMP2 ELMS."""
        t = self.tag()
        if base is not None:
            sc = setup_class(base.vehicle)
            if sc and not self.target_vehicle(base):  # converti : le nom suit la voiture en piste
                t = series_tag(sc)
        m = (car_model(base.vehicle) if base is not None else "") or self.model
        return "APEX " + " ".join(x for x in (m, folder, t, self.mode) if x) + ".svm"

    def class_mismatch(self, track: str) -> dict | None:
        """Le setup choisi a été fait pour une autre version de la voiture (ex. LMP2 standard sur la LMP2 ELMS) ?"""
        st = self.state(track)
        car = (self.car_class or "").upper()
        if not st["folder"] or not st["current"] or car not in KNOWN_CLASSES:
            return None
        try:
            sc = setup_class(Setup(self.dir / st["folder"] / st["current"]).vehicle)
        except Exception:
            return None
        if not sc or sc == car:
            return None
        return {"file": st["current"], "setup": sc, "car": car}

    def state(self, track: str) -> dict:
        folder = self.cfg.get("setup_folder_for", {}).get(track) or self.guess_folder(track)
        self._migrate(folder)
        h = self.history.get(self._hkey(folder), {})
        return {
            "ok": self.ok(),
            "dir": str(self.dir),
            "track": track,
            "folder": folder,
            "mode": self.mode,
            "current": h.get("current"),
            "label": self._label(h),
            "apex_file": h.get("apex_file"),
            "apex_label": h.get("apex_label"),
            "versions": h.get("versions", []),
            "results": h.get("results", {}),
            "factory": self.factory,
            "series": self.tag(),
            "mismatch": self.mismatch,
        }

    def state_full(self, track: str) -> dict:
        st = self.state(track)
        try:
            st["review"] = self.review(track)
        except Exception:
            st["review"] = None
        return st

    @staticmethod
    def _label(h: dict) -> str | None:
        """Nom de la version en cours : le nom du fichier, ou "v3" pour le fichier APEX."""
        cur = h.get("current")
        if cur and cur == h.get("apex_file"):
            return h.get("apex_label")
        return cur

    def select(self, track: str, folder: str, file: str) -> None:
        self.cfg.setdefault("setup_folder_for", {})[track] = folder
        try:
            m = car_model(Setup(self.dir / folder / file).vehicle)
        except Exception:
            m = ""
        if m:
            self.model = m  # chaque voiture a son historique et son fichier APEX
            self.cfg["last_setup_model"] = m
        self._migrate(folder)
        h = self.history.setdefault(self._hkey(folder), {"versions": [], "results": {}})
        h["current"] = file
        self.factory = False  # un vrai fichier est choisi (par toi ou détecté dans LMU)
        self._save()

    def _save(self) -> None:
        HISTORY.write_text(json.dumps(self.history, indent=2, ensure_ascii=False), encoding="utf-8")

    def record_lap(self, track: str, lap: float, issues: list) -> str | None:
        """Note le tour valide dans les résultats du setup en cours."""
        st = self.state(track)
        if not st["folder"] or not st["current"]:
            return None
        if not st["label"]:
            return None
        r = (
            self.history.setdefault(self._hkey(st["folder"]), {"versions": [], "results": {}})
            .setdefault("results", {})
            .setdefault(st["label"], {"best": None, "laps": 0})
        )
        r["laps"] += 1
        if r["best"] is None or lap < r["best"]:
            r["best"] = lap
        r["issues"] = [i["text"] for i in issues[:4]]
        self._save()
        if r["laps"] == 3 and not r.get("reviewed"):  # assez de tours avec ce setup : on fait le bilan
            rv = self.review(track)
            if rv:
                r["reviewed"] = True
                self._save()
                return rv["text"]
        return None

    def review(self, track: str) -> dict | None:
        """Bilan de la version en cours comparée à celle dont elle vient : chrono et problèmes disparus / apparus."""
        st = self.state(track)
        h = self.history.get(self._hkey(st["folder"]), {})
        label, res = st["label"], h.get("results", {})
        ver = next((v for v in h.get("versions", []) if v["label"] == label), None)
        cur = res.get(label) or {}
        if not ver or ver.get("origin") or cur.get("laps", 0) < 3 or not cur.get("best"):
            return None
        base_label = ver.get("base")
        base = res.get(base_label) or {}
        if not base.get("best"):
            return None
        delta = cur["best"] - base["best"]
        fixed = [i for i in base.get("issues", []) if i not in cur.get("issues", [])]
        new = [i for i in cur.get("issues", []) if i not in base.get("issues", [])]
        base_ver = next((v["version"] for v in h.get("versions", []) if v["label"] == base_label), None)
        if delta <= -0.1 or (abs(delta) < 0.1 and len(fixed) > len(new)):
            verdict = "better"
        elif delta >= 0.2 or (0 < delta < 0.2 and len(new) > len(fixed)):
            verdict = "worse"
        else:
            verdict = "same"
        a = abs(delta)
        if a < 1:
            t = max(1, round(a * 10))
            gap = L(f"{t} dixième{'s' if t > 1 else ''}", f"{t} tenth{'s' if t > 1 else ''}")
        else:
            gap = dec(L(f"{a:.1f} seconde{'s' if a >= 2 else ''}", f"{a:.1f} second{'s' if a >= 2 else ''}"))
        if verdict == "better":
            txt = (
                L(f"Bilan du setup {label} : {gap} plus rapide que {base_label}", f"Setup {label} review: {gap} faster than {base_label}")
                if delta < 0
                else L(f"Bilan du setup {label} : même chrono que {base_label}", f"Setup {label} review: same lap time as {base_label}")
            )
            if fixed:
                txt += L(f", et ce problème a disparu : {fixed[0]}", f", and this problem is gone: {fixed[0]}")
            txt += L(". On le garde.", ". We keep it.")
        elif verdict == "worse":
            txt = (
                L(f"Bilan du setup {label} : {gap} plus lent que {base_label}", f"Setup {label} review: {gap} slower than {base_label}")
                if delta > 0
                else L(f"Bilan du setup {label} : même chrono que {base_label}", f"Setup {label} review: same lap time as {base_label}")
            )
            if new:
                txt += L(f", et un nouveau problème : {new[0]}", f", and a new problem: {new[0]}")
            txt += L(
                f". Je te conseille de revenir à {base_label}, c'est un bouton dans l'atelier.",
                f". I'd go back to {base_label}, there's a button in the workshop.",
            )
        else:
            txt = L(
                f"Bilan du setup {label} : pas de vraie différence avec {base_label}. Garde celui où tu te sens le mieux.",
                f"Setup {label} review: no real difference from {base_label}. Keep the one you feel best in.",
            )
        return {
            "verdict": verdict,
            "delta": round(delta, 3),
            "label": label,
            "base": base_label,
            "base_version": base_ver,
            "fixed": fixed,
            "new": new,
            "text": txt,
        }

    def sync_active(self, track: str) -> str | None:
        """Lit dans LMU le setup chargé ("Paulricard\\Nom") et le sélectionne tout seul. Renvoie son nom s'il a changé."""
        import urllib.request as _u

        try:
            op = _u.build_opener(_u.ProxyHandler({}))
            with op.open("http://localhost:6397/rest/garage/summary", timeout=2) as r:
                j = json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            return None
        active = (j or {}).get("activeSetup") or ""
        if active != self._last_active:
            self._last_active = active
            # pas de « Circuit\\Nom » : c'est le setup d'usine, il n'existe pas en fichier
            self.factory = "\\" not in active
        if "\\" not in active:
            return None
        folder, name = active.split("\\", 1)
        file = name if name.endswith(".svm") else name + ".svm"
        if not (self.dir / folder / file).exists():
            return None
        try:
            m = car_model(Setup(self.dir / folder / file).vehicle)
        except Exception:
            m = ""
        if m and m != self.model:
            self.model = m  # changement de voiture : on passe à son historique
            self.cfg["last_setup_model"] = m
        st = self.state(track)
        if st["folder"] == folder and st["current"] == file:
            return None
        had = bool(st["current"])
        self.select(track, folder, file)
        try:
            self.loaded = Setup(self.dir / folder / file)
        except Exception:
            self.loaded = None
        print(f"  Setup chargé dans LMU détecté : {file}")
        return file if had else None  # 1re détection : l'analyse en cours porte déjà sur ce setup, on la garde

    def can_tyre(self, kind: str, i: int) -> bool:
        """Le conseil pneu (« un peu moins de carrossage » sur la roue i) est-il encore possible avec le setup chargé ?
        Faux si le réglage est déjà au bout (limites du garage LMU, butée apprise, ou le pilote l'a dit)."""
        s = getattr(self, "loaded", None)
        if s is None:
            return True  # setup inconnu : on garde le conseil
        sec = WHEEL_SECTIONS[i]
        if kind in ("camber_less", "camber_more"):
            d = self._direction(s, sec, "CamberSetting", +1)
            return self._step(s, sec, "CamberSetting", d if kind == "camber_less" else -d) is not None
        if kind in ("pressure_down", "pressure_up"):
            d = self._direction(s, sec, "PressureSetting", +1)
            return self._step(s, sec, "PressureSetting", -d if kind == "pressure_down" else d) is not None
        return True

    # ----------------------------------------------------------- crans
    def _step(self, setup: Setup, section: str, key: str, delta: int):
        """Index + delta, avec l'affichage attendu si on l'a déjà vu dans un de tes fichiers."""
        try:
            import driverlimits as dl

            pname = dl.from_setup(section, key)
            if pname and dl.blocked(setup.vehicle or "", pname):
                return None  # le pilote a dit que ce réglage était déjà au bout sur cette voiture
        except Exception:
            pass
        cur = setup.get(section, key)
        if cur is None:
            return None
        idx, disp, _ = cur
        known = self.catalog.get((setup.vehicle, section, key), {})
        if disp.startswith("APEX"):
            disp = known.get(idx, f"cran {idx}")
        new = idx + delta
        if re.fullmatch(r"\s*(n/?a|-+|—)\s*", disp or "", re.I):
            return None  # 27/12 : « Aileron arrière de N/A à +1 cran » (Peugeot 9X8) : pas réglable, même si le garage donne une plage
        game = game_limits(setup.vehicle)
        if game is not None:
            # voiture relevée dans le garage de LMU : on connaît la VRAIE plage, plus besoin de deviner
            rng = game.get(f"{section}/{key}")
            if rng is None or not rng[0] <= new <= rng[1]:
                return None  # pas réglable sur cette voiture, ou on sortirait de la plage permise par le jeu
        else:
            if not disp or disp.lower() in FIXED or any(f in disp.lower() for f in FIXED):
                return None
            if len(known) <= 1 and _num(disp) is None:
                return None  # réglage peut-être fixe sur cette voiture : on n'y touche pas
        if new < 0:
            return None
        # l'affichage dit déjà qu'on est au bout (« P1 (soft) », « 10 (max) ») : pas plus loin dans ce sens
        if (delta < 0 and re.search(r"\b(soft|min|mini)\b", disp, re.I)) or (delta > 0 and re.search(r"\b(hard|max|maxi)\b", disp, re.I)):
            return None
        lim = getattr(self, "_limits", {}).get(f"{section}|{key}")
        if lim and (new - lim["at"]) * lim["block"] > 0:
            # LMU a déjà refusé d'aller plus loin sur cette voiture (même si son garage dit le contraire :
            # radiateurs de la Porsche GT3 remis à « Open » à chaque fois, 28/11) : on ne repropose pas
            return None
        if game is None and known and new > max(known) + 3:
            return None
        if game is None and key == "CamberSetting" and new not in known:
            # le carrossage a des butées serrées (LMGT3 : −1,8° avant au minimum) : on ne propose que des valeurs
            # déjà vues dans tes setups de cette voiture, sinon LMU refuse et remet l'ancienne valeur
            return None
        if "AntiSway" in key and new == 0 and idx > 0:
            return None  # cran 0 = barre « Detached » (débranchée) : ce n'est pas « un cran plus souple »
        if re.search(r"d[eé]tach", disp or "", re.I):
            return None  # élément débranché (3e ressort « Détaché ») : le brancher n'est pas « un cran », on n'y touche pas
        if re.search(r"d[eé]tach", known.get(new, ""), re.I):
            return None
        to_disp, est = known.get(new), False
        if to_disp is None:
            # affichage = le numéro du cran (« P5 », « 6 ») : la nouvelle valeur se déduit sans deviner
            m = re.fullmatch(r"([A-Za-z]*)(\d+)", (disp or "").strip())
            if m and int(m.group(2)) == idx:
                to_disp = f"{m.group(1)}{new}"
        if to_disp is None:
            # pas encore vu dans tes fichiers : on l'estime à partir des valeurs connues (crans réguliers), sinon on dit « 1 cran de plus / de moins »
            pts = sorted((i, _num(d)) for i, d in known.items() if _num(d) is not None)
            unit = re.sub(r"^[\s\-+\d.,]+", "", disp or "").strip()
            if len(pts) >= 2 and pts[-1][0] != pts[0][0] and not re.search(r"\d", unit):
                # (pas pour « D22 H-H » ou « P5 » : ce ne sont pas des valeurs régulières, ça donnait « ≈ 21.2 D22 H-H »)
                step = (pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0])
                v = pts[0][1] + (new - pts[0][0]) * step
                to_disp = f"≈ {v:.{max(0, min(2, len(str(step).split('.')[-1]) if '.' in str(round(step, 2)) else 0))}f} {unit}".strip()
            elif "Radiator" in key or "Duct" in key:
                # radiateurs / écopes : cran 0 = « Open » ; un cran de plus = plus fermé (« +1 cran » ne disait rien)
                to_disp = L("plus fermé", "more closed") if delta > 0 else L("plus ouvert", "more open")
            else:
                n = abs(delta)
                # (la valeur actuelle est déjà dite à côté : « de P3 à −1 cran (depuis P3) » faisait doublon)
                to_disp = L(
                    f"{'+' if delta > 0 else '−'}{n} cran{'s' if n > 1 else ''}",
                    f"{'+' if delta > 0 else '−'}{n} click{'s' if n > 1 else ''}",
                )
            est = True
        return {
            "section": section,
            "key": key,
            "label": label(section, key),
            "from": idx,
            "to": new,
            "from_disp": disp,
            "to_disp": to_disp,
            "est": est,
        }

    def _bad_moves(self, st: dict) -> set:
        """Changements déjà essayés sur cette voiture qui ont rendu plus lent (≥ 2 dixièmes sur le meilleur tour,
        3 tours au moins) : {(essieu + clé, sens)}. L'atelier apprend ce qui ne marche pas pour TA voiture."""
        h = self.history.get(self._hkey(st.get("folder")), {})
        res, out = h.get("results", {}), set()
        for v in h.get("versions", []):
            if v.get("origin"):
                continue
            cur, base = res.get(v["label"]) or {}, res.get(v.get("base")) or {}
            if cur.get("laps", 0) < 3 or not cur.get("best") or not base.get("best") or cur["best"] - base["best"] < 0.2:
                continue
            for c in v.get("changes", []):
                sec = c.get("section", "")
                axle = (
                    "F" if sec.startswith("FRONT") and sec != "FRONTWING" else "R" if sec.startswith("REAR") and sec != "REARWING" else ""
                )
                if c.get("to") is not None and c.get("from") is not None and c["to"] != c["from"]:
                    out.add((axle + c["key"], 1 if c["to"] > c["from"] else -1))
        return out

    def _learn_limits(self, st: dict, s: Setup) -> dict:
        """Si LMU a remis un réglage à son ancienne valeur, c'est qu'Apex avait dépassé la plage permise sur cette voiture
        (ex. carrossage avant déjà au minimum) : on retient la butée pour ne plus le reproposer."""
        h = self.history.get(self._hkey(st["folder"]), {})
        # les butées sont celles de la voiture : valables sur tous les circuits
        lim = self.history.setdefault("_limits", {}).setdefault(s.vehicle or "?", {})
        vers = [v for v in h.get("versions", []) if v.get("backup")]
        if vers:
            try:
                b = Setup(Path(vers[-1]["backup"]))
            except Exception:
                b = None
            changed = False
            for (sec, key), (bi, bd, _) in b.values.items() if b else []:
                m = re.match(r"APEX \(avant : (.*)\)$", bd or "")
                cur = s.get(sec, key)
                if not m or not cur or cur[1].startswith("APEX") or cur[0] == bi or cur[1].strip() != m.group(1).strip():
                    continue
                k = f"{sec}|{key}"
                new = {"block": 1 if bi > cur[0] else -1, "at": cur[0]}
                if lim.get(k) != new:
                    lim[k] = new
                    changed = True
                    print(f"  Atelier : {key} ({sec}) remis par LMU à {cur[1]} : butée retenue")
            if changed:
                self._save()
        return lim

    def _direction(self, setup: Setup, section: str, key: str, default: int) -> int:
        """+1 si monter l'index fait monter la valeur affichée, -1 sinon (appris de tes fichiers)."""
        known = self.catalog.get((setup.vehicle, section, key), {})
        pts = sorted((i, _num(d)) for i, d in known.items() if _num(d) is not None)
        if len(pts) >= 2:
            return 1 if pts[-1][1] > pts[0][1] else -1
        return default

    # ----------------------------------------------------------- propositions
    def _live(self, s: Setup, live: dict) -> list[dict]:
        """Réglages changés dans la voiture pendant la session -> mêmes valeurs dans le fichier."""
        out = []
        why = L("réglage fait en piste", "set on track")
        bf = live.get("bias_front")
        cur = s.get("CONTROLS", "RearBrakeSetting")
        if bf and cur:
            idx, disp, _ = cur
            known = self.catalog.get((s.vehicle, "CONTROLS", "RearBrakeSetting"), {})
            pts = {i: _num(d) for i, d in known.items() if _num(d) is not None}
            if _num(disp) is not None and not disp.startswith("APEX"):
                pts[idx] = _num(disp)
            if len(pts) >= 2:
                xs = sorted(pts)
                slope = (pts[xs[-1]] - pts[xs[0]]) / (xs[-1] - xs[0])  # % avant par cran
                ref = idx if idx in pts else xs[0]
                if slope:
                    new = int(round(ref + (bf - pts[ref]) / slope))
                    if new != idx and new >= 0 and abs(new - idx) <= 15:
                        front = pts[ref] + (new - ref) * slope
                        to_disp = known.get(new, f"{front:.1f}:{100 - front:.1f}")
                        from_disp = known.get(idx, disp)
                        out.append(
                            {
                                "section": "CONTROLS",
                                "key": "RearBrakeSetting",
                                "label": label("CONTROLS", "RearBrakeSetting"),
                                "from": idx,
                                "to": new,
                                "from_disp": from_disp,
                                "to_disp": to_disp,
                                "live": True,
                                "why": L(f"{why} ({dec(f'{bf:.1f}')} % à l'avant)", f"{why} ({bf:.1f} % front)"),
                            }
                        )
        for k, key in (
            ("tc", "TractionControlMapSetting"),
            ("abs", "AntilockBrakeSystemMapSetting"),
            ("tccut", "TCPowerCutMapSetting"),
            ("tcslip", "TCSlipAngleMapSetting"),
        ):
            v, cur = live.get(k), s.get("CONTROLS", key)
            if v is None or (not v and k in ("tc", "abs")) or not cur:
                continue
            idx, disp, _ = cur
            if _num(disp) is None or int(_num(disp)) != idx or v == idx:
                continue  # réglage absent sur cette voiture (N/A) ou déjà à la bonne valeur
            out.append(
                {
                    "section": "CONTROLS",
                    "key": key,
                    "label": label("CONTROLS", key),
                    "from": idx,
                    "to": v,
                    "from_disp": disp,
                    "to_disp": str(v),
                    "live": True,
                    "why": L(f"{why} (sur {v})", f"{why} ({v})"),
                }
            )
        return out

    def _fuel(self, s: Setup, fuel: dict) -> dict | None:
        """Essence de départ (fichier Course ou Qualif) : litres -> cran du réglage FuelSetting."""
        litres = (fuel or {}).get("litres")
        cur = s.get("GENERAL", "FuelSetting")
        if not litres or not cur:
            return None
        idx, disp, _ = cur
        known = self.catalog.get((s.vehicle, "GENERAL", "FuelSetting"), {})
        pts = {i: _num(d) for i, d in known.items() if _num(d) is not None}
        if _num(disp) is not None:
            pts[idx] = _num(disp)
        if len(pts) >= 2:
            xs = sorted(pts)
            slope = (pts[xs[-1]] - pts[xs[0]]) / (xs[-1] - xs[0]) or 1.0
        else:
            slope = 1.0  # LMU : 1 cran = 1 litre
        ref = idx if idx in pts else min(pts) if pts else idx
        if ref not in pts:
            return None
        new = max(0, int(math.ceil(ref + (litres - pts[ref]) / slope - 1e-6)))
        if new == idx:
            return None
        val = pts[ref] + (new - ref) * slope
        return {
            "section": "GENERAL",
            "key": "FuelSetting",
            "label": L("Essence au départ", "Starting fuel"),
            "from": idx,
            "to": new,
            "from_disp": disp.split("(")[0].strip() or disp,
            "to_disp": f"{val:.1f}L",
            "fuel": True,
            "why": (
                L("essence pour la qualif : ", "fuel for qualifying: ")
                if fuel.get("mode") == "Qualif"
                else L("essence pour la course : ", "fuel for the race: ")
            )
            + fuel.get("why", ""),
        }

    def propose(
        self,
        track: str,
        issues: list,
        findings: list,
        live: dict | None = None,
        fuel: dict | None = None,
        brakes: list | None = None,
        engine: list | None = None,
    ) -> dict:
        self.scan()
        st = self.state_full(track)
        if self.factory:
            return {**st, "changes": [], "error": FACTORY_MSG()}
        if not st["folder"] or not st["current"]:
            return {**st, "changes": [], "error": L("Choisis d'abord le setup que tu utilises.", "First choose the setup you're using.")}
        path = self.dir / st["folder"] / st["current"]
        if not path.exists():
            return {**st, "changes": [], "error": L("Fichier introuvable.", "File not found.")}
        mm = self.class_mismatch(track)
        fam = lambda c: {"LMGT3": "GT3"}.get(str(c).split("_")[0], str(c).split("_")[0])
        if mm and fam(mm["car"]) != fam(mm["setup"]):
            # setup d'une autre catégorie (GT3 alors que tu roules en LMP2, 28/11) : ce que l'analyse a vu sur TA voiture
            # ne vaut rien pour ce fichier. On ne propose rien (une LMP2 ELMS avec un setup LMP2 reste possible : conversion)
            return {
                **st,
                "changes": [],
                "error": L(
                    f"Ce setup est pour une {mm['setup']}, mais tu roules en {mm['car']}. Charge au garage un setup de ta voiture "
                    "(Apex le détecte tout seul) ou choisis-le dans la liste.",
                    f"This setup is for a {mm['setup']}, but you're driving a {mm['car']}. Load a setup for your car in the garage "
                    "(Apex detects it) or pick it in the list.",
                ),
            }
        s = Setup(path)
        self._limits = self._learn_limits(st, s)
        changes, used, conflict = [], set(), {}
        act = (self._last_active or "").split("\\")[-1]
        loaded = not act or "\\" not in (self._last_active or "") or act.removesuffix(".svm") == st["current"].removesuffix(".svm")
        # « réglé en piste » n'a de sens que si le jeu a bien chargé CE setup (sinon : v2 créée mais pas encore
        # rechargée au garage -> Apex croyait que tu avais remis le TC à la main et créait une v3 pour l'annuler)
        for ch in self._live(s, live or {}) if loaded else []:  # ce que tu as réglé toi-même en piste passe en premier
            changes.append(ch)
            used.add((ch["section"], ch["key"]))
        if self.mode in ("Course", "Qualif") and (fuel or {}).get("mode", "Course") == self.mode:
            ch = self._fuel(s, fuel)
            if ch:
                changes.append(ch)
                used.add(("GENERAL", "FuelSetting"))

        def add(section, key, delta, why):
            if (section, key) in used or tried_bad(section, key, delta):
                return
            old = conflict.get((section, key))
            if old is not None and old != delta:
                return
            ch = self._step(s, section, key, delta)
            if ch:
                ch["why"] = why
                changes.append(ch)
                used.add((section, key))
                conflict[(section, key)] = delta

        # ce qui a déjà été essayé sur cette voiture et a rendu plus lent : on ne le repropose pas
        bad = self._bad_moves(st)

        def tried_bad(section, key, delta):
            axle = (
                "F"
                if section.startswith("FRONT") and section != "FRONTWING"
                else "R"
                if section.startswith("REAR") and section != "REARWING"
                else ""
            )
            return (axle + key, 1 if delta > 0 else -1) in bad

        def add_axle(axle, key, delta, why):
            """Réglage par roue (ressorts, amortisseurs…) : les deux roues d'un même essieu ensemble, ou rien."""
            secs = ("FRONTLEFT", "FRONTRIGHT") if axle == "F" else ("REARLEFT", "REARRIGHT")
            if any((sec, key) in used for sec in secs) or tried_bad(secs[0], key, delta):
                return
            got = [self._step(s, sec, key, delta) for sec in secs]
            if not all(got):
                return
            for ch in got:
                ch["why"] = why
                changes.append(ch)
                used.add((ch["section"], ch["key"]))

        # répartition de freinage : on raisonne en "% à l'avant"
        bias_dir = self._direction(s, "CONTROLS", "RearBrakeSetting", -1)  # index↑ = moins d'avant (Oreca)

        # 1) on regroupe par problème (« sous-virage au milieu » dans 4 virages = un seul problème, plus grave),
        #    on traite d'abord ce qui touche le plus de virages, et au plus MAX_BALANCE changements à la fois :
        #    sinon impossible de savoir lequel a aidé.
        groups = {}
        for it in issues:
            g = groups.setdefault((it["kind"], it["where"]), {"n": 0, "fast": 0, "why": it["text"], "corners": []})
            g["n"] += 4 if it["corner"] == 0 else 1
            g["fast"] += 1 if it.get("fast") else 0
            g["corners"].append(it["corner"])
        prio = {"blocage": 0, "survirage": 1, "sous-virage": 2, "patinage": 3, "surbraquage": 9}
        coast, power = +1, +1  # différentiel : index↑ = plus de blocage (affichage pas fiable pour le deviner)
        less_pressure = -self._direction(s, "CONTROLS", "BrakePressureSetting", +1)
        # hauteur de caisse : sens « plus haut » (assiette pour l'aéro, garde au sol)
        up_f = self._direction(s, "FRONTLEFT", "RideHeightSetting", +1)
        up_r = self._direction(s, "REARLEFT", "RideHeightSetting", +1)
        balance = 0
        for (k, w), g in sorted(groups.items(), key=lambda kv: (-kv[1]["n"], prio.get(kv[0][0], 5))):
            if balance >= MAX_BALANCE:
                break
            n = g["n"]
            clicks = 2 if n >= 4 else 1
            fast = g["fast"] * 2 > len(g["corners"])
            why = (
                g["why"]
                if len(g["corners"]) == 1
                else L(
                    f"{g['why']} (et {len(g['corners']) - 1} autre{'s' if len(g['corners']) > 2 else ''})",
                    f"{g['why']} (and {len(g['corners']) - 1} more)",
                )
            )
            cands = []  # (section, clé, sens) : on prend le premier qui existe sur cette voiture
            if k == "blocage":
                if n <= 2:
                    continue  # 1 ou 2 virages : c'est le pilotage, pas le setup
                if "avant" in w:
                    cands = [
                        ("CONTROLS", "AntilockBrakeSystemMapSetting", +1),
                        ("CONTROLS", "BrakePressureSetting", less_pressure),
                        ("CONTROLS", "RearBrakeSetting", -bias_dir),
                    ]
                else:
                    cands = [("DRIVELINE", "DiffCoastSetting", coast), ("CONTROLS", "RearBrakeSetting", bias_dir)]
                clicks = 1
            elif k == "patinage":
                cands = [
                    ("CONTROLS", "TractionControlMapSetting", +1),
                    ("CONTROLS", "TCPowerCutMapSetting", +1),
                    ("DRIVELINE", "DiffPowerSetting", -power),
                    ("DRIVELINE", "DiffPreloadSetting", +1),
                    ("R*", "SpringSetting", -1),
                    ("R*", "SlowBumpSetting", -1),
                ]
            elif k == "sous-virage":
                # de la correction la plus douce à la plus forte ; « F* » / « R* » = les deux roues de l'essieu
                if w == "entrée":
                    cands = [
                        ("SUSPENSION", "FrontAntiSwaySetting", -1),
                        ("DRIVELINE", "DiffCoastSetting", -coast),
                        ("F*", "SlowBumpSetting", -1),
                        ("R*", "SlowReboundSetting", +1),
                        ("SUSPENSION", "FrontToeInSetting", -1),
                        ("SUSPENSION", "RearAntiSwaySetting", +1),
                        ("CONTROLS", "RearBrakeSetting", -bias_dir),
                    ]
                elif w == "milieu":
                    # virages rapides : l'aéro d'abord (aileron avant, puis arrière un cran plus haut = plus d'assiette,
                    # l'appui passe vers l'avant) ; virages lents : la mécanique d'abord
                    cands = (
                        [("FRONTWING", "FWSetting", +1), ("R*", "RideHeightSetting", up_r), ("SUSPENSION", "FrontAntiSwaySetting", -1)]
                        if fast
                        else [("SUSPENSION", "FrontAntiSwaySetting", -1), ("FRONTWING", "FWSetting", +1)]
                    )
                    cands += [
                        ("F*", "SpringSetting", -1),
                        ("SUSPENSION", "RearAntiSwaySetting", +1),
                        ("R*", "SpringSetting", +1),
                        ("REARWING", "RWSetting", -1),
                    ]
                else:
                    cands = [
                        ("DRIVELINE", "DiffPowerSetting", -power),
                        ("DRIVELINE", "DiffPreloadSetting", -1),
                        ("SUSPENSION", "FrontAntiSwaySetting", -1),
                        ("F*", "SlowReboundSetting", -1),
                        ("R*", "SlowBumpSetting", +1),
                        ("SUSPENSION", "RearAntiSwaySetting", +1),
                    ]
            elif k == "survirage":
                if w == "entrée":
                    cands = [
                        ("DRIVELINE", "DiffCoastSetting", coast),
                        ("CONTROLS", "RearBrakeSetting", bias_dir),
                        ("R*", "SlowReboundSetting", -1),
                        ("F*", "SlowBumpSetting", +1),
                        ("SUSPENSION", "RearToeInSetting", +1),
                    ]
                elif w == "milieu":
                    # virages rapides : aileron arrière, puis avant un cran plus haut (moins d'assiette, l'appui recule)
                    cands = (
                        [("REARWING", "RWSetting", +1), ("F*", "RideHeightSetting", up_f), ("SUSPENSION", "RearAntiSwaySetting", -1)]
                        if fast
                        else [("SUSPENSION", "RearAntiSwaySetting", -1), ("REARWING", "RWSetting", +1)]
                    )
                    cands += [
                        ("R*", "SpringSetting", -1),
                        ("SUSPENSION", "FrontAntiSwaySetting", +1),
                        ("SUSPENSION", "RearToeInSetting", +1),
                        ("F*", "SpringSetting", +1),
                    ]
                else:
                    cands = [
                        ("CONTROLS", "TractionControlMapSetting", +1),
                        ("SUSPENSION", "RearAntiSwaySetting", -1),
                        ("DRIVELINE", "DiffPowerSetting", -power),
                        ("R*", "SlowBumpSetting", -1),
                        ("F*", "SlowReboundSetting", +1),
                        ("CONTROLS", "TCSlipAngleMapSetting", +1),
                        ("SUSPENSION", "FrontAntiSwaySetting", +1),
                    ]
            for sec, key, d in cands:
                before = len(changes)
                put = (lambda dd: add_axle(sec[0], key, dd, why)) if sec in ("F*", "R*") else (lambda dd: add(sec, key, dd, why))
                if sec in ("F*", "R*"):
                    put(d)  # suspension : un seul cran à la fois
                else:
                    put(d * clicks)
                    if len(changes) == before and clicks > 1:
                        put(d)  # pas de 2e cran possible : on en met un
                if len(changes) > before:
                    balance += 1
                    break

        # 2) freins : écopes selon la température (trop chauds = on ouvre, trop froids = on ferme)
        if brakes:
            carbon = any(c in (self.car_class or "").upper() for c in ("HYPER", "LMH", "LMDH", "LMP2", "LMP3"))
            hot, cold = (950.0, 400.0) if carbon else (750.0, 350.0)
            for i, (sec_key, axle) in enumerate(
                (("BrakeDuctSetting", L("avant", "front")), ("BrakeDuctRearSetting", L("arrière", "rear")))
            ):
                t = brakes[i]
                if t > hot:
                    add("BODYAERO", sec_key, -1, L(f"freins {axle} trop chauds ({t:.0f} °C)", f"{axle} brakes too hot ({t:.0f} °C)"))
                elif 0 < t < cold:
                    add("BODYAERO", sec_key, +1, L(f"freins {axle} trop froids ({t:.0f} °C)", f"{axle} brakes too cold ({t:.0f} °C)"))

        # 3) radiateurs : moteur trop chaud = on ouvre, trop froid = on ferme (cran 0 = « Open » dans LMU)
        if engine and len(engine) == 2:
            for t, key, hot, cold, what in (
                (engine[0], "WaterRadiatorSetting", 108.0, 75.0, L("eau", "water")),
                (engine[1], "OilRadiatorSetting", 128.0, 85.0, L("huile", "oil")),
            ):
                if t > hot:
                    add("BODYAERO", key, -1, L(f"moteur trop chaud ({what} {t:.0f} °C)", f"engine too hot ({what} {t:.0f} °C)"))
                elif 0 < t < cold:
                    add("BODYAERO", key, +1, L(f"moteur trop froid ({what} {t:.0f} °C)", f"engine too cold ({what} {t:.0f} °C)"))

        # 4) amortisseurs rapides et butées (suspension.py) : un cran plus souple, les deux roues de l'essieu ensemble
        SUSP = {
            "fast_bump_soft": (
                "FastBumpSetting",
                L("vibreurs mal encaissés, la voiture saute", "kerbs badly absorbed, the car is jumping"),
            ),
            "fast_rebound_soft": (
                "FastReboundSetting",
                L("la roue décolle après les bosses et les vibreurs", "the wheel lifts off after bumps and kerbs"),
            ),
            "packer_less": (
                "PackerSetting",
                L("la suspension talonne sur sa butée", "the suspension is hitting its bump stop"),
            ),
        }
        for kind, axle in findings:
            if kind not in SUSP or axle not in {"F", "R"}:
                continue
            key, why = SUSP[kind]
            ax = L("avant", "front") if axle == "F" else L("arrière", "rear")
            sec = "FRONTLEFT" if axle == "F" else "REARLEFT"
            add_axle(axle, key, -self._direction(s, sec, key, +1), f"{why} ({ax})")
        findings = [f for f in findings if f[0] not in SUSP]

        # 5) garde au sol (suspension.py), par essieu : le fond touche, ou la voiture est plus haute qu'il ne faut
        ride = {(k, a) for k, a in findings if k in {"ride_up", "ride_up_fast", "ride_down"}}
        for kind, axle in sorted(ride):
            if axle not in {"F", "R"}:
                continue
            ax = L("avant", "front") if axle == "F" else L("arrière", "rear")
            up = up_f if axle == "F" else up_r
            pre = "Front" if axle == "F" else "Rear"
            spring, packer = pre + "3rdSpringSetting", pre + "3rdPackerSetting"  # 3e élément (prototypes)
            other = "R" if axle == "F" else "F"
            before = len(changes)
            if kind == "ride_up_fast":
                # à haute vitesse c'est l'appui qui écrase la voiture : on tient d'abord la caisse avec le 3e élément
                # (prototypes), sinon on remonte cet essieu
                why = L(
                    f"le fond touche à l'{ax} à haute vitesse (appui)", f"the floor hits the ground at the {ax} at high speed (downforce)"
                )
                for k in (spring, packer):
                    if len(changes) == before:
                        add("SUSPENSION", k, self._direction(s, "SUSPENSION", k, +1), why)
                if len(changes) == before:
                    add_axle(axle, "RideHeightSetting", up, why)
            elif kind == "ride_up":
                why = L(f"le fond touche à l'{ax} (bosses, vibreurs)", f"the floor hits the ground at the {ax} (bumps, kerbs)")
                add_axle(axle, "RideHeightSetting", up, why)
                if len(changes) == before:
                    add("SUSPENSION", packer, self._direction(s, "SUSPENSION", packer, +1), why)
            elif ("ride_down", other) in ride:
                # les deux essieux ensemble : plus d'appui sans changer l'équilibre ; à essayer (annulé si plus lent)
                add_axle(
                    axle,
                    "RideHeightSetting",
                    -up,
                    L(
                        "à essayer : le fond reste à plus de 25 mm du sol, un cran plus bas donne plus d'appui",
                        "worth a try: the floor stays over 25 mm off the ground, one click lower gives more downforce",
                    ),
                )
        findings = [f for f in findings if f[0] not in {"ride_up", "ride_up_fast", "ride_down"}]

        sym = (s.get("GENERAL", "Symmetric") or (0,))[0] == 1
        names = L("avant gauche|avant droit|arrière gauche|arrière droit", "front left|front right|rear left|rear right").split("|")
        for kind, i in findings:
            if not isinstance(i, int) or not 0 <= i < 4:
                continue  # constatations de pneu seulement (roue 0 à 3)
            wheels = [i, i ^ 1] if sym else [i]  # symétrique : même réglage des deux côtés
            for wi in wheels:
                sec = WHEEL_SECTIONS[wi]
                why = L(f"températures du pneu {names[i]}", f"{names[i]} tyre temperatures")
                if kind in ("camber_less", "camber_more"):
                    # valeur affichée négative : "moins de carrossage" = valeur qui monte vers 0
                    d = self._direction(s, sec, "CamberSetting", +1)
                    add(sec, "CamberSetting", d if kind == "camber_less" else -d, why)
                elif kind in ("pressure_down", "pressure_up"):
                    d = self._direction(s, sec, "PressureSetting", +1)
                    add(sec, "PressureSetting", -d if kind == "pressure_down" else d, why)

        return {**st, "vehicle": s.vehicle, "changes": changes, "error": None}

    # ----------------------------------------------------------- création
    # ---------------------------------------------------------------- variantes et conseils mis de côté (17/12)
    @staticmethod
    def _clean_variant(name: str) -> str | None:
        """Nom choisi pour une variante -> « APEX <nom>.svm » (toujours APEX : on ne touche jamais aux setups du pilote)."""
        n = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(name or "")).strip().removesuffix(".svm").strip()
        n = re.sub(r"^APEX\s+", "", n, flags=re.I).strip()
        n = re.sub(r"\s+", " ", n)[:80].strip(" .")
        return f"APEX {n}.svm" if n else None

    def variant_name(self, track: str) -> str:
        """Nom proposé pour « enregistrer dans un autre fichier » : « Oreca 07 Interlagos WEC Essai 1 »."""
        st = self.state(track)
        if not st.get("folder"):
            return ""
        try:
            base = Setup(self.dir / st["folder"] / st["current"]) if st.get("current") else None
        except Exception:
            base = None
        stem = self.apex_name(st["folder"], base).removesuffix(".svm").removeprefix("APEX ")
        stem = re.sub(rf"\s+{re.escape(self.mode)}$", "", stem) if self.mode else stem
        k = 1
        while (self.dir / st["folder"] / f"APEX {stem} Essai {k}.svm").exists():
            k += 1
        return f"{stem} Essai {k}"

    def park(self, track: str, changes: list[dict]) -> None:
        """Conseils proposés mais pas appliqués : gardés pour plus tard (on retient le sens du changement)."""
        st = self.state(track)
        if not st.get("folder"):
            return
        h = self.history.setdefault(self._hkey(st["folder"]), {"versions": [], "results": {}})
        pk = h.setdefault("parked", {})
        for c in changes:
            if c.get("live") or c.get("fuel") or c.get("from") is None or c.get("to") is None or c["to"] == c["from"]:
                continue  # réglage déjà fait en piste, ou essence : rien à garder
            pk[f"{c['section']}|{c['key']}"] = {
                "section": c["section"],
                "key": c["key"],
                "label": c.get("label") or label(c["section"], c["key"]),
                "delta": int(c["to"]) - int(c["from"]),
                "why": c.get("why", ""),
                "date": time.strftime("%d/%m/%Y %H:%M"),
            }
        self._save()

    def _unpark(self, h: dict, changes: list[dict]) -> None:
        pk = h.get("parked") or {}
        for c in changes:
            pk.pop(f"{c['section']}|{c['key']}", None)

    def parked(self, track: str) -> list[dict]:
        """Conseils mis de côté, recalculés sur le setup en cours (sa valeur a pu changer depuis)."""
        st = self.state(track)
        if not st.get("folder") or not st.get("current"):
            return []
        h = self.history.get(self._hkey(st["folder"]), {})
        try:
            base = Setup(self.dir / st["folder"] / st["current"])
        except Exception:
            return []
        out = []
        for k, p in (h.get("parked") or {}).items():
            c = self._step(base, p["section"], p["key"], p["delta"])
            if c:
                out.append({**c, "why": p.get("why", ""), "date": p.get("date", ""), "pkey": k})
        return out

    def drop_parked(self, track: str, keys: list[str]) -> None:
        st = self.state(track)
        h = self.history.get(self._hkey(st.get("folder")), {})
        for k in keys or []:
            (h.get("parked") or {}).pop(k, None)
        self._save()

    def apply_parked(self, track: str, keys: list[str], as_name: str | None = None) -> dict:
        chosen = [c for c in self.parked(track) if c["pkey"] in set(keys or [])]
        if not chosen:
            return {"error": L("Coche d'abord un conseil.", "Tick a suggestion first.")}
        return self.create(track, chosen, as_name=as_name)

    def create(self, track: str, changes: list[dict], as_name: str | None = None) -> dict:
        """Met à jour LE fichier "APEX <circuit>.svm" (un seul par circuit).
        Chaque version est aussi copiée dans setup_backups/ pour pouvoir revenir en arrière.
        `as_name` : enregistrer plutôt dans un autre fichier (« APEX <nom>.svm »), sans toucher au fichier APEX
        habituel ni à ses versions (17/12, demande de Laurent : garder le setup de base et essayer une variante)."""
        st = self.state(track)
        if not st["folder"] or not st["current"] or not changes:
            return {"error": L("Rien à créer.", "Nothing to create.")}
        folder = self.dir / st["folder"]
        base = Setup(folder / st["current"])
        if as_name is not None:
            return self._create_variant(st, base, changes, as_name)
        name = self.apex_name(st["folder"], base)
        apex = folder / name
        if apex.exists() and not Setup(apex).is_apex():
            return {
                "error": L(
                    f"Un fichier « {name} » existe déjà et n'a pas été créé par Apex Radio : je n'y touche pas.",
                    f"A file \"{name}\" already exists and wasn't created by Apex Radio: I won't touch it.",
                )
            }
        h = self.history.setdefault(self._hkey(st["folder"]), {"versions": [], "results": {}})
        mdl = car_model(base.vehicle) or self.model
        bdir = BACKUPS / re.sub(r"[^A-Za-z0-9_-]+", "_", "_".join(x for x in (st["folder"], mdl, self.mode) if x))
        bdir.mkdir(parents=True, exist_ok=True)
        # v1 = le setup de départ (le tien), gardé pour pouvoir y revenir
        if not h["versions"]:
            shutil.copyfile(base.path, bdir / "v1.svm")
            h["versions"].append(
                {
                    "version": 1,
                    "label": "v1",
                    "base": st["current"],
                    "date": time.strftime("%d/%m/%Y %H:%M"),
                    "changes": [],
                    "backup": str(bdir / "v1.svm"),
                    "origin": True,
                }
            )
            if st["label"] and st["label"] in h.get("results", {}):
                h["results"]["v1"] = h["results"].pop(st["label"])
        n = max(v["version"] for v in h["versions"]) + 1
        from_label = st["label"] if st["current"] == name else "v1" if st["current"] == h["versions"][0]["base"] else st["current"]
        note = "Apex Radio %s v%d (depuis %s) : %s" % (
            self.mode,
            n,
            from_label,
            "; ".join(f"{c['label']} {c['from_disp']} -> {c['to_disp']}" for c in changes),
        )
        conv = self.target_vehicle(base)
        if conv:
            note = note.replace(
                "Apex Radio %s v%d" % (self.mode, n),
                "Apex Radio %s v%d (converti %s -> %s)" % (self.mode, n, series_tag(setup_class(base.vehicle)), self.tag()),
                1,
            )
        try:
            base.write_copy(apex, changes, note[:500], overwrite=apex.exists(), vehicle=conv)
        except PermissionError:
            return {
                "error": L(
                    "Windows refuse l'écriture dans le dossier des setups. "
                    "Lance Apex Radio en administrateur, ou déplace LMU hors de Program Files.",
                    "Windows won't allow writing to the setups folder. Run Apex Radio as administrator, or move LMU out of Program Files.",
                )
            }
        shutil.copyfile(apex, bdir / f"v{n}.svm")
        h["versions"].append(
            {
                "version": n,
                "label": f"v{n}",
                "base": from_label,
                "date": time.strftime("%d/%m/%Y %H:%M"),
                "backup": str(bdir / f"v{n}.svm"),
                "changes": [
                    {k: c[k] for k in ("label", "key", "section", "from", "to", "from_disp", "to_disp", "why") if k in c} for c in changes
                ],
            }
        )
        h["current"], h["apex_file"], h["apex_label"] = name, name, f"v{n}"
        self._unpark(h, changes)
        self._prune(h)
        self._save()
        self.scan(force=True)
        return {
            "file": name,
            "version": f"v{n}",
            "error": None,
            "converted": (series_tag(setup_class(base.vehicle)), self.tag()) if conv else None,
        }

    def _create_variant(self, st: dict, base: "Setup", changes: list[dict], as_name: str) -> dict:
        name = self._clean_variant(as_name)
        if not name:
            return {"error": L("Donne un nom au fichier.", "Give the file a name.")}
        folder = self.dir / st["folder"]
        dest = folder / name
        if dest.exists() and not Setup(dest).is_apex():
            return {
                "error": L(
                    f"Un fichier « {name} » existe déjà et n'a pas été créé par Apex Radio : je n'y touche pas.",
                    f"A file \"{name}\" already exists and wasn't created by Apex Radio: I won't touch it.",
                )
            }
        note = "Apex Radio variante (depuis %s) : %s" % (
            st["current"],
            "; ".join(f"{c['label']} {c['from_disp']} -> {c['to_disp']}" for c in changes),
        )
        try:
            base.write_copy(dest, changes, note[:500], overwrite=dest.exists(), vehicle=self.target_vehicle(base))
        except PermissionError:
            return {
                "error": L("Windows refuse l'écriture dans le dossier des setups.", "Windows won't allow writing to the setups folder.")
            }
        h = self.history.setdefault(self._hkey(st["folder"]), {"versions": [], "results": {}})
        h.setdefault("variants", []).append(
            {"file": name, "base": st["current"], "date": time.strftime("%d/%m/%Y %H:%M"), "changes": [c.get("label") for c in changes]}
        )
        h["variants"] = h["variants"][-20:]
        self._unpark(h, changes)
        self._save()
        self.scan(force=True)
        return {"file": name, "version": L("autre fichier", "separate file"), "error": None, "variant": True, "converted": None}

    KEEP = 3  # versions APEX gardées en plus de la v1 (ton setup de départ, jamais effacé)

    def _prune(self, h: dict) -> None:
        """Efface les vieilles versions : on garde la v1 (ton setup de départ) et les 3 dernières."""
        apex = [v for v in h.get("versions", []) if not v.get("origin")]
        for v in apex[: -self.KEEP]:
            try:
                Path(v.get("backup", "")).unlink(missing_ok=True)
            except Exception:
                pass
            h.get("results", {}).pop(v.get("label"), None)
            h["versions"].remove(v)

    def restore(self, track: str, version: int) -> dict:
        """Remet une ancienne version dans le fichier APEX du circuit."""
        st = self.state(track)
        h = self.history.get(self._hkey(st["folder"]), {})
        v = next((x for x in h.get("versions", []) if x["version"] == version), None)
        if not v or not Path(v["backup"]).exists():
            return {"error": L("Version introuvable.", "Version not found.")}
        name = self.apex_name(st["folder"], Setup(Path(v["backup"])))
        apex = self.dir / st["folder"] / name
        if apex.exists() and not Setup(apex).is_apex():
            return {
                "error": L(
                    f"« {name} » n'a pas été créé par Apex Radio : je n'y touche pas.",
                    f"\"{name}\" wasn't created by Apex Radio: I won't touch it.",
                )
            }
        src = Setup(Path(v["backup"]))
        try:
            src.write_copy(apex, [], f"Apex Radio {self.mode} v{version} (version restaurée)", overwrite=apex.exists())
        except PermissionError:
            return {
                "error": L("Windows refuse l'écriture dans le dossier des setups.", "Windows won't allow writing to the setups folder.")
            }
        h["current"], h["apex_file"], h["apex_label"] = name, name, f"v{version}"
        self._save()
        return {"file": name, "version": f"v{version}", "error": None}
