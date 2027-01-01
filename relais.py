"""
Planificateur de relais pour les courses d'endurance en équipe.

Avant la course (page RELAIS du tableau de bord) : les pilotes, la durée de la course et la durée
visée d'un relais. Apex en déduit le plan (combien de relais, qui roule quand).

En course, sur le PC où Apex tourne :
- au départ, il rappelle le plan ;
- il choisit le bon arrêt pour changer de pilote : à chaque arrêt essence prévu, il regarde si le
  relais en cours est plus proche de sa durée visée en s'arrêtant là ou au plein suivant ;
- s'il n'y a pas d'arrêt essence au bon moment (relais plus courts qu'un plein), il annonce la fin
  du relais à l'heure ;
- après chaque changement de pilote, le temps qui reste est réparti entre les relais restants :
  si un relais a duré plus ou moins longtemps (dégâts, neutralisation…), le plan se recalcule tout seul.

Le pilote au volant est reconnu par son nom dans le jeu quand il correspond à un des pilotes entrés.
"""

from __future__ import annotations

import json
import math
import re
import time
from types import SimpleNamespace as NS

from i18n import L
from paths import DATA

CFG = DATA / "relais.json"
TANKS = DATA / "relais_pleins.json"  # durée d'un plein retenue par circuit + voiture (le planning reste jeu fermé)
DEFAULT = {
    "on": False,
    "drivers": ["", ""],
    "race_min": 360,
    "stint_min": 60,
    "mode": "pleins",
    "tanks": 2,
    "tank_min": 0,
    "tyres": True,
    "name": "",
    "date": "",
    "start": "",
    "essais": 0,  # minutes d'essais avant la course (l'heure entrée est celle du début de l'épreuve)
    "qualif": 0,  # minutes de qualif
    "attente": 0,  # minutes entre la fin de la qualif et le feu vert (grille, tour de formation)
    "unavail": {},
    # relais de longueurs différentes (frise à la souris) : nombre de pleins de chaque relais, ou minutes de chaque relais.
    # Vide = tous les relais pareils.
    "stint_tanks": [],
    "stint_mins": [],
    "stint_tyres": [],  # train de pneus choisi pour chaque relais (« Q » = celui des qualifs, « T3 »…), vide = automatique
    "tyre_max": 3,  # en automatique : un train de pneus fait au plus N relais (et on change au changement de pilote)
    "spare_tyres": 0,  # pneus de secours gardés (affichés dans le total)
    "stint_drivers": [],  # pilote choisi pour chaque relais dans le tableau (vide = à tour de rôle)
    "game_start": "",  # heure dans le jeu au feu vert (« 14:00 »), vide = inconnue
    "time_scale": 1,  # vitesse du temps dans le jeu (x1, x2, x4…)
}


def load() -> dict:
    try:
        cfg = {**DEFAULT, **json.loads(CFG.read_text(encoding="utf-8"))}
    except Exception:
        cfg = dict(DEFAULT)
    cfg = clean(cfg)
    if expired(cfg):
        # épreuve datée d'avant-hier ou plus : on ne garde pas le planning actif (sinon, à la course solo suivante,
        # Apex annonçait des relais et « ton équipier prend le volant » : retour de pilotes, 07/12)
        print(f"  Relais : épreuve du {cfg['date']} passée, planning désactivé")
        cfg = save({**cfg, "on": False})
    return cfg


def expired(cfg: dict, today=None) -> bool:
    """Planning activé pour une épreuve dont la date est passée (veille comprise pour les courses de nuit)."""
    if not cfg.get("on") or not cfg.get("date"):
        return False
    import datetime as _dt

    try:
        d = _dt.date.fromisoformat(cfg["date"])
    except ValueError:
        return False
    today = today or _dt.date.today()
    return (today - d).days >= 2


def clean(cfg: dict) -> dict:
    drivers = [str(d).strip()[:24] for d in (cfg.get("drivers") or []) if str(d).strip()][:8]
    try:
        race = max(10, min(48 * 60, int(float(cfg.get("race_min") or 0))))
    except (TypeError, ValueError):
        race = DEFAULT["race_min"]
    try:
        stint = max(10, min(6 * 60, int(float(cfg.get("stint_min") or 0))))
    except (TypeError, ValueError):
        stint = DEFAULT["stint_min"]
    try:
        tanks = max(1, min(10, int(float(cfg.get("tanks") or 2))))
    except (TypeError, ValueError):
        tanks = 2
    try:
        tank_min = max(0, min(300, int(float(cfg.get("tank_min") or 0))))  # 0 = automatique
    except (TypeError, ValueError):
        tank_min = 0
    mode = "temps" if cfg.get("mode") == "temps" else "pleins"
    start = str(cfg.get("start") or "").strip()
    start = start if re.fullmatch(r"([01]?\d|2[0-3])[:h][0-5]\d", start) else ""
    date = str(cfg.get("date") or "").strip()
    date = date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) else ""
    if cfg.get("start_utc") and start:
        # heure tapée telle qu'affichée sur Race Control (UTC) : on garde l'heure de chez le joueur
        date, start = from_utc(date, start.replace("h", ":"))

    def mins(k):
        try:
            return max(0, min(300, int(float(cfg.get(k) or 0))))
        except (TypeError, ValueError):
            return 0

    essais, qualif, attente = mins("essais"), mins("qualif"), mins("attente")
    t0 = _hm(start)
    green = None if t0 is None else (t0 + essais + qualif + attente) % 1440

    def ints(k, lo, hi):
        v = cfg.get(k)
        if not isinstance(v, list):
            return []
        try:
            return [max(lo, min(hi, int(round(float(x))))) for x in v[:60]]
        except (TypeError, ValueError):
            return []

    stint_tanks = ints("stint_tanks", 1, 10)
    if all(t == tanks for t in stint_tanks):
        stint_tanks = []  # tous pareils : rien de particulier à retenir
    stint_mins = ints("stint_mins", 5, 6 * 60)
    if len(stint_mins) < 2 or len(set(stint_mins)) == 1:
        stint_mins = []
    game = str(cfg.get("game_start") or "").strip()
    game = game.replace("h", ":") if re.fullmatch(r"([01]?\d|2[0-3])[:h][0-5]\d", game) else ""
    try:
        scale = max(1, min(60, int(float(cfg.get("time_scale") or 1))))
    except (TypeError, ValueError):
        scale = 1
    stt = cfg.get("stint_tyres")
    stt = [str(x).strip().upper()[:4] for x in stt[:60]] if isinstance(stt, list) else []
    stt = [x if re.fullmatch(r"Q|T[1-9]\d?", x) else "" for x in stt]
    if not any(stt):
        stt = []
    try:
        tmax = max(1, min(6, int(float(cfg.get("tyre_max") or 3))))
    except (TypeError, ValueError):
        tmax = 3
    try:
        spare = max(0, min(8, int(float(cfg.get("spare_tyres") or 0))))
    except (TypeError, ValueError):
        spare = 0
    sd = cfg.get("stint_drivers")
    sd = [str(x).strip()[:24] for x in sd[:60]] if isinstance(sd, list) else []
    sd = [x if x in drivers else "" for x in sd]
    if not any(sd):
        sd = []
    un = cfg.get("unavail") or {}
    un = {str(k)[:24]: str(v)[:120] for k, v in (un.items() if isinstance(un, dict) else []) if str(k).strip() and str(v).strip()}
    return {
        "on": bool(cfg.get("on")),
        "drivers": drivers,
        "race_min": race,
        "stint_min": stint,
        "mode": mode,
        "tanks": tanks,
        "tank_min": tank_min,
        "tyres": cfg.get("tyres", True) is not False,
        "name": str(cfg.get("name") or "").strip()[:60],
        "date": date,
        "start": start.replace("h", ":"),
        "essais": essais,
        "qualif": qualif,
        "attente": attente,
        # feu vert prévu : début de l'épreuve + essais + qualif + attente. Toutes les heures de relais partent de là.
        "green": f"{green // 60:02d}:{green % 60:02d}" if green is not None else "",
        "unavail": un,
        "stint_tanks": stint_tanks,
        "stint_mins": stint_mins,
        "game_start": game,
        "time_scale": scale,
        "stint_drivers": sd,
        "stint_tyres": stt,
        "tyre_max": tmax,
        "spare_tyres": spare,
    }


def from_utc(date: str, start: str, tz=None) -> tuple[str, str]:
    """Heure lue sur un site de courses en UTC (Race Control, GridFinder…) → date et heure chez le joueur.
    « 2026-12-20 », « 09:00 » → (« 2026-12-20 », « 10:00 ») en hiver à Paris. La date peut changer (23:30 UTC)."""
    import datetime as _dt

    m = _hm(start)
    if m is None:
        return date, start
    try:
        day = _dt.date.fromisoformat(date) if date else _dt.date.today()
    except ValueError:
        return date, start
    at = _dt.datetime(day.year, day.month, day.day, m // 60, m % 60, tzinfo=_dt.timezone.utc).astimezone(tz)
    return (at.date().isoformat() if date else date), f"{at.hour:02d}:{at.minute:02d}"


def _hm(txt: str) -> int | None:
    """« 21:53 » ou « 21h53 » → minutes depuis minuit."""
    m = re.fullmatch(r"\s*([01]?\d|2[0-3])[:h]([0-5]\d)\s*", txt or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def windows(cfg: dict, driver: str) -> list[tuple[int, int]]:
    """Indisponibilités d'un pilote, en minutes depuis le départ : « 21:50-22:50, 01:00-02:00 »."""
    t0 = _hm(cfg.get("green_real") or cfg.get("green") or cfg.get("start", ""))
    if t0 is None:
        return []
    out = []
    for part in re.split(r"[,;]", (cfg.get("unavail") or {}).get(driver, "")):
        a, _, b = part.partition("-")
        ma, mb = _hm(a), _hm(b)
        if ma is None or mb is None:
            continue
        ra, rb = (ma - t0) % 1440, (mb - t0) % 1440
        if rb <= ra:
            rb += 1440
        out.append((ra, rb))
    return out


def clock(cfg: dict, minute: float | None) -> str | None:
    """Minutes depuis le départ → heure réelle (« 23:48 ») si l'heure de départ est connue."""
    t0 = _hm(cfg.get("green_real") or cfg.get("green") or cfg.get("start", ""))
    if t0 is None or minute is None:
        return None
    m = int(round(t0 + minute)) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def game_clock(cfg: dict, minute: float | None) -> str | None:
    """Minutes depuis le feu vert → heure dans le jeu (« 21:30 ») : heure en jeu au départ et vitesse du temps,
    celles mesurées en course si Apex les a vues, sinon celles entrées dans la page."""
    t0 = _hm(cfg.get("game_start_real") or cfg.get("game_start") or "")
    if t0 is None or minute is None:
        return None
    m = int(round(t0 + minute * (cfg.get("time_scale_real") or cfg.get("time_scale") or 1))) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def _assign(cfg: dict, stints: list[dict]) -> list[dict]:
    """Répartit les pilotes à tour de rôle en sautant ceux qui ne sont pas disponibles pendant le relais."""
    d = names(cfg)
    busy = {x: windows(cfg, x) for x in d}
    chosen = cfg.get("stint_drivers") or []
    k = 0
    for i, st in enumerate(stints):
        if i < len(chosen) and chosen[i] in d:  # pilote choisi à la main dans le tableau
            pick = d.index(chosen[i])
            st["chosen"] = True
            if st["start"] is not None and any(a < st["end"] and st["start"] < b for a, b in busy[chosen[i]]):
                st["clash"] = True
            st["driver"] = chosen[i]
            st["clock_start"], st["clock_end"] = clock(cfg, st["start"]), clock(cfg, st["end"])
            st["game_start"], st["game_end"] = game_clock(cfg, st["start"]), game_clock(cfg, st["end"])
            k = pick + 1
            continue
        pick = None
        for j in range(len(d)):
            cand = d[(k + j) % len(d)]
            if st["start"] is None or not any(a < st["end"] and st["start"] < b for a, b in busy[cand]):
                pick = (k + j) % len(d)
                break
        if pick is None:
            pick = k % len(d)
            st["clash"] = True  # personne de libre : on garde l'ordre, et on le signale
        st["driver"] = d[pick]
        st["clock_start"], st["clock_end"] = clock(cfg, st["start"]), clock(cfg, st["end"])
        st["game_start"], st["game_end"] = game_clock(cfg, st["start"]), game_clock(cfg, st["end"])
        k = pick + 1
    return stints


RACES = DATA / "relais_courses.json"  # courses gardées (« 6h de Spa », « 4h de Monza »…) pour les préparer à l'avance


def _races() -> dict:
    try:
        d = json.loads(RACES.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def races() -> list[dict]:
    """Liste des courses gardées, les plus proches d'abord."""
    out = [
        {"key": k, "name": v.get("name") or k, "date": v.get("date", ""), "start": v.get("start", "")}
        for k, v in _races().items()
        if isinstance(v, dict)
    ]
    return sorted(out, key=lambda r: (r["date"] or "9999", r["name"].lower()))


def race_store(cfg: dict) -> str:
    cfg = clean(cfg)
    key = (cfg.get("name") or L("Course sans nom", "Untitled race")).strip()
    d = _races()
    d[key] = cfg
    try:
        RACES.parent.mkdir(parents=True, exist_ok=True)
        RACES.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    return key


def race_get(key: str) -> dict | None:
    v = _races().get(key)
    return clean(v) if isinstance(v, dict) else None


def race_drop(key: str) -> None:
    d = _races()
    if d.pop(key, None) is not None:
        try:
            RACES.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass


def save(cfg: dict) -> dict:
    cfg = clean(cfg)
    try:
        CFG.parent.mkdir(parents=True, exist_ok=True)
        CFG.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    return cfg


def _tank_key(snap) -> str:
    return f"{getattr(snap, 'track', '') or ''}|{getattr(snap, 'car', '') or ''}"


def tank_remember(snap, minutes: float) -> None:
    """Retient la durée d'un plein mesurée en roulant (par circuit + voiture, et la dernière)."""
    try:
        d = json.loads(TANKS.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    m = round(minutes)
    k = _tank_key(snap)
    if d.get(k) == m and d.get("_last") == m:
        return
    if k != "|":
        d[k] = m
    d["_last"] = m
    try:
        TANKS.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def tank_recall(snap=None) -> int | None:
    """Dernière durée d'un plein connue : pour ce circuit + cette voiture, sinon la dernière mesurée."""
    try:
        d = json.loads(TANKS.read_text(encoding="utf-8"))
    except Exception:
        return None
    v = d.get(_tank_key(snap)) if snap is not None else None
    return v or d.get("_last")


def tank_minutes(cfg: dict, live: float | None = None, snap=None) -> tuple[int | None, str]:
    """Durée d'un plein pour le planning : celle tapée à la main, sinon mesurée en roulant, sinon la dernière retenue."""
    if cfg.get("tank_min"):
        return cfg["tank_min"], "manuel"
    if live:
        return round(live), "live"
    r = tank_recall(snap)
    return (r, "memo") if r else (None, "")


RACE_DIR = DATA / "courses partagées"


def race_export(cfg: dict) -> dict:
    """« Envoyer la course à l'équipe » : un fichier .apexrace (Documents\\Apex Radio\\courses partagées), copié pour
    être collé dans Discord. Les coéquipiers le glissent dans leur page Relais : même course, rien à recopier."""
    c = clean(cfg)
    out = {"apexrace": 1, "cfg": {k: v for k, v in c.items() if k != "on"}}
    nm = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", c.get("name") or L("Course", "Race")).strip()[:50] or "Course"
    fn = f"{nm}{(' - ' + c['date']) if c.get('date') else ''}.apexrace"
    try:
        RACE_DIR.mkdir(parents=True, exist_ok=True)
        dst = RACE_DIR / fn
        dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as e:
        return {"ok": False, "error": e.__class__.__name__}
    from compare import reveal

    return {"ok": True, "clip": reveal(dst), "file": fn}


def race_import(x: dict) -> dict | None:
    """Course reçue d'un coéquipier : réglages vérifiés, activée pour la prochaine course et gardée dans « Mes courses »."""
    if not isinstance(x, dict) or x.get("apexrace") != 1 or not isinstance(x.get("cfg"), dict):
        return None
    cfg = clean({**x["cfg"], "on": True})
    if not cfg["drivers"]:
        return None
    race_store(cfg)
    return cfg


def names(cfg: dict) -> list[str]:
    return cfg["drivers"] or [L("Pilote 1", "Driver 1"), L("Pilote 2", "Driver 2")]


def tanks_of(cfg: dict, k: int) -> int:
    """Nombre de pleins du relais k (0 = premier) : celui réglé dans la frise, sinon le nombre habituel."""
    st = cfg.get("stint_tanks") or []
    return st[k] if 0 <= k < len(st) else cfg["tanks"]


def mins_of(cfg: dict, race_min: float | None = None) -> list[float] | None:
    """Durées (min) des relais réglés à la souris dans la frise, mises à l'échelle de la durée de course.
    None : relais tous pareils."""
    st = cfg.get("stint_mins") or []
    if len(st) < 2:
        return None
    race = race_min or cfg["race_min"]
    tot = sum(st)
    return [race * m / tot for m in st]


def share_left(cfg: dict, k: int, n: int) -> float:
    """Part du temps restant pour le relais k quand il reste les relais k à n-1 (relais de longueurs différentes)."""
    st = cfg.get("stint_mins") or []
    if cfg["mode"] != "temps" or len(st) != n or not 0 <= k < n:
        return 1 / max(1, n - k)
    return st[k] / max(1, sum(st[k:]))


def stint_min(cfg: dict, fuel_min: float | None = None) -> float | None:
    """Durée d'un relais en minutes : la durée visée, ou N pleins (si on connaît la durée d'un plein)."""
    if cfg["mode"] == "pleins":
        return cfg["tanks"] * fuel_min if fuel_min else None
    return cfg["stint_min"]


def count(cfg: dict, fuel_min: float | None = None) -> int:
    """Nombre de relais : la durée visée est un maximum souple (10 % de marge avant d'ajouter un relais)."""
    if cfg["mode"] == "temps" and mins_of(cfg):
        return len(cfg["stint_mins"])
    sm = stint_min(cfg, fuel_min)
    if not sm:
        return 0  # en pleins, sans durée de plein connue : on ne sait pas encore
    if cfg["mode"] == "pleins" and cfg.get("stint_tanks"):
        return len(_pleins(cfg, fuel_min))
    q = cfg["race_min"] / sm
    if abs(q - round(q)) < 0.05:
        return max(1, round(q))  # la course se découpe juste (24 h en relais de 45 min = 32 relais)
    return max(1, math.ceil(cfg["race_min"] / (sm * 1.1)))


def plan(cfg: dict, fuel_min: float | None = None) -> list[dict]:
    return _trains(cfg, _assign(cfg, _plan(cfg, fuel_min)))


def _trains(cfg: dict, stints: list[dict]) -> list[dict]:
    """Trains de pneus : « Q » (celui des qualifs) ou T1, T2… Choisis à la main dans le tableau, sinon automatiques :
    un nouveau train à chaque changement de pilote, et au plus « tyre_max » relais par train.
    Pas de plan de pneus si la case « pneus neufs » est décochée."""
    if not cfg.get("tyres", True):
        return stints
    chosen = cfg.get("stint_tyres") or []
    used = [int(x[1:]) for x in chosen if x.startswith("T")]
    nxt = 1
    prev, run = None, 0
    for i, st in enumerate(stints):
        lab = chosen[i] if i < len(chosen) and chosen[i] else None
        if lab:
            st["train_chosen"] = True
        elif prev is not None and st["driver"] == stints[i - 1]["driver"] and run < cfg.get("tyre_max", 3):
            lab = prev
        else:
            while nxt in used:
                nxt += 1
            lab = f"T{nxt}"
            used.append(nxt)
        run = run + 1 if lab == prev else 1
        st["train"] = lab
        prev = lab
    # « relais du train » : 1/3, 2/3, 3/3 (relais qui se suivent sur le même train)
    i = 0
    while i < len(stints):
        j = i
        while j + 1 < len(stints) and stints[j + 1]["train"] == stints[i]["train"]:
            j += 1
        for k in range(i, j + 1):
            stints[k]["train_k"], stints[k]["train_n"] = k - i + 1, j - i + 1
        i = j + 1
    return stints


def new_tyres(pl: list[dict], k: int) -> str | None:
    """Pneus à l'arrêt qui commence le relais k : « new » (train neuf), « Q » (train des qualifs), ou None (on garde)."""
    if not 0 < k < len(pl) or "train" not in pl[k]:
        return None
    if pl[k]["train"] == pl[k - 1].get("train"):
        return None
    if pl[k]["train"] == "Q" or any(p.get("train") == pl[k]["train"] for p in pl[: k - 1]):
        return "Q"  # train déjà utilisé (qualif, ou repris) : pneus usés, à choisir dans le menu des stands
    return "new"


def _pleins(cfg: dict, fuel_min: float) -> list[tuple[int, int, int]]:
    """Relais en pleins : (début, fin, nombre de pleins), le dernier finit la course."""
    race, out, t = cfg["race_min"], [], 0.0
    while not out or (race - t > 0.05 * tanks_of(cfg, len(out)) * fuel_min and len(out) < 60):
        k = tanks_of(cfg, len(out))
        out.append((round(t), round(min(race, t + k * fuel_min)), k))
        t += k * fuel_min
    return out


def _plan(cfg: dict, fuel_min: float | None = None) -> list[dict]:
    """Plan théorique : relais de même durée, pilotes à tour de rôle."""
    n, d = count(cfg, fuel_min), names(cfg)
    if not n:
        return [{"n": i + 1, "driver": d[i % len(d)], "start": None, "end": None} for i in range(max(len(d), 2))]
    if cfg["mode"] == "pleins":
        # relais de N pleins chacun (ou le nombre réglé dans la frise pour ce relais), le dernier finit la course
        return [
            {"n": i + 1, "driver": d[i % len(d)], "start": a, "end": b, "tanks": k} for i, (a, b, k) in enumerate(_pleins(cfg, fuel_min))
        ]
    durs = mins_of(cfg)
    if durs:
        out, t = [], 0.0
        for i, m in enumerate(durs):
            out.append({"n": i + 1, "driver": d[i % len(d)], "start": round(t), "end": round(t + m)})
            t += m
        return out
    dur = cfg["race_min"] / n
    return [{"n": i + 1, "driver": d[i % len(d)], "start": round(i * dur), "end": round((i + 1) * dur)} for i in range(n)]


def _min(sec: float) -> str:
    m = max(1, round(sec / 60))
    if m >= 60:
        h, r = divmod(m, 60)
        tail_fr = (f" {r}" if r >= 10 else f" et {r} minute{'s' if r > 1 else ''}") if r else ""
        tail_en = f" and {r} minute{'s' if r > 1 else ''}" if r else ""
        return L(f"{h} heure{'s' if h > 1 else ''}{tail_fr}", f"{h} hour{'s' if h > 1 else ''}{tail_en}")
    return L(f"{m} minute{'s' if m > 1 else ''}", f"{m} minute{'s' if m > 1 else ''}")


def _same(a: str, b: str) -> bool:
    """« Laurent » correspond à « L. Jeorgelin » ? On compare les mots (prénom ou nom)."""
    wa = {w.strip(".").lower() for w in a.split() if len(w.strip(".")) > 1}
    wb = {w.strip(".").lower() for w in b.split() if len(w.strip(".")) > 1}
    return bool(wa & wb)


class Relay:
    LAST = None  # lu par les questions (« qui roule après ? »)

    def __init__(self) -> None:
        self.cfg = load()
        self.key = None
        Relay.LAST = self
        self._reset()

    def reload(self, cfg: dict | None = None) -> dict:
        self.cfg = save(cfg) if cfg is not None else load()
        return self.cfg

    def _reset(self) -> None:
        self.n = count(self.cfg)
        self.done = 0  # relais terminés
        self.cur = 0  # index du pilote au volant dans la liste
        self.stint_start = None  # temps de séance au début du relais en cours (s)
        self.last_driver = None
        self.last_stops = None
        self.pending = False  # le prochain arrêt est un changement de pilote
        self.said = set()
        self.target = None  # durée visée du relais en cours (s)
        self.driven = 0.0
        self.remaining = None
        self.stops0 = 0
        self._tod0 = None  # (temps de séance, heure en jeu) au premier relevé : pour mesurer la vitesse du temps
        self.change_e = None  # temps de séance du dernier changement de relais compté (anti double compte)
        self.cur0 = None  # pilote du premier relais (base du tour de rôle)
        self._odd = None  # (pilote vu au volant, depuis quand) quand il ne colle pas au planning
        self.seen = set()  # pilotes du planning vus au volant dans le jeu pendant cette course

    def _finish(self) -> None:
        """Fin de l'endurance (damier) : le planning se désactive tout seul, pour ne pas compter à la course suivante.
        Les pilotes, réglages et courses gardées restent : il suffit de recocher « Activer » pour la prochaine."""
        print("  Relais : course terminée, planning des relais désactivé")
        self.cfg = save({**self.cfg, "on": False})
        self._reset()
        self.key = None

    # ------------------------------------------------------------------ en course
    def _tk(self) -> int:
        """Pleins du relais en cours."""
        return tanks_of(self.cfg, self.done)

    def _tanks(self, k: int | None = None) -> str:
        k = self._tk() if k is None else k
        return L(f"{k} plein{'s' if k > 1 else ''}", f"{k} tank{'s' if k > 1 else ''}")

    def _next_tyres(self) -> str | None:
        """Pneus prévus à l'arrêt qui commence le relais suivant (plan de trains de pneus)."""
        if not self.cfg["tyres"]:
            return None
        try:
            pl = plan(self.cfg, tank_minutes(self.cfg, self._fullmin)[0])
        except Exception:
            return "new"
        if len(pl) <= self.done + 1 or "train" not in pl[0]:
            return "new"
        return new_tyres(pl, self.done + 1)

    def _tyres(self) -> str:
        t = self._next_tyres()
        if t == "Q":
            return L(
                ", avec les pneus déjà utilisés (choisis-les dans le menu des stands)", ", on the used tyre set (pick it in the pit menu)"
            )
        return L(", avec 4 pneus neufs", ", with four new tyres") if t == "new" else ""

    def _sync_green(self, s, say) -> None:
        """Feu vert réel vu en jeu : les heures des relais se recalent dessus, même si les cases étaient mal remplies.
        Une seule phrase, et seulement si l'écart est grand (5 min ou plus)."""
        planned = _hm(self.cfg.get("green") or "")
        if planned is None or s.laps_done > 0:
            return  # Apex lancé en pleine course : on ne sait pas à quelle heure le départ a été donné
        now = time.localtime()
        real = now.tm_hour * 60 + now.tm_min  # c'est maintenant, le feu vert
        diff = (real - planned + 720) % 1440 - 720
        if abs(diff) < 5:
            return
        self.cfg["green_real"] = f"{real // 60:02d}:{real % 60:02d}"
        say(
            None,
            L(
                f"Départ réel à {real // 60}h{real % 60:02d}, je recale les relais.",
                f"Actual start at {real // 60:02d}:{real % 60:02d}, I'm adjusting the stints.",
            ),
        )

    def update(self, s, p, say) -> None:
        try:  # durée d'un plein, pour placer les relais dans le temps (indisponibilités)
            if p is not None and p.fuel_per_lap and p.avg_lap and getattr(s, "fuel_capacity", 0):
                self._fullmin = round(s.fuel_capacity / p.fuel_per_lap * p.avg_lap / 60)
        except Exception:
            pass
        eng = getattr(self, "eng", None)
        if eng is not None:
            eng.relay_tyres = False
        if self.cfg["on"] and s.session == "course" and s.done and self.stint_start is not None:
            self._finish()
        tm = getattr(s, "team", None)
        if self.cfg["on"] and not s.on_track and tm and tm.get("session") == "course":
            self._watch(tm)  # c'est un coéquipier qui roule : on compte ses relais aussi
            return
        if not self.cfg["on"] or s.session != "course" or not s.on_track or s.done:
            return
        key = (s.track, "course")
        if key != self.key:
            self.key = key
            self._reset()
        d = names(self.cfg)
        pleins = self.cfg["mode"] == "pleins"
        if self.stint_start is not None:
            self._game_time(s)
        if self.stint_start is None:
            if s.game_phase not in (5,) and s.laps_done == 0:
                return  # on attend le feu vert
            self.stint_start, self.last_stops, self.last_driver = s.elapsed, s.pit_stops, s.driver
            self.green_e = s.elapsed
            self.stops0 = s.pit_stops
            self._sync_green(s, say)
            self._match(s.driver)
            self.cur0 = self.cur
            if s.laps_done > 0 and s.pit_stops > 0:
                # Apex lancé (ou pilote monté) en pleine course : on part du relais qui colle aux arrêts déjà faits
                self._resync(s.driver, s.pit_stops, s.elapsed, lambda *a, **k: None, now=True)
            order = ", ".join(d[(self.cur + i) % len(d)] for i in range(len(d)))
            if pleins:
                if self.cfg.get("stint_tanks"):
                    say(
                        None,
                        L(
                            f"Plan de relais : {self._tanks()} pour ce premier relais, changement de pilote à l'arrêt{self._tyres()}. Ordre : {order}.",
                            f"Stint plan: {self._tanks()} for this first stint, driver change at the stop{self._tyres()}. Order: {order}.",
                        ),
                    )
                    return
                say(
                    None,
                    L(
                        f"Plan de relais : {self._tanks()} chacun, changement de pilote à l'arrêt{self._tyres()}. Ordre : {order}.",
                        f"Stint plan: {self._tanks()} each, driver change at the stop{self._tyres()}. Order: {order}.",
                    ),
                )
                return
            # durée réelle de la course donnée par le jeu : elle prime sur celle entrée dans la page
            if s.time_left is not None and s.time_left > 0 and not mins_of(self.cfg):
                real = (s.elapsed + s.time_left) / 60
                if abs(real - self.cfg["race_min"]) > 0.1 * self.cfg["race_min"]:
                    self.n = count({**self.cfg, "race_min": real})
            total = (s.elapsed + s.time_left) if s.time_left else self.cfg["race_min"] * 60
            if self.n == 1:
                say(
                    None,
                    L(
                        f"Course courte : un seul relais, {d[self.cur]} va jusqu'au bout.",
                        f"Short race: a single stint, {d[self.cur]} goes to the end.",
                    ),
                )
                return
            if mins_of(self.cfg):
                first = total * share_left(self.cfg, 0, self.n)
                say(
                    None,
                    L(
                        f"Plan de relais : {self.n} relais, le premier d'environ {_min(first)}. Ordre : {order}.",
                        f"Stint plan: {self.n} stints, the first one about {_min(first)}. Order: {order}.",
                    ),
                )
                return
            say(
                None,
                L(
                    f"Plan de relais : {self.n} relais d'environ {_min(total / self.n)}. Ordre : {order}.",
                    f"Stint plan: {self.n} stints of about {_min(total / self.n)}. Order: {order}.",
                ),
            )
            return

        # changement de pilote : le nom dans le jeu change, ou on vient de faire l'arrêt prévu pour ça
        renamed = bool(s.driver and self.last_driver and s.driver != self.last_driver)
        changed = renamed
        if s.pit_stops != self.last_stops:
            self.last_stops = s.pit_stops
            if self.pending:
                changed = True
        self.last_driver = s.driver or self.last_driver
        if changed and self.change_e is not None and s.elapsed - self.change_e < self.SETTLE:
            # 20/12 (6 h) : au changement de pilote, le jeu change le nom ET compte l'arrêt, à quelques secondes
            # d'écart (et bascule plusieurs fois entre ta voiture et celle de ton équipier) : « Relais 3 » puis « Relais 4 »
            if renamed:
                self._match(s.driver)
            changed = False
        if changed:
            self._next_stint(s, d, say, renamed)
        elif not s.in_pits:
            self._resync(s.driver, s.pit_stops, s.elapsed, say)

        self.remaining = s.time_left if s.time_left is not None else max(0.0, self.cfg["race_min"] * 60 - s.elapsed)
        self.driven = max(0.0, s.elapsed - self.stint_start)
        avg = p.avg_lap or s.last_lap or s.best_lap
        full = None
        if avg and p.fuel_per_lap and s.fuel_capacity:
            full = s.fuel_capacity / p.fuel_per_lap * avg  # durée d'un plein complet (s)
        nxt = self._nxt(d)

        if pleins:
            # relais = N pleins : le changement se fait au N-ième arrêt du relais (s'il reste des arrêts)
            self.target = self._tk() * full if full else None
            done_stops = s.pit_stops - self.stops0
            self.pending = bool(p.ready and p.stops_needed and done_stops + 1 >= self._tk())
            self.eng_plan_last_stop = bool(p.ready and not p.stops_needed)
            if eng is not None:
                eng.relay_tyres = self.pending and self._next_tyres() == "new"
            if self.pending and not s.in_pits and p.laps_until_box is not None and p.laps_until_box <= 3 and "ann" not in self.said:
                self.said.add("ann")
                n = p.laps_until_box + 1
                say(
                    None,
                    (
                        L(
                            f"Changement de pilote à l'arrêt, dans {n} tour{'s' if n > 1 else ''} : {nxt} prend le volant{self._tyres()}.",
                            f"Driver change at the stop, in {n} lap{'s' if n > 1 else ''}: {nxt} takes over{self._tyres()}.",
                        )
                        if nxt != d[self.cur]
                        else L(
                            f"Fin du relais à l'arrêt, dans {n} tour{'s' if n > 1 else ''} : tu repars pour un relais{self._tyres()}.",
                            f"End of stint at the stop, in {n} lap{'s' if n > 1 else ''}: you go again for another stint{self._tyres()}.",
                        )
                    ),
                )
            return

        if mins_of(self.cfg):
            self.n = len(self.cfg["stint_mins"])  # la frise a pu être retouchée pendant la course
        left_stints = max(1, self.n - self.done)
        # le temps qui reste est partagé entre les relais restants (celui en cours compris), selon leurs longueurs prévues
        self.target = (self.driven + self.remaining) * share_left(self.cfg, self.done, self.n)
        if left_stints <= 1 or s.in_pits or not avg:
            self.pending = False
            return
        at_box = self.driven + (p.laps_until_box + 1 - s.lap_frac) * avg if p.laps_until_box is not None else None
        # le prochain plein arrive bien après la fin visée du relais (relais plus courts qu'un plein) :
        # on ne l'attend pas, le changement se fait à l'heure (on en profite pour remettre de l'essence)
        if p.ready and p.stops_needed and at_box is not None and full and at_box <= self.target * 1.15:
            # s'arrêter à ce plein ou au suivant : le plus proche de la durée visée
            self.pending = abs(at_box - self.target) <= abs(at_box + full - self.target)
            if eng is not None:
                eng.relay_tyres = self.pending and self._next_tyres() == "new"
            if self.pending and p.laps_until_box <= 3 and "ann" not in self.said:
                self.said.add("ann")
                n = p.laps_until_box + 1
                say(
                    None,
                    (
                        L(
                            f"Changement de pilote à l'arrêt, dans {n} tour{'s' if n > 1 else ''} : {nxt} prend le volant{self._tyres()}.",
                            f"Driver change at the stop, in {n} lap{'s' if n > 1 else ''}: {nxt} takes over{self._tyres()}.",
                        )
                        if nxt != d[self.cur]
                        else L(
                            f"Fin du relais à l'arrêt, dans {n} tour{'s' if n > 1 else ''} : tu repars pour un relais{self._tyres()}.",
                            f"End of stint at the stop, in {n} lap{'s' if n > 1 else ''}: you go again for another stint{self._tyres()}.",
                        )
                    ),
                )
            return
        # pas d'arrêt essence au bon moment : fin du relais à l'heure
        left = self.target - self.driven
        if left <= 5 * avg and "ann" not in self.said:
            self.said.add("ann")
            n = max(1, round(left / avg))
            say(
                None,
                (
                    L(
                        f"Fin de relais dans {n} tour{'s' if n > 1 else ''}, changement pour {nxt}.",
                        f"End of stint in {n} lap{'s' if n > 1 else ''}, change for {nxt}.",
                    )
                    if nxt != d[self.cur]
                    else L(
                        f"Fin de relais dans {n} tour{'s' if n > 1 else ''}, tu enchaînes un autre relais.",
                        f"End of stint in {n} lap{'s' if n > 1 else ''}, you go straight into another one.",
                    )
                ),
            )
        if left <= 1.2 * avg:
            self.pending = True
            if eng is not None:
                eng.relay_tyres = self._next_tyres() == "new"
            if "box" not in self.said:
                self.said.add("box")
                say(
                    None,
                    (
                        L(
                            f"Box ce tour : changement de pilote, {nxt} prend le volant{self._tyres()}.",
                            f"Box this lap: driver change, {nxt} takes over{self._tyres()}.",
                        )
                        if nxt != d[self.cur]
                        else L(
                            f"Box ce tour, fin du relais{self._tyres()}.",
                            f"Box this lap, end of stint{self._tyres()}.",
                        )
                    ),
                    urgent=True,
                )

    def _game_time(self, s) -> None:
        """Heure dans le jeu (LMU) : on mesure la vitesse du temps en course (x1, x2, x4…) et on en déduit l'heure en jeu
        au feu vert. La frise affiche alors les heures en jeu de chaque relais (jour / nuit) en plus des vraies heures."""
        tod = getattr(s, "tod", None)
        if tod is None:
            return
        if self._tod0 is None:
            self._tod0 = (s.elapsed, tod)
            return
        e0, t0 = self._tod0
        de = s.elapsed - e0
        if de < 300:
            return  # on attend 5 minutes pour une mesure fiable
        scale = ((tod - t0) % 86400) / de
        if scale < 0.5:
            return
        k = max(1, min(60, round(scale)))
        self.cfg["time_scale_real"] = k
        g = (tod - (s.elapsed - self.green_e) * k) % 86400  # heure en jeu au feu vert
        m = int(g // 60)
        self.cfg["game_start_real"] = f"{m // 60:02d}:{m % 60:02d}"

    green_e = 0.0

    def _match(self, driver: str) -> bool:
        for i, name in enumerate(self.cfg["drivers"]):
            if driver and _same(name, driver):
                self.cur = i
                return True
        return False

    SETTLE = 120.0  # s après un changement de relais compté : les signaux du même arrêt ne recomptent pas
    ODD_FOR = 20.0  # s qu'un pilote qui ne colle pas au planning doit rester au volant avant qu'on se recale

    def _watch(self, tm: dict) -> None:
        """Mode équipier : la voiture d'équipe roule avec un coéquipier au volant. On compte quand même ses relais
        (changement de nom, arrêts), sans rien dire : le mode équipier annonce déjà. 20/12 (6 h) : sans ça, l'Apex de
        chacun ratait les relais de l'autre et toutes les annonces de pilote étaient décalées."""
        el = tm.get("elapsed")
        if el is None:
            return
        key = (tm.get("track"), "course")
        if key != self.key:
            self.key = key
            self._reset()
        drv, stops = tm.get("driver") or "", int(tm.get("stops") or 0)
        quiet = lambda *a, **k: None  # noqa: E731
        if self.stint_start is None:
            if tm.get("phase") != 5 and not tm.get("laps"):
                return  # on attend le feu vert
            self.stint_start, self.green_e, self.last_stops, self.last_driver, self.stops0 = el, el, stops, drv, stops
            self._match(drv)
            self.cur0 = self.cur
            if stops:
                self._resync(drv, stops, el, quiet, now=True)
            return
        if tm.get("time_left") is not None:
            self.remaining = tm["time_left"]
        self.driven = max(0.0, el - self.stint_start)
        renamed = bool(drv and self.last_driver and drv != self.last_driver)
        changed = renamed
        if stops != self.last_stops:
            self.last_stops = stops
            if self.cfg["mode"] == "pleins" and stops - self.stops0 >= self._tk():
                changed = True  # même pilote qui repart pour un relais : le bon nombre de pleins est fait
        self.last_driver = drv or self.last_driver
        if changed and self.change_e is not None and el - self.change_e < self.SETTLE:
            if renamed:
                self._match(drv)
            changed = False
        snap = NS(elapsed=el, pit_stops=stops, driver=drv, time_left=tm.get("time_left"))
        if changed:
            self._next_stint(snap, names(self.cfg), quiet, renamed)
        elif not tm.get("pits"):
            self._resync(drv, stops, el, quiet)

    def _expected(self, k: int) -> int:
        """Pilote prévu pour le relais k : choisi dans la frise, sinon tour de rôle depuis le premier relais."""
        n = len(names(self.cfg))
        cur = self.cur0 if self.cur0 is not None else 0
        for i in range(k + 1):
            pl = self._planned(i)
            cur = pl if pl is not None else (cur if i == 0 else (cur + 1) % n)
        return cur

    def _by_stops(self, stops: int) -> int | None:
        """Relais où on devrait être d'après le nombre d'arrêts (mode « pleins » seulement)."""
        if self.cfg["mode"] != "pleins":
            return None
        k, acc = 0, 0
        while k < 60 and acc + tanks_of(self.cfg, k) <= stops:
            acc += tanks_of(self.cfg, k)
            k += 1
        return k

    def _resync(self, driver: str, stops: int, el: float, say, now: bool = False) -> None:
        """Le pilote au volant ne colle pas au planning (un relais raté, ou compté en trop) : on se recale sur le relais
        prévu pour lui le plus proche, plutôt que de continuer à annoncer les mauvais pilotes jusqu'à la fin."""
        j = next((i for i, x in enumerate(self.cfg["drivers"]) if driver and _same(x, driver)), None)
        if j is not None:
            self.seen.add(j)
        if j is None or (j == self.cur and not now) or (len(self.seen) < 2 and not now):
            # un seul nom vu depuis le départ (course hors ligne, nom du jeu jamais changé) : on suit le planning
            self._odd = None
            return
        if not now:
            if self._odd is None or self._odd[0] != driver:
                self._odd = (driver, el)
                return
            if el - self._odd[1] < self.ODD_FOR:
                return
        self._odd = None
        est = self._by_stops(stops)
        est = self.done if est is None else est
        cands = [k for k in range(max(0, self.done - 2), max(self.n, self.done) + 4) if self._expected(k) == j]
        if cands:
            k = min(cands, key=lambda k: (abs(k - est), -k))
        else:
            k = self.done
        moved = k != self.done
        if not moved and j == self.cur:
            return
        self.done, self.cur = k, j
        self.stops0, self.said = stops, set()
        print(f"  Relais : recalé sur le relais {k + 1}, {driver} au volant")
        d = names(self.cfg)
        say(
            None,
            L(f"Je recale le planning : relais {k + 1}, {d[j]} au volant.", f"Plan adjusted: stint {k + 1}, {d[j]} driving.")
            if moved
            else L(f"Je recale le planning : c'est {d[j]} au volant.", f"Plan adjusted: {d[j]} is driving."),
        )

    def _next_stint(self, s, d, say, renamed: bool = False) -> None:
        old_target = self.target
        self.done += 1
        try:  # trophée « Relayeur »
            import trophees

            trophees.count("relais")
        except Exception:
            pass
        self.change_e = s.elapsed
        prev = self.cur
        # le nom dans le jeu donne le nouveau pilote ; sinon (nom inchangé, ou inconnu) on suit l'ordre prévu
        if not (renamed and self._match(s.driver)) or self.cur == prev:
            k = self._planned(self.done)
            self.cur = k if k is not None else (prev + 1) % len(d)
        self.stint_start, self.pending, self.said = s.elapsed, False, set()
        self.stops0 = s.pit_stops
        if self.cfg["mode"] == "pleins":
            say(
                None,
                L(
                    f"Relais {self.done + 1} : {d[self.cur]} au volant, pour {self._tanks()}.",
                    f"Stint {self.done + 1}: {d[self.cur]} driving, for {self._tanks()}.",
                ),
            )
            return
        remaining = s.time_left if s.time_left is not None else max(0.0, self.cfg["race_min"] * 60 - s.elapsed)
        self.target = remaining * share_left(self.cfg, self.done, self.n)
        msg = L(
            f"Relais {self.done + 1} sur {self.n} : {d[self.cur]} au volant, pour environ {_min(self.target)}.",
            f"Stint {self.done + 1} of {self.n}: {d[self.cur]} driving, for about {_min(self.target)}.",
        )
        if old_target and abs(self.target - old_target) > 5 * 60:
            msg += L(" Le plan est recalculé.", " The plan has been recalculated.")
        say(None, msg)

    _fullmin = None

    def _planned(self, k: int) -> int | None:
        """Pilote prévu pour le relais k (0 = premier) quand le plan n'est pas un simple tour de rôle :
        indisponibilités, ou pilotes choisis à la main pour chaque relais."""
        chosen = self.cfg.get("stint_drivers") or []
        if k < len(chosen) and chosen[k] in self.cfg["drivers"]:
            return self.cfg["drivers"].index(chosen[k])
        if not self.cfg.get("unavail") or not self.cfg.get("start"):
            return None
        p = plan(self.cfg, tank_minutes(self.cfg, self._fullmin)[0])
        d = names(self.cfg)
        if k < len(p) and p[k].get("start") is not None and p[k]["driver"] in d:
            return d.index(p[k]["driver"])
        return None

    def _nxt(self, d: list[str]) -> str:
        k = self._planned(self.done + 1)
        return d[k] if k is not None else d[(self.cur + 1) % len(d)]

    # ------------------------------------------------------------------ questions / page
    def answer(self) -> str:
        if not self.cfg["on"]:
            return L(
                "Le planning de relais n'est pas activé. Ça se règle dans la page RELAIS du tableau de bord.",
                "The stint planner is off. You can set it up on the STINTS page of the dashboard.",
            )
        d = names(self.cfg)
        nxt = self._nxt(d)
        order = ", ".join(d[(self.cur + i) % len(d)] for i in range(len(d)))
        if self.stint_start is None:
            if self.cfg["mode"] == "pleins":
                if self.cfg.get("stint_tanks"):
                    return L(
                        f"Premier relais de {self._tanks()}, puis les longueurs prévues dans la frise. Ordre : {order}.",
                        f"First stint of {self._tanks()}, then the lengths set in the timeline. Order: {order}.",
                    )
                return L(f"Relais de {self._tanks()} chacun. Ordre : {order}.", f"Stints of {self._tanks()} each. Order: {order}.")
            p = plan(self.cfg)
            if mins_of(self.cfg):
                return L(
                    f"{len(p)} relais prévus, de longueurs différentes. Ordre : {order}.",
                    f"{len(p)} stints planned, of different lengths. Order: {order}.",
                )
            return L(
                f"{len(p)} relais prévus, d'environ {_min(self.cfg['race_min'] * 60 / len(p))}. Ordre : {order}.",
                f"{len(p)} stints planned, about {_min(self.cfg['race_min'] * 60 / len(p))} each. Order: {order}.",
            )
        if self.cfg["mode"] == "pleins":
            if not self.pending and self.eng_plan_last_stop:
                return L(
                    f"Plus de changement de pilote prévu, {d[self.cur]} va jusqu'au bout.",
                    f"No more driver changes planned, {d[self.cur]} goes to the end.",
                )
            k = self._tk() - (self.last_stops - self.stops0 if self.last_stops is not None else 0)
            when = L("au prochain arrêt", "at the next stop") if k <= 1 else L(f"dans {k} arrêts", f"in {k} stops")
            return L(
                f"Relais {self.done + 1}, {d[self.cur]} au volant. Changement {when}, ensuite c'est {nxt}.",
                f"Stint {self.done + 1}, {d[self.cur]} driving. Change {when}, then it's {nxt}.",
            )
        if self.n - self.done <= 1:
            return L(f"C'est le dernier relais, {d[self.cur]} va jusqu'au bout.", f"Last stint, {d[self.cur]} goes to the end.")
        left = max(0.0, (self.target or 0) - self.driven)
        return L(
            f"Relais {self.done + 1} sur {self.n}. Encore environ {_min(left)} pour {d[self.cur]}, ensuite c'est {nxt}.",
            f"Stint {self.done + 1} of {self.n}. About {_min(left)} more for {d[self.cur]}, then it's {nxt}.",
        )

    eng_plan_last_stop = False

    def ui(self, p=None) -> dict | None:
        """Résumé pour le tableau de bord et la vue téléphone : « Relais 2 · Fred → Laurent au prochain arrêt »."""
        if not self.cfg["on"] or self.stint_start is None:
            return None
        d = names(self.cfg)
        nxt = self._nxt(d)
        if self.cfg["mode"] == "pleins":
            if self.eng_plan_last_stop and not self.pending:
                when = L("jusqu'au bout", "to the end")
                nxt = None
            else:
                k = self._tk() - ((self.last_stops or 0) - self.stops0)
                when = L("au prochain arrêt", "at the next stop") if k <= 1 else L(f"dans {k} arrêts", f"in {k} stops")
        else:
            if self.n - self.done <= 1:
                when, nxt = L("jusqu'au bout", "to the end"), None
            else:
                when = L(
                    f"dans {max(0, round(((self.target or 0) - self.driven) / 60))} min",
                    f"in {max(0, round(((self.target or 0) - self.driven) / 60))} min",
                )
        of = f" / {self.n}" if self.cfg["mode"] == "temps" else ""
        return {"stint": f"{self.done + 1}{of}", "driver": d[self.cur], "next": nxt, "when": when, "soon": self.pending}

    def info(self, p=None, snap=None) -> dict:
        full_min = None
        if p is not None and snap is not None and p.fuel_per_lap and p.avg_lap and getattr(snap, "fuel_capacity", 0):
            full_min = round(snap.fuel_capacity / p.fuel_per_lap * p.avg_lap / 60)
            if full_min >= 5:
                tank_remember(snap, full_min)
        full_min, src = tank_minutes(self.cfg, full_min, snap)
        live = None
        if self.stint_start is not None:
            d = names(self.cfg)
            live = {
                "stint": self.done + 1,
                "of": self.n if self.cfg["mode"] == "temps" else None,
                "driver": d[self.cur],
                "next": self._nxt(d),
                "driven_min": round(self.driven / 60),
                "target_min": round(self.target / 60) if self.target else None,
                "remaining_min": round((self.remaining or 0) / 60),
                "pending": self.pending,
            }
        pl = plan(self.cfg, full_min)
        try:
            import share

            hook = bool(share.webhook())
        except Exception:
            hook = False
        return {
            "cfg": self.cfg,
            "plan": pl,
            "fuel_stint_min": full_min,
            "fuel_src": src,
            "live": live,
            "share": share_text(self.cfg, pl),
            "busy": {x: windows(self.cfg, x) for x in names(self.cfg)},
            "webhook": hook,
            "races": races(),
        }


def share_text(cfg: dict, pl: list[dict]) -> str:
    """Le planning, prêt à coller dans le salon Discord de l'équipe."""
    head = "🏁 " + (cfg.get("name") or L("Planning des relais", "Stint plan"))
    if cfg.get("date"):
        y, m, dd = cfg["date"].split("-")
        head += f" · {dd}/{m}/{y}"
    if cfg.get("start"):
        head += L(f" · départ {cfg['start']}", f" · start {cfg['start']}")
    h, mn = divmod(cfg["race_min"], 60)
    head += f" · {h}h{mn:02d}" if mn else f" · {h}h"
    lines = [head]
    for st in pl:
        if st.get("start") is None:
            lines.append(f"{st['n']}. {st['driver']}")
            continue
        when = (
            f"{st['clock_start']} → {st['clock_end']}"
            if st.get("clock_start")
            else f"{st['start'] // 60}h{st['start'] % 60:02d} → {st['end'] // 60}h{st['end'] % 60:02d}"
        )
        game = ""
        if st.get("game_start"):
            night = lambda v: int(v[:2]) >= 20 or int(v[:2]) < 6  # noqa: E731
            game = f" · {'🌙' if night(st['game_start']) else '☀️'} {st['game_start']} → {st['game_end']}"
        tr = f" · 🛞 {st['train']} {st['train_k']}/{st['train_n']}" if st.get("train") else ""
        lines.append(f"{st['n']}. {st['driver']} · {when}{game}{tr}" + (" ⚠️" if st.get("clash") else ""))
    if any(st.get("clash") for st in pl):
        lines.append(L("⚠️ personne n'est libre sur ce relais", "⚠️ nobody is free for this stint"))
    lines.append("· Apex Radio")
    return "\n".join(lines)


# ---------------------------------------------------------------------- page RELAIS
PW_CSS = """<style>
.tot{border:1px solid var(--c);border-left:4px solid var(--c);border-radius:10px;padding:8px 14px;background:rgba(255,255,255,.03);display:flex;flex-direction:column;min-width:120px}
.tot b{color:var(--c);font-size:15px} .tot span{font-family:"JetBrains Mono",monospace;font-size:14px;margin-top:2px}
select.pick,select.tpick{background:transparent;color:inherit;border:1px solid rgba(255,255,255,.15);border-radius:6px;padding:2px 4px}
select.pick option,select.tpick option{background:#0b0f16;color:#e8f6ff}
details#prep>summary{cursor:pointer;font-family:"Chakra Petch",sans-serif;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:rgb(0,229,255)}
details#prep[open]>summary{margin-bottom:8px}
#pw{--c:61,255,162}
#pw .top{display:flex;align-items:center;gap:18px;flex-wrap:wrap;margin-bottom:12px}
#pw .ttl{font-family:Orbitron,sans-serif;font-weight:900;letter-spacing:.14em;color:rgb(61,255,162);text-shadow:0 0 10px rgba(61,255,162,.5)}
#pw .live{display:inline-flex;align-items:center;gap:6px;font-size:12px;letter-spacing:.14em;color:#FF2E88}
#pw .live[hidden]{display:none}
#pw .live i{width:8px;height:8px;border-radius:50%;background:#FF2E88;box-shadow:0 0 8px #FF2E88;animation:pwb 1.2s infinite}
@keyframes pwb{50%{opacity:.25}}
#pw .pos{margin-left:auto;display:flex;gap:18px;align-items:baseline;font-family:"JetBrains Mono",monospace}
#pw .pos b{font-size:30px;color:#fff} #pw .pos span{color:var(--muted);font-size:13px}
#pw .grid{display:grid;grid-template-columns:1.5fr 1fr 1fr;gap:12px}
#pw .box{background:rgba(6,9,14,.6);border:1px solid #1E2A38;border-radius:14px;padding:14px 16px;position:relative;overflow:hidden;min-width:0}
#pw .box.pwd::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--dc);box-shadow:0 0 14px var(--dc)}
#pw .who{display:flex;align-items:center;gap:12px}
#pw .av{width:46px;height:46px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-family:Orbitron,sans-serif;font-weight:900;
  font-size:18px;color:#06070B;background:var(--dc);box-shadow:0 0 16px var(--dc);flex:none}
#pw .nm{font-size:20px;font-weight:700} #pw .lbl{font-size:11px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}
#pw .badge{font-size:11px;letter-spacing:.12em;font-weight:700;padding:3px 9px;border-radius:999px;margin-left:auto;white-space:nowrap}
#pw .badge.run{background:rgba(61,255,162,.15);color:#3DFFA2;border:1px solid rgba(61,255,162,.5)}
#pw .badge.pit{background:rgba(255,181,71,.15);color:#FFB547;border:1px solid rgba(255,181,71,.5)}
#pw .bar{height:8px;border-radius:999px;background:#141c27;margin:14px 0 6px;overflow:hidden}
#pw .bar i{display:block;height:100%;background:linear-gradient(90deg,var(--dc),#fff);border-radius:999px;box-shadow:0 0 10px var(--dc)}
#pw .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}
#pw .stats div b{display:block;font-family:"JetBrains Mono",monospace;font-size:16px;color:#fff}
#pw .eta{font-family:"JetBrains Mono",monospace;font-size:26px;color:#fff;margin-top:10px}
#pw .gap{display:flex;justify-content:space-between;align-items:baseline;padding:8px 0;border-bottom:1px solid #18212D}
#pw .gap:last-child{border-bottom:0} #pw .gap b{font-family:"JetBrains Mono",monospace;font-size:18px}
#pw .wait{color:var(--muted);padding:6px 0}
#pw .grid2{display:grid;grid-template-columns:1.5fr 1fr 1fr;gap:12px;margin-top:12px}
#pw svg{border:0!important;background:none!important;box-shadow:none!important;padding:0!important}
#pw #pwmap{width:100%;height:230px;display:block}
#pw #pwlaps{width:100%;height:150px;display:block}
#pw .wx{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
#pw .wx b{display:block;font-family:"JetBrains Mono",monospace;font-size:20px;color:#fff}
#pw .carname{font-size:16px;font-weight:600;margin-top:6px}
@media(max-width:900px){#pw .grid,#pw .grid2{grid-template-columns:1fr}#pw .stats{grid-template-columns:repeat(2,1fr)}}
</style>"""

PW_HTML = """<div class="card" id="pw"><div class="top"><span class="ttl" id="pwt">PIT WALL</span><span class="live" id="pwlive" hidden><i></i>LIVE</span>
<div class="pos" id="pwpos"></div></div><div id="pwbody"></div></div>"""

PW_JS = r"""
const DCOL = ["0,229,255", "255,46,136", "255,210,63", "61,255,162"];
const fmtL = t => { if (!t) return "–"; const m = Math.floor(t / 60), s = t - m * 60; return `${m}:${s.toFixed(3).padStart(6, "0")}`; };
const esc2 = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function dIdx(d, name) {
  const ds = d.cfg.drivers || [], f = x => String(x || "").toLowerCase().split(/[^a-z0-9à-ÿ]+/).filter(w => w.length > 1);
  const w = f(name); const k = ds.findIndex(x => f(x).some(y => w.includes(y)));
  return k < 0 ? 0 : k;
}
function clockAt(d, min) {
  const st = (d.cfg.green || d.cfg.start || "").split(":"); if (st.length < 2) return null;
  const t = (+st[0]) * 60 + (+st[1]) + Math.round(min); return String(Math.floor(t / 60) % 24).padStart(2, "0") + ":" + String(t % 60).padStart(2, "0");
}
function drawPit(d) {
  $("pwt").textContent = T.pw;
  const tm = d.team, lv = d.live;
  $("pwlive").hidden = !tm;
  if (!tm) { $("pwpos").innerHTML = ""; $("pwbody").innerHTML = `<div class="wait">${T.pw_wait}</div>`; return; }
  const left = tm.time_left != null ? tm.time_left / 60 : null;
  const hmS = m => m == null ? "–" : (m >= 60 ? Math.floor(m / 60) + "h" + String(Math.round(m % 60)).padStart(2, "0") : Math.round(m) + " min");
  $("pwpos").innerHTML = `<span>P</span><b>${tm.place || "–"}</b><span>P${tm.cpos || "–"} ${T.pw_cls} ${esc2(tm.class || "")}</span>` +
    `<span>${T.pw_left}</span><b>${hmS(left)}</b>`;
  const name = (lv && lv.driver) || tm.driver || "?";
  const k = dIdx(d, name), col = DCOL[k % 4];
  const nxt = lv ? lv.next : null, kn = nxt ? dIdx(d, nxt) : 0;
  const drv = lv ? lv.driven_min : null;
  const tgt = lv && lv.target_min ? lv.target_min : (d.cfg.mode === "pleins" && d.fuel_stint_min ? d.cfg.tanks * d.fuel_stint_min : (d.cfg.mode === "temps" ? d.cfg.stint_min : null));
  const pct = drv != null && tgt ? Math.min(100, drv / tgt * 100) : null;
  const eta = drv != null && tgt ? Math.max(0, tgt - drv) : null;
  const now = left != null ? d.cfg.race_min - left : null;
  const at = eta != null && now != null ? clockAt(d, now + eta) : null;
  const stats = [[T.pw_laps, tm.laps ?? "–"], [T.pw_stops, tm.stops ?? "–"], [T.pw_last, fmtL(tm.last)], [T.pw_best, fmtL(tm.best)]];
  if (tm.me && tm.fuel != null) stats[1] = [tm.energy != null ? T.pw_nrg : T.pw_fuel, tm.energy != null ? tm.energy + " %" : tm.fuel + " L"];
  const gap = (lab, o) => `<div class="gap"><span class="lbl">${lab}</span><span>${o ? esc2(o.name || "") : "–"}</span><b>${o && o.gap != null ? (lab === T.pw_ahead ? "−" : "+") + o.gap.toFixed(1) + " s" : ""}</b></div>`;
  $("pwbody").innerHTML = `<div class="grid">
   <div class="box pwd" style="--dc:rgb(${col})"><div class="who"><div class="av">${esc2(name).slice(0, 1).toUpperCase()}</div>
     <div><div class="lbl">${T.pw_drv}${lv ? " · " + T.pw_stint + " " + lv.stint + (lv.of ? "/" + lv.of : "") : ""}</div><div class="nm">${esc2(name)}${tm.me ? " (" + T.pw_you + ")" : ""}</div></div>
     <span class="badge ${tm.pits ? "pit" : "run"}">${tm.pits ? T.pw_pits : "● " + T.pw_drv}</span></div>
     ${pct != null ? `<div class="bar"><i style="width:${pct}%"></i></div><div class="lbl">${T.pw_since} ${drv} / ${tgt} min</div>` : ""}
     <div class="stats">${stats.map(s => `<div><span class="lbl">${s[0]}</span><b>${s[1]}</b></div>`).join("")}</div>
     ${tm.penalties ? `<div class="lbl" style="color:#FF2E88;margin-top:8px">⚠ ${tm.penalties} ${T.pw_pen}</div>` : ""}</div>
   <div class="box pwd" style="--dc:rgb(${DCOL[kn % 4]})"><div class="lbl">${T.pw_next}</div>
     <div class="who" style="margin-top:8px"><div class="av">${esc2(nxt || "?").slice(0, 1).toUpperCase()}</div><div class="nm">${esc2(nxt || "–")}</div></div>
     <div class="eta">${eta != null ? T.pw_in + " ~" + hmS(eta) : "–"}</div><div class="lbl">${at ? T.pw_at + " " + at : ""}</div></div>
   <div class="box">${gap(T.pw_ahead, tm.ahead)}${gap(T.pw_behind, tm.behind)}</div></div>
  <div class="grid2">
   <div class="box"><div class="lbl">${T.pw_map}${tm.track ? " · " + esc2(tm.track) : ""}</div><svg id="pwmap" viewBox="0 0 100 60"></svg></div>
   <div class="box"><div class="lbl">${T.pw_laps2}</div><svg id="pwlaps" viewBox="0 0 300 150" preserveAspectRatio="none"></svg></div>
   <div class="box"><div class="lbl">${T.pw_car}</div><div class="carname">${esc2(tm.car || "–")}</div>
     <div class="lbl" style="margin-top:14px">${T.pw_wx}</div>${wxHtml(tm.weather)}</div></div>`;
  pwMap(tm); pwLaps(tm, d);
}
function wxHtml(w) {
  if (!w) return "";
  const rain = w.rain > 5 ? "🌧️ " + w.rain + " %" : "☀️ " + T.pw_dry;
  return `<div class="wx"><div><span class="lbl">${T.pw_air}</span><b>${w.air}°</b></div><div><span class="lbl">${T.pw_trk}</span><b>${w.track}°</b></div>` +
    `<div><span class="lbl">${T.pw_rain}</span><b style="font-size:16px">${rain}</b></div><div><span class="lbl">${T.pw_wet}</span><b style="font-size:16px">${w.wet} %</b></div></div>`;
}
let PWPTS = null, PWVER = null, PWBOX = null;
function pwMap(tm) {
  if (tm.map_version !== PWVER) {
    PWVER = tm.map_version;
    fetch("/api/map").then(r => r.json()).then(j => { PWPTS = (j.points || []).filter(Boolean); PWBOX = null; pwMap(tm); });
  }
  const el = $("pwmap"); if (!el) return;
  if (!PWPTS || PWPTS.length < 30) { el.innerHTML = `<text x="50" y="30" fill="#55657a" font-size="4" text-anchor="middle">${T.pw_nomap}</text>`; return; }
  if (!PWBOX) {
    const xs = PWPTS.map(p => p[0]), zs = PWPTS.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs);
    const k = Math.min(94 / (x1 - x0), 54 / (z1 - z0));
    PWBOX = { x0, z1, k, ox: (100 - (x1 - x0) * k) / 2, oz: (60 - (z1 - z0) * k) / 2 };
  }
  const P = (x, z) => [PWBOX.ox + (x - PWBOX.x0) * PWBOX.k, PWBOX.oz + (PWBOX.z1 - z) * PWBOX.k];
  const d = PWPTS.map((p, i) => { const [x, y] = P(p[0], p[1]); return (i ? "L" : "M") + x.toFixed(2) + "," + y.toFixed(2); }).join("") + "Z";
  const col = { team: "#3DFFA2", ahead: "#FF2E88", behind: "#FFB547" };
  const cars = (tm.cars || []).filter(c => !c.pits || c.r === "team").sort((a, b) => (a.r ? 1 : 0) - (b.r ? 1 : 0)).map(c => {
    const [x, y] = P(c.x, c.z);
    return c.r ? `<circle cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="${c.r === "team" ? 2.2 : 1.6}" fill="${col[c.r]}" stroke="#06070B" stroke-width=".4" style="filter:drop-shadow(0 0 1.5px ${col[c.r]})"/>`
               : `<circle cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r=".9" fill="#5B6B80"/>`;
  }).join("");
  el.innerHTML = `<path d="${d}" stroke="#141c27" stroke-width="4" fill="none" stroke-linejoin="round"/><path d="${d}" stroke="#2a3646" stroke-width="2.2" fill="none" stroke-linejoin="round"/>` + cars;
}
function pwLaps(tm, d) {
  const el = $("pwlaps"); if (!el) return;
  const h = (tm.history || []).filter(x => x.t > 0);
  if (h.length < 2) { el.innerHTML = `<text x="150" y="75" fill="#55657a" font-size="12" text-anchor="middle">${T.pw_nolap}</text>`; return; }
  const ok = h.filter(x => !x.pit), ts = (ok.length ? ok : h).map(x => x.t).sort((a, b) => a - b);
  const best = ts[0], cap = ts[Math.floor(ts.length * 0.8)] * 1.03;          // les tours aux stands ne cassent pas l'échelle
  const lo = best - 0.5, hi = Math.max(best + 2, cap), W = 300, H = 150, bw = W / h.length;
  const bars = h.map((x, i) => {
    const v = Math.min(x.t, hi), y = H - 14 - (v - lo) / (hi - lo) * (H - 28), c = DCOL[dIdx(d, x.d) % 4];
    return `<rect x="${(i * bw + 1).toFixed(1)}" y="${y.toFixed(1)}" width="${Math.max(1, bw - 2).toFixed(1)}" height="${(H - 14 - y).toFixed(1)}" rx="1.5" fill="rgb(${c})" opacity="${x.pit ? .35 : x.t === best ? 1 : .75}"/>`;
  }).join("");
  const yb = H - 14 - (best - lo) / (hi - lo) * (H - 28);
  el.innerHTML = bars + `<line x1="0" x2="${W}" y1="${yb.toFixed(1)}" y2="${yb.toFixed(1)}" stroke="#3DFFA2" stroke-dasharray="4 3" stroke-width="1"/>` +
    `<text x="${W - 2}" y="${(yb - 3).toFixed(1)}" fill="#3DFFA2" font-size="10" text-anchor="end" font-family="JetBrains Mono">${fmtL(best)}</text>` +
    `<text x="2" y="${H - 2}" fill="#55657a" font-size="10" font-family="JetBrains Mono">${T.pw_laps} ${h[0].n}–${h[h.length - 1].n}</text>`;
}
"""


def page() -> str:
    import debrief

    t = {
        k: L(fr, en)
        for k, (fr, en) in {
            "title": ("PLANNING DES RELAIS", "STINT PLANNER"),
            "intro": (
                "Pour les courses d'endurance en équipe. Apex annonce les changements de pilote et recalcule le plan "
                "si un relais dure plus ou moins longtemps que prévu.",
                "For team endurance races. Apex calls the driver changes and recalculates the plan if a stint runs "
                "longer or shorter than planned.",
            ),
            "on": (
                "Activer pour la prochaine course (se coupe tout seul à l'arrivée)",
                "Use it for the next race (turns itself off at the finish)",
            ),
            "race": ("Durée de la course", "Race length"),
            "h": ("h", "h"),
            "min": ("min", "min"),
            "stint": ("Durée visée d'un relais", "Target stint length"),
            "mode": ("Un relais, c'est", "A stint is"),
            "mp": ("un nombre de pleins", "a number of tanks"),
            "mt": ("une durée", "a length of time"),
            "tanks": ("Pleins par relais", "Tanks per stint"),
            "tyres": ("Plan des pneus (trains)", "Tyre plan (sets)"),
            "tmax": ("relais max par train", "max stints per set"),
            "spare": ("pneus de secours", "spare tyres"),
            "train": ("Train", "Set"),
            "trk": ("Relais du train", "Stint on set"),
            "qset": ("Q (qualifs)", "Q (qualifying)"),
            "usage": ("Utilisation des trains de pneus", "Tyre set usage"),
            "used": ("pneus utilisés", "tyres used"),
            "train_tip": (
                "En automatique, un nouveau train à chaque changement de pilote. Tu peux choisir le train de chaque relais "
                "dans le tableau, y compris celui des qualifs (Q) ou un train déjà utilisé.",
                "Automatic: a new set at each driver change. You can pick the set of each stint in the table, "
                "including the qualifying set (Q) or a set already used.",
            ),
            "notime": (
                "Les horaires s'affichent quand Apex connaît la durée d'un plein (après quelques tours sur ce circuit).",
                "Times show up once Apex knows how long a tank lasts (after a few laps on this track).",
            ),
            "drivers": ("Pilotes, dans l'ordre", "Drivers, in order"),
            "add": ("+ Ajouter un pilote", "+ Add a driver"),
            "save": ("ENREGISTRER", "SAVE"),
            "saved": ("Enregistré ✓", "Saved ✓"),
            "saved_plan": (
                "Enregistré ✓ Le plan des relais plus bas est à jour.",
                "Saved ✓ The stint plan below is up to date.",
            ),
            "saved_off": (
                "Pas encore activé : coche « Activer » ci-dessus pour qu'Apex suive ce plan pendant la course.",
                "Not active yet: tick the box above so Apex follows this plan during the race.",
            ),
            "new": ("Nouvelle course", "New race"),
            "races": ("Mes courses", "My races"),
            "races_none": ("— aucune course gardée —", "— no saved race —"),
            "races_pick": ("— choisir une course —", "— pick a race —"),
            "send": ("📤 Envoyer la course à l'équipe", "📤 Send the race to the team"),
            "imp": ("📥 Importer une course", "📥 Import a race"),
            "sent": (
                "✓ Fichier copié : colle-le (Ctrl+V) dans le salon de l'équipe sur Discord. Tes coéquipiers le glissent dans leur page Relais.",
                "✓ File copied: paste it (Ctrl+V) in the team channel on Discord. Your teammates drop it on their Stints page.",
            ),
            "sent2": (
                "✓ Fichier créé (dossier ouvert) : envoie-le à ton équipe sur Discord.",
                "✓ File created (folder opened): send it to your team on Discord.",
            ),
            "imported": ("✓ Course importée et activée pour la prochaine course.", "✓ Race imported and set for the next race."),
            "badrace": ("Ce fichier n'est pas une course Apex Radio (.apexrace).", "This file isn't an Apex Radio race (.apexrace)."),
            "droptip": (
                "Astuce : glisse ici le fichier .apexrace envoyé par un coéquipier.",
                "Tip: drop a teammate's .apexrace file here.",
            ),
            "keep": ("Garder cette course", "Keep this race"),
            "kept": ("Course gardée ✓", "Race kept ✓"),
            "drop": ("Supprimer", "Delete"),
            "drop_sure": ("Sûr ?", "Sure?"),
            "new_sure": ("Sûr ? Re-clique pour effacer", "Sure? Click again to clear"),
            "plan": ("Le plan", "The plan"),
            "n": ("Relais", "Stint"),
            "who": ("Pilote", "Driver"),
            "from": ("Début", "Start"),
            "to": ("Fin", "End"),
            "dur": ("Durée", "Length"),
            "live": ("En course", "Live"),
            "pw": ("MUR DES STANDS", "PIT WALL"),
            "pw_wait": (
                "En attente de la course : le mur des stands s'allume dès que ta voiture d'équipe roule en course (toi ou un coéquipier).",
                "Waiting for the race: the pit wall lights up as soon as your team car is racing (you or a teammate).",
            ),
            "pw_drv": ("AU VOLANT", "DRIVING"),
            "pw_pits": ("AUX STANDS", "IN THE PITS"),
            "pw_next": ("PROCHAIN PILOTE", "NEXT DRIVER"),
            "pw_in": ("dans", "in"),
            "pw_at": ("vers", "around"),
            "pw_stint": ("Relais", "Stint"),
            "pw_left": ("Restant", "Left"),
            "pw_laps": ("Tours", "Laps"),
            "pw_stops": ("Arrêts", "Stops"),
            "pw_last": ("Dernier tour", "Last lap"),
            "pw_best": ("Meilleur", "Best"),
            "pw_ahead": ("DEVANT", "AHEAD"),
            "pw_behind": ("DERRIÈRE", "BEHIND"),
            "pw_cls": ("en", "in"),
            "pw_you": ("toi", "you"),
            "pw_since": ("au volant depuis", "driving for"),
            "pw_fuel": ("Essence", "Fuel"),
            "pw_nrg": ("Énergie", "Energy"),
            "pw_pen": ("pénalité", "penalty"),
            "pw_map": ("CIRCUIT", "TRACK"),
            "pw_laps2": ("TOURS DU RELAIS", "STINT LAPS"),
            "pw_wx": ("MÉTÉO", "WEATHER"),
            "pw_air": ("Air", "Air"),
            "pw_trk": ("Piste", "Track"),
            "pw_rain": ("Pluie", "Rain"),
            "pw_wet": ("Piste mouillée", "Wet track"),
            "pw_car": ("VOITURE", "CAR"),
            "pw_nomap": ("Le tracé s'affichera après un tour.", "The track will show after one lap."),
            "pw_nolap": ("Les tours s'afficheront ici.", "Laps will show here."),
            "pw_dry": ("sèche", "dry"),
            "pw_now": ("maintenant", "now"),
            "prep": ("Préparer la course", "Set up the race"),
            "fuel": ("Un plein dure environ", "A full tank lasts about"),
            "tankmin": ("Durée d'un plein", "One tank lasts"),
            "tank_auto": ("auto", "auto"),
            "tank_tip": (
                "Laisse vide : Apex la mesure en roulant et la retient pour ce circuit.",
                "Leave empty: Apex measures it while driving and remembers it for this track.",
            ),
            "src_manuel": ("(tapée à la main)", "(typed by you)"),
            "src_live": ("(mesurée en roulant)", "(measured on track)"),
            "src_memo": ("(retenue de ta dernière séance)", "(remembered from your last session)"),
            "fuel2": ("", ""),
            "name": ("Prénom (comme dans le jeu, si possible)", "Name (as in the game, if possible)"),
            "tip": (
                "Astuce : écris les noms comme dans le jeu, Apex reconnaîtra qui est au volant.",
                "Tip: write the names as in the game, Apex will recognise who is driving.",
            ),
            "rname": ("Nom de la course", "Race name"),
            "rname_ph": ("ex. 6h de Spa", "e.g. Spa 6 Hours"),
            "rdate": ("Date", "Date"),
            "rstart": ("Heure de début de l'épreuve", "Event start time"),
            "rpre": ("Avant la course", "Before the race"),
            "ress": ("essais", "practice"),
            "rqual": ("qualif", "qualifying"),
            "ratt": ("attente / grille", "wait / grid"),
            "rgreen": ("Feu vert prévu vers", "Green light expected around"),
            "tl": ("Frise", "Timeline"),
            "tl_tip": (
                "Fais glisser la fin d'un relais (la poignée blanche) pour l'allonger ou le raccourcir : Apex s'y tiendra en course.",
                "Drag the end of a stint (the white handle) to make it longer or shorter: Apex will stick to it in the race.",
            ),
            "tl_reset": ("Remettre des relais égaux", "Make all stints equal"),
            "tl_tanks": ("plein(s)", "tank(s)"),
            "pick_tip": (
                "Choisis le pilote de chaque relais dans le tableau (✋ = choisi à la main), par exemple pour faire des doubles ou triples relais.",
                "Pick the driver of each stint in the table (✋ = picked by hand), for example to do double or triple stints.",
            ),
            "autoorder": ("Remettre pilotes et pneus en automatique", "Back to automatic drivers and tyres"),
            "sets": ("Trains de pneus", "Tyre sets"),
            "tyres_n": ("pneus", "tyres"),
            "rgame": ("Heure dans le jeu au départ", "In-game time at the start"),
            "rscale": ("vitesse du temps", "time speed"),
            "rgame_tip": (
                "Facultatif. Apex la mesure tout seul en course sur LMU. Sert à voir qui roule de nuit dans la frise.",
                "Optional. Apex measures it by itself during the race in LMU. Shows who drives at night on the timeline.",
            ),
            "ingame": ("En jeu", "In game"),
            "night": ("nuit en jeu", "in-game night"),
            "real": ("heure réelle", "real time"),
            "share": ("📋 Partager le planning", "📋 Share the plan"),
            "copied": ("✓ Copié ! Colle-le dans Discord (Ctrl+V)", "✓ Copied! Paste it in Discord (Ctrl+V)"),
            "team": ("🚀 Équipe", "🚀 Team"),
            "clash": ("personne de libre", "nobody free"),
            "s1": ("La course", "The race"),
            "s2": ("Les pilotes et leurs indispos", "Drivers and when they can't drive"),
            "s3": ("Les relais", "The stints"),
            "adv": ("Réglages avancés (pneus, heure dans le jeu)", "Advanced settings (tyres, in-game time)"),
            "tz_local": ("heure de chez moi", "my local time"),
            "tz_utc": ("heure UTC (Race Control…)", "UTC time (Race Control…)"),
            "tz_is": ("= chez toi", "= your time"),
            "grid_tip": (
                "Clique (ou fais glisser) sur les cases où un pilote n'est PAS disponible : elles deviennent grises. "
                "Une case = 30 min. Apex ne lui donnera pas de relais à ces heures-là.",
                "Click (or drag) the boxes when a driver is NOT available: they turn grey. "
                "One box = 30 min. Apex won't give them a stint at those times.",
            ),
            "grid_need": (
                "Entre l'heure de début pour pouvoir cocher les indisponibilités des pilotes.",
                "Enter the start time to mark when drivers aren't available.",
            ),
            "sum_n": ("relais", "stints"),
            "sum_wait": (
                "La durée des relais s'affichera quand Apex connaîtra la durée d'un plein (quelques tours sur ce circuit, ou tape-la).",
                "Stint lengths will show once Apex knows how long a tank lasts (a few laps on this track, or type it).",
            ),
        }.items()
    }
    body = f"""
<style>
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}}
.f[hidden]{{display:none}} .f{{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:8px 0}} .f label{{min-width:230px;color:var(--muted)}}
input{{background:#06070B;color:var(--text);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit}}
input[type=number]{{width:70px}} select{{background:#06070B;color:var(--text);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit}} .drv input{{width:220px}} .drv input.busy{{width:230px;font-size:13px}} .drv{{display:flex;gap:6px;margin:6px 0}}
button{{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:999px;padding:7px 14px;font:inherit;cursor:pointer}}
button.main{{background:var(--accent);color:#06070B;border-color:var(--accent);font-weight:700;letter-spacing:.06em}}
#ok{{color:#2BFF88;margin-left:10px}} .big{{font-family:"JetBrains Mono",monospace;font-size:22px;font-weight:700;color:var(--accent)}}
/* style néon, comme les réglages */
h1{{text-shadow:0 0 14px rgba(0,229,255,.55)}}
.card{{--c:0,229,255;border-color:rgba(var(--c),.55);background:linear-gradient(180deg,rgba(var(--c),.07),rgba(var(--c),.015) 60%);
      box-shadow:0 0 16px rgba(var(--c),.18),inset 0 0 10px rgba(var(--c),.06)}}
#livecard{{--c:255,46,136}} .card.scroll{{--c:168,85,247}}
#livecard h2{{color:rgb(255,46,136);text-shadow:0 0 8px rgba(255,46,136,.5)}}
h2{{color:rgb(168,85,247);text-shadow:0 0 8px rgba(168,85,247,.45);letter-spacing:.12em}}
input:focus,select:focus{{outline:none;border-color:rgb(0,229,255);box-shadow:0 0 10px rgba(0,229,255,.35)}}
input[type=checkbox]{{accent-color:rgb(0,229,255);width:17px;height:17px}}
button.main{{box-shadow:0 0 16px rgba(0,229,255,.45)}} button.main:hover{{box-shadow:0 0 24px rgba(0,229,255,.7)}}
#add:hover,.drv button:hover{{border-color:rgb(0,229,255);box-shadow:0 0 10px rgba(0,229,255,.3)}}
th{{color:rgb(168,85,247)}}
.dc0{{color:rgb(0,229,255)}} .dc1{{color:rgb(255,46,136)}} .dc2{{color:rgb(255,210,63)}} .dc3{{color:rgb(61,255,162)}}
#plan td:nth-child(2){{font-weight:700}}
h3.step{{display:flex;align-items:center;gap:10px;margin:22px 0 8px;color:rgb(0,229,255);letter-spacing:.08em;text-transform:uppercase;font-size:15px}}
h3.step span{{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:rgb(0,229,255);color:#06070B;font-weight:800}}
details.adv{{margin:8px 0;border:1px dashed var(--line);border-radius:10px;padding:6px 12px}} details.adv summary{{cursor:pointer;color:var(--muted)}}
#grid{{overflow-x:auto;padding-bottom:6px;user-select:none}} .grow{{display:flex;align-items:center;gap:0;margin:3px 0}}
.grow b{{min-width:130px;max-width:130px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-right:8px}}
.gc{{width:22px;height:24px;flex:none;border:1px solid rgba(255,255,255,.08);background:rgba(61,255,162,.28);cursor:pointer}}
.gc.off{{background:repeating-linear-gradient(45deg,#444a58,#444a58 4px,#2b303b 4px,#2b303b 8px)}}
.gc.h{{border-left:2px solid rgba(255,255,255,.35)}} .gc.race{{border-top:2px solid #FFE500}}
.ghead{{display:flex;margin-left:130px;font:11px "JetBrains Mono",monospace;color:#8892A6}} .ghead i{{width:22px;flex:none;font-style:normal;overflow:visible;white-space:nowrap}}
.gtxt{{font-size:12px;color:#8892A6;margin-left:10px;white-space:nowrap}}
</style>{PW_CSS}
<h1>{t['title']}</h1><p class="muted">{t['intro']}</p>
{PW_HTML}
<details id="prep" class="card"><summary>{t['prep']}</summary>
 <div class="f"><label>{t['races']}</label><select id="races" style="min-width:260px"></select>
   <button id="keep" style="margin-left:10px">{t['keep']}</button> <button id="dropr">{t['drop']}</button></div>
 <h3 class="step"><span>1</span>{t['s1']}</h3>
 <div class="f"><label>{t['rname']}</label><input id="rn" maxlength="60" style="width:260px" placeholder="{t['rname_ph']}"></div>
 <div class="f"><label>{t['rdate']}</label><input type="date" id="rd"> <label style="min-width:0;margin-left:14px">{t['rstart']}</label><input type="time" id="rs">
   <select id="tz" style="margin-left:6px"><option value="local">{t['tz_local']}</option><option value="utc">{t['tz_utc']}</option></select>
   <b id="tzinfo" style="margin-left:8px;color:#FFE500"></b></div>
 <div class="f"><label>{t['race']}</label><input type="number" id="rh" min="0" max="48"> {t['h']}
   <input type="number" id="rm" min="0" max="59" step="5"> {t['min']}</div>
 <div class="f"><label>{t['rpre']}</label><input type="number" id="pe" min="0" max="300" style="width:64px"> {t['min']} {t['ress']}
   <input type="number" id="pq" min="0" max="300" style="width:64px"> {t['min']} {t['rqual']}
   <input type="number" id="pa" min="0" max="300" style="width:64px"> {t['min']} {t['ratt']}
   <b id="green" style="margin-left:14px;color:#FFE500"></b></div>
 <h3 class="step"><span>2</span>{t['s2']}</h3>
 <div class="f" style="align-items:flex-start"><label>{t['drivers']}</label><div><div id="drvs"></div>
   <button id="add">{t['add']}</button><div class="muted" style="font-size:13px;margin-top:6px">{t['tip']}</div></div></div>
 <div id="gridwrap"><div class="muted" style="font-size:13px;margin:4px 0 6px" id="gridtip"></div><div id="grid"></div></div>
 <h3 class="step"><span>3</span>{t['s3']}</h3>
 <div class="f"><label>{t['mode']}</label><select id="mode"><option value="pleins">{t['mp']}</option><option value="temps">{t['mt']}</option></select></div>
 <div class="f" id="rowtanks"><label>{t['tanks']}</label><input type="number" id="tk" min="1" max="10"></div>
 <div class="f" id="rowtm"><label>{t['tankmin']}</label><input type="number" id="tm" min="0" max="300" step="1" placeholder="{t['tank_auto']}"> {t['min']}
   <span class="muted" style="font-size:13px;margin-left:10px">{t['tank_tip']}</span></div>
 <div class="f" id="rowst"><label>{t['stint']}</label><input type="number" id="st" min="10" max="360" step="5"> {t['min']}</div>
 <div id="sum" style="margin:10px 0;color:#3DFFA2;font-weight:700"></div>
 <details class="adv"><summary>{t['adv']}</summary>
  <div class="f"><label for="ty">{t['tyres']}</label><input type="checkbox" id="ty">
    <input type="number" id="tx" min="1" max="6" style="width:56px;margin-left:14px"> {t['tmax']}
    <input type="number" id="sp" min="0" max="8" style="width:56px;margin-left:14px"> {t['spare']}</div>
  <div class="f"><label>{t['rgame']}</label><input type="time" id="gs"> <label style="min-width:0;margin-left:14px">{t['rscale']} ×</label><input type="number" id="gx" min="1" max="60" style="width:64px">
    <span class="muted" style="font-size:13px;margin-left:10px">{t['rgame_tip']}</span></div>
 </details>
 <div class="f" style="margin-top:16px"><input type="checkbox" id="on"><label for="on" style="min-width:0">{t['on']}</label></div>
 <div class="f"><button class="main" id="save">{t['save']}</button> <button id="newrace" style="margin-left:10px">{t['new']}</button><span id="ok"></span></div>
</details>
<div class="card" id="livecard" hidden><h2 style="margin-top:0">{t['live']}</h2><div id="live"></div></div>
<h2>{t['plan']}</h2><p class="muted" id="fuel"></p>
<div class="card scroll"><table><thead><tr><th>{t['n']}</th><th>{t['who']}</th><th>{t['from']}</th><th>{t['to']}</th><th>{t['dur']}</th><th id="thgame">{t['ingame']}</th><th class="tcol">{t['train']}</th><th class="tcol">{t['trk']}</th></tr></thead>
<tbody id="plan"></tbody></table></div>
<div id="totals" style="display:flex;gap:10px;flex-wrap:wrap;margin:10px 0"></div>
<div id="usage"></div>
<div class="muted" id="traintip" hidden style="font-size:13px;margin:6px 0">{t['train_tip']}</div>
<div class="muted" style="font-size:13px">{t['pick_tip']} <button id="autoorder" hidden style="margin-left:8px">{t['autoorder']}</button></div>
<div class="card" id="tlcard" hidden><h2 style="margin-top:0">{t['tl']}</h2><div id="tl" style="touch-action:none"></div>
 <div class="muted" style="font-size:13px;margin-top:6px">{t['tl_tip']} <button id="tlreset" hidden style="margin-left:8px">{t['tl_reset']}</button> <span id="tlmsg"></span></div></div>
<div style="margin:12px 0"><button id="sharebtn">{t['share']}</button> <button id="teambtn" hidden>{t['team']}</button> <span id="sharemsg" class="muted"></span></div>
<div class="card" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><button id="sendrace">{t['send']}</button> <button id="imprace">{t['imp']}</button>
 <input id="racefile" type="file" accept=".apexrace,.json" hidden> <span id="racemsg" class="muted" style="font-size:13px">{t['droptip']}</span></div>
<script>
const T = {json.dumps(t, ensure_ascii=False)};
const $ = id => document.getElementById(id);
const hm = m => Math.floor(m / 60) + "h" + String(m % 60).padStart(2, "0");
let drivers = [], busy = {{}}, shareTxt = "", lastD = null, dragging = false;
// longueurs réglées à la souris dans la frise (vides = relais tous pareils)
const lens = () => lastD ? {{ stint_tanks: lastD.cfg.stint_tanks || [], stint_mins: lastD.cfg.stint_mins || [], stint_drivers: lastD.cfg.stint_drivers || [], stint_tyres: lastD.cfg.stint_tyres || [] }} : {{}};
function drawDrivers() {{
  $("drvs").innerHTML = "";
  drivers.forEach((d, i) => {{
    const row = document.createElement("div"); row.className = "drv";
    const inp = document.createElement("input"); inp.value = d; inp.placeholder = T.name; inp.maxLength = 24;
    inp.oninput = () => {{ const v = busy[drivers[i]]; delete busy[drivers[i]]; drivers[i] = inp.value; if (v) busy[inp.value] = v; drawGrid(); }};
    const del = document.createElement("button"); del.textContent = "✕";
    del.onclick = () => {{ delete busy[drivers[i]]; drivers.splice(i, 1); drawDrivers(); }};
    row.append(inp, del); $("drvs").append(row);
  }});
  drawGrid();
}}
// ---- heure de départ : tapée en heure locale ou en UTC (comme sur Race Control)
const pad = n => String(n).padStart(2, "0");
function localStart() {{   // → {{ date, start }} chez le joueur
  const t = $("rs").value, dt = $("rd").value;
  if (!t || $("tz").value !== "utc") return {{ date: dt, start: t }};
  const day = dt || new Date().toISOString().slice(0, 10);
  const x = new Date(`${{day}}T${{t}}:00Z`);
  return {{ date: dt ? `${{x.getFullYear()}}-${{pad(x.getMonth() + 1)}}-${{pad(x.getDate())}}` : dt, start: `${{pad(x.getHours())}}:${{pad(x.getMinutes())}}` }};
}}
function tzInfo() {{
  const ls = localStart();
  $("tzinfo").textContent = $("tz").value === "utc" && ls.start ? `${{T.tz_is}} : ${{ls.start.replace(":", "h")}}` : "";
  drawGrid();
}}
["rs", "rd", "tz", "rh", "rm", "pe", "pq", "pa"].forEach(id => $(id).addEventListener("input", tzInfo));
$("tz").addEventListener("change", tzInfo);
// ---- grille des indisponibilités : une case = 30 min, de l'heure de début jusqu'à l'arrivée
const toM = v => {{ const m = /^\\s*(\\d{{1,2}})[:h](\\d{{2}})\\s*$/.exec(v || ""); return m ? (+m[1]) * 60 + (+m[2]) : null; }};
const toHM = m => pad(Math.floor(((m % 1440) + 1440) % 1440 / 60)) + ":" + pad(((m % 60) + 60) % 60);
function slots() {{
  const s0 = toM(localStart().start); if (s0 === null) return null;
  const pre = (+$("pe").value || 0) + (+$("pq").value || 0) + (+$("pa").value || 0);
  const race = (+$("rh").value || 0) * 60 + (+$("rm").value || 0);
  const a = Math.floor(s0 / 30) * 30, n = Math.min(120, Math.ceil((s0 + pre + race - a) / 30));
  return {{ a, n, green: s0 + pre }};
}}
function busyCells(nm, sl) {{   // cases occupées d'après le texte « 21:50-22:50, 01:00-02:00 »
  const out = new Array(sl.n).fill(false);
  (busy[nm] || "").split(/[,;]/).forEach(part => {{
    const [x, y] = part.split("-"), ma = toM(x), mb = toM(y); if (ma === null || mb === null) return;
    let ra = ((ma - sl.a) % 1440 + 1440) % 1440, rb = ((mb - sl.a) % 1440 + 1440) % 1440; if (rb <= ra) rb += 1440;
    for (let i = 0; i < sl.n; i++) if (i * 30 < rb && ra < i * 30 + 30) out[i] = true;
  }});
  return out;
}}
function cellsText(cells, sl) {{   // cases → « 21:30-22:30, 01:00-02:00 »
  const parts = []; let i = 0;
  while (i < cells.length) {{ if (!cells[i]) {{ i++; continue; }} let j = i; while (j < cells.length && cells[j]) j++;
    parts.push(toHM(sl.a + i * 30) + "-" + toHM(sl.a + j * 30)); i = j; }}
  return parts.join(", ");
}}
let paint = null;
function drawGrid() {{
  const sl = slots(), names = drivers.filter(x => x.trim());
  $("gridtip").textContent = sl ? T.grid_tip : T.grid_need;
  if (!sl || !names.length) {{ $("grid").innerHTML = ""; return; }}
  let h = `<div class="ghead">`;
  for (let i = 0; i < sl.n; i++) h += `<i>${{(sl.a + i * 30) % 60 === 0 && i % (sl.n > 32 ? 2 : 1) === 0 ? toHM(sl.a + i * 30).slice(0, 2) + "h" : ""}}</i>`;
  h += `</div>`;
  names.forEach(nm => {{
    const c = busyCells(nm, sl), ci = drivers.indexOf(nm);
    h += `<div class="grow"><b class="dc${{ci % 4}}">${{nm.replace(/</g, "&lt;")}}</b>` + c.map((off, i) => {{
      const m = sl.a + i * 30;
      return `<div class="gc${{off ? " off" : ""}}${{m % 60 === 0 ? " h" : ""}}${{m + 30 > sl.green ? " race" : ""}}" data-n="${{encodeURIComponent(nm)}}" data-i="${{i}}" title="${{toHM(m)}}-${{toHM(m + 30)}}"></div>`;
    }}).join("") + `<span class="gtxt">${{(busy[nm] || "").replace(/</g, "&lt;")}}</span></div>`;
  }});
  $("grid").innerHTML = h;
}}
function setCell(el) {{
  const sl = slots(); if (!sl) return;
  const nm = decodeURIComponent(el.dataset.n), c = busyCells(nm, sl);
  c[+el.dataset.i] = paint; busy[nm] = cellsText(c, sl);
  if (!busy[nm]) delete busy[nm];
  el.classList.toggle("off", paint);
  el.parentElement.querySelector(".gtxt").textContent = busy[nm] || "";
}}
$("grid").addEventListener("pointerdown", e => {{
  const el = e.target.closest(".gc"); if (!el) return;
  e.preventDefault(); paint = !el.classList.contains("off"); setCell(el);
}});
$("grid").addEventListener("pointerover", e => {{ const el = e.target.closest(".gc"); if (el && paint !== null && e.buttons) setCell(el); }});
addEventListener("pointerup", () => {{ paint = null; }});
// ---- tout le formulaire, pour enregistrer, garder ou envoyer la course
function formCfg() {{
  return {{ on: $("on").checked, race_min: (+$("rh").value || 0) * 60 + (+$("rm").value || 0), stint_min: +$("st").value, tanks: +$("tk").value, tank_min: +$("tm").value || 0, tyres: $("ty").checked, mode: $("mode").value, drivers,
    name: $("rn").value, date: $("rd").value, start: $("rs").value, start_utc: $("tz").value === "utc", essais: +$("pe").value || 0, qualif: +$("pq").value || 0, attente: +$("pa").value || 0, game_start: $("gs").value, time_scale: +$("gx").value || 1, tyre_max: +$("tx").value || 3, spare_tyres: +$("sp").value || 0, unavail: Object.fromEntries(Object.entries(busy).filter(([k]) => drivers.includes(k))) }};
}}
function draw(d, form) {{
  if (dragging) return;   // on ne redessine pas la frise pendant qu'on la fait glisser
  if (document.activeElement && document.activeElement.matches(".pick, .tpick")) return;   // menu d'un pilote ouvert
  lastD = d;
  try {{ drawPit(d); }} catch (e) {{ console.error(e); }}
  if (form && !d.cfg.drivers.length) $("prep").open = true;
  drawRaces(d.races || [], (d.cfg.name || "").trim());
  if (form) {{
    $("on").checked = d.cfg.on; $("rh").value = Math.floor(d.cfg.race_min / 60); $("rm").value = d.cfg.race_min % 60;
    $("st").value = d.cfg.stint_min; $("tk").value = d.cfg.tanks; $("tm").value = d.cfg.tank_min || ""; $("ty").checked = d.cfg.tyres; $("mode").value = d.cfg.mode; modeRows();
    busy = Object.assign({{}}, d.cfg.unavail || {{}});
    $("rn").value = d.cfg.name || ""; $("rd").value = d.cfg.date || ""; $("rs").value = d.cfg.start || ""; $("tz").value = "local"; $("tzinfo").textContent = "";
    $("pe").value = d.cfg.essais || ""; $("pq").value = d.cfg.qualif || ""; $("pa").value = d.cfg.attente || "";
    $("gs").value = d.cfg.game_start || ""; $("gx").value = d.cfg.time_scale || 1;
    $("tx").value = d.cfg.tyre_max || 3; $("sp").value = d.cfg.spare_tyres || 0;
    drivers = d.cfg.drivers.length ? d.cfg.drivers.slice() : ["", ""]; drawDrivers();
  }}
  // résumé de l'étape 3 : combien de relais, de quelle durée
  {{
    const kn = d.plan.length && d.plan[0].start !== null;
    const ls = kn ? d.plan.map(p => p.end - p.start) : [];
    const grp = [];   // relais de même durée (à 3 min près) regroupés : « 6 × 55 min + 1 × 30 min »
    ls.forEach(m => {{ const g = grp.find(x => Math.abs(x.m - m) <= 3); if (g) g.n++; else grp.push({{ m, n: 1 }}); }});
    $("sum").textContent = !d.plan.length ? "" : kn
      ? `→ ${{d.plan.length}} ${{T.sum_n}} : ` + grp.map(g => `${{g.n}} × ${{g.m}} min`).join(" + ")
      : `→ ${{d.plan.length}} ${{T.sum_n}}. ${{d.cfg.mode === "pleins" ? T.sum_wait : ""}}`;
  }}
  $("green").textContent = d.cfg.green && (d.cfg.essais || d.cfg.qualif || d.cfg.attente) ? `{t['rgreen']} ${{d.cfg.green.replace(":", "h")}}` : "";
  const known = d.plan.length && d.plan[0].start !== null;
  const order = [];
  const roster = d.cfg.drivers.length ? d.cfg.drivers : [];
  const sky = p => {{   // ☀️ / 🌙, ou 🌅 / 🌇 quand le relais passe le lever ou le coucher du soleil (en jeu)
    if (!p.game_start) return "";
    const a = night(p.game_start), b = night(p.game_end);
    return a === b ? (a ? "🌙 " : "☀️ ") : (a ? "🌅 " : "🌇 ");
  }};
  // trains de pneus : couleur par train, menu pour en choisir un autre (Q = qualifs)
  const hasTr = d.plan.some(p => p.train);
  const nTr = Math.max(0, ...d.plan.map(p => p.train && p.train[0] === "T" ? +p.train.slice(1) : 0));
  const trCol = lab => lab === "Q" ? "255,120,140" : COLORS[(+lab.slice(1) - 1) % 4];
  const tcells = (p, k) => {{
    if (!hasTr) return "";
    const opts = ["Q", ...Array.from({{ length: nTr + 1 }}, (_, i) => "T" + (i + 1))];
    return `<td class="tcol"><select class="tpick" data-k="${{k}}" style="color:rgb(${{trCol(p.train)}});font-weight:700">${{opts.map(o => `<option value="${{o}}"${{o === p.train ? " selected" : ""}}>${{o === "Q" ? T.qset : o}}</option>`).join("")}}</select>${{p.train_chosen ? " ✋" : ""}}</td><td class="tcol">${{p.train_k}} / ${{p.train_n}}</td>`;
  }};
  $("plan").innerHTML = d.plan.map((p, k) => {{
    if (!order.includes(p.driver)) order.push(p.driver);
    const ci = roster.includes(p.driver) ? roster.indexOf(p.driver) : order.indexOf(p.driver);
    const who = roster.length > 1
      ? `<select class="pick" data-k="${{k}}" style="font-weight:700">${{roster.map(r => `<option${{r === p.driver ? " selected" : ""}}>${{r.replace(/</g, "&lt;")}}</option>`).join("")}}</select>${{p.chosen ? " ✋" : ""}}`
      : p.driver.replace(/</g, "&lt;");
    return `<tr><td>${{p.n}}</td><td class="dc${{ci % 4}}">${{who}}</td><td>${{known ? (p.clock_start || hm(p.start)) : "–"}}</td><td>${{known ? (p.clock_end || hm(p.end)) : "–"}}${{p.clash ? " ⚠️" : ""}}</td><td>${{known ? (p.end - p.start) + " min" + (p.tanks ? " · " + p.tanks + " ⛽" : "") : (d.cfg.mode === "pleins" ? d.cfg.tanks + " ⛽" : "–")}}</td><td class="gcol">${{p.game_start ? sky(p) + p.game_start + " – " + p.game_end : ""}}</td>${{tcells(p, k)}}</tr>`;
  }}).join("");
  const hasGame = d.plan.some(p => p.game_start);
  $("thgame").hidden = !hasGame; document.querySelectorAll(".gcol").forEach(e => e.hidden = !hasGame);
  // temps de roulage par pilote, et trains de pneus
  const tot = {{}};
  d.plan.forEach(p => {{ const t = tot[p.driver] || (tot[p.driver] = {{ n: 0, m: 0 }}); t.n++; if (known) t.m += p.end - p.start; }});
  let sum = Object.entries(tot).map(([nm, t]) => {{
    const ci = roster.includes(nm) ? roster.indexOf(nm) : 0;
    return `<div class="tot" style="--c:rgb(${{COLORS[ci % 4]}})"><b>${{nm.replace(/</g, "&lt;")}}</b><span>${{t.n}} ${{T.n.toLowerCase()}}${{known ? " · " + hm(t.m) : ""}}</span></div>`;
  }}).join("");
  document.querySelectorAll(".tcol").forEach(e => e.hidden = !hasTr);
  let use = "";
  if (hasTr) {{
    const sets = [];
    d.plan.forEach(p => {{ let x = sets.find(z => z.lab === p.train); if (!x) sets.push(x = {{ lab: p.train, n: 0, who: [] }}); x.n++; if (!x.who.includes(p.driver)) x.who.push(p.driver); }});
    sets.sort((a, b) => (a.lab === "Q" ? 0 : +a.lab.slice(1)) - (b.lab === "Q" ? 0 : +b.lab.slice(1)));
    const spare = d.cfg.spare_tyres || 0;
    sum += `<div class="tot" style="--c:#8892A6"><b>${{T.sets}}</b><span>${{sets.length}} = ${{sets.length * 4}} ${{T.used}}${{spare ? " + " + spare : ""}}</span></div>`;
    use = `<h3 style="margin:14px 0 8px">${{T.usage}}</h3><div style="display:flex;gap:8px;flex-wrap:wrap">` + sets.map(x =>
      `<div class="tot" style="--c:rgb(${{trCol(x.lab)}});min-width:96px"><b>${{x.lab === "Q" ? T.qset : x.lab}}</b><span>${{x.n}} ${{T.n.toLowerCase()}}</span><span style="font-size:12px;opacity:.8">${{x.who.map(w => w.replace(/</g, "&lt;")).join(" → ")}}</span></div>`).join("") + `</div>`;
  }}
  $("totals").innerHTML = sum; $("usage").innerHTML = use;
  $("traintip").hidden = !hasTr;
  $("autoorder").hidden = !((d.cfg.stint_drivers || []).length || (d.cfg.stint_tyres || []).length);
  shareTxt = d.share || ""; drawTL(d, known, order); $("teambtn").hidden = !d.webhook;
  $("fuel").textContent = d.fuel_stint_min ? `${{T.fuel}} ${{d.fuel_stint_min}} min ${{T["src_" + d.fuel_src] || ""}}.` : (known ? "" : T.notime);
  $("livecard").hidden = !d.live || !!d.team;     // le mur des stands le remplace pendant la course
  if (d.live) $("live").innerHTML = `<span class="big">${{T.n}} ${{d.live.stint}}${{d.live.of ? " / " + d.live.of : ""}}</span> · ${{d.live.driver.replace(/</g, "&lt;")}} · ${{d.live.driven_min}}${{d.live.target_min ? " / " + d.live.target_min : ""}} min → ${{d.live.next.replace(/</g, "&lt;")}}`;
}}
const COLORS = ["0,229,255", "255,46,136", "255,210,63", "61,255,162"];
// nuit dans le jeu : de 20h à 6h (« 21:30 » ou minutes depuis minuit)
const night = v => {{ const m = typeof v === "string" ? (+v.slice(0, 2)) * 60 + (+v.slice(3, 5)) : v; return m >= 20 * 60 || m < 6 * 60; }};
function drawTL(d, known, order) {{
  if (!known) {{ $("tlcard").hidden = true; return; }}
  $("tlcard").hidden = false;
  const total = d.cfg.race_min, W = 1000, rowH = 34, left = 130;
  const names = d.cfg.drivers.length ? d.cfg.drivers : order;
  const g0 = d.cfg.green || d.cfg.start;
  const t0 = g0 ? (+g0.slice(0, 2)) * 60 + (+g0.slice(3, 5)) : null;
  const x = m => left + (W - left - 10) * Math.min(1, m / total);
  let svg = `<svg viewBox="0 0 ${{W}} ${{(names.length + 1) * rowH + (d.cfg.game_start_real || d.cfg.game_start ? 40 : 24)}}" style="width:100%;height:auto">`;
  const step = total > 600 ? 120 : 60;
  for (let m = 0; m <= total; m += step) {{
    const lab = t0 != null ? String(Math.floor((t0 + m) % 1440 / 60)).padStart(2, "0") + ":" + String((t0 + m) % 60).padStart(2, "0") : Math.floor(m / 60) + "h";
    svg += `<line x1="${{x(m)}}" y1="16" x2="${{x(m)}}" y2="${{(names.length + 1) * rowH + 10}}" stroke="rgba(255,255,255,.08)"/>`
         + `<text x="${{x(m)}}" y="12" fill="#8892A6" font-size="11" text-anchor="${{m + step > total ? "end" : "middle"}}" font-family="JetBrains Mono,monospace">${{lab}}</text>`;
  }}
  // heure dans le jeu : bandes « nuit » (20h-6h en jeu) derrière les relais, et les heures en jeu sous la frise
  const gs = d.cfg.game_start_real || d.cfg.game_start, gk = d.cfg.time_scale_real || d.cfg.time_scale || 1;
  const H0 = (names.length + 1) * rowH + 10;
  if (gs) {{
    const g0 = (+gs.slice(0, 2)) * 60 + (+gs.slice(3, 5)), gAt = m => (g0 + m * gk) % 1440;
    let inN = null;
    for (let m = 0; m <= total; m += 1) {{
      const n = night(gAt(m));
      if (n && inN === null) inN = m;
      if ((!n || m === total) && inN !== null) {{
        svg += `<rect x="${{x(inN)}}" y="16" width="${{Math.max(1, x(m) - x(inN))}}" height="${{H0 - 16}}" fill="rgba(70,90,255,.13)"/>`;
        inN = null;
      }}
    }}
    const gstep = Math.max(30, Math.round(step * gk / 60) * 60 / gk);   // une étiquette par heure ronde du jeu, pas trop serrées
    for (let m = 0; m <= total; m += gstep) {{
      const g = gAt(m);
      svg += `<text x="${{x(m)}}" y="${{H0 + 12}}" fill="#7C8CFF" font-size="11" text-anchor="${{m + gstep > total ? "end" : "middle"}}" font-family="JetBrains Mono,monospace">${{night(g) ? "🌙" : ""}}${{String(Math.floor(g / 60)).padStart(2, "0")}}:${{String(Math.floor(g % 60)).padStart(2, "0")}}</text>`;
    }}
    svg += `<text x="6" y="${{H0 + 12}}" fill="#7C8CFF" font-size="11">${{T.ingame}}</text><text x="6" y="12" fill="#8892A6" font-size="11">${{T.real}}</text>`;
  }}
  names.forEach((nm, i) => {{
    const y = 22 + i * rowH, c = COLORS[i % 4];
    svg += `<text x="6" y="${{y + 20}}" fill="rgb(${{c}})" font-size="14" font-weight="700">${{nm.replace(/</g, "&lt;")}}</text>`;
    (d.busy || {{}})[nm] && d.busy[nm].forEach(([a, b]) => {{
      svg += `<rect x="${{x(a)}}" y="${{y + 4}}" width="${{Math.max(2, x(b) - x(a))}}" height="${{rowH - 10}}" fill="rgba(255,255,255,.07)" stroke="rgba(255,255,255,.25)" stroke-dasharray="4 3" rx="5"/>`;
    }});
    d.plan.filter(p => p.driver === nm).forEach(p => {{
      const k = d.plan.indexOf(p), xe = x(p.end) - 2;
      svg += `<rect id="st${{k}}" x="${{x(p.start)}}" y="${{y + 4}}" width="${{Math.max(3, xe - x(p.start))}}" height="${{rowH - 10}}" rx="5" fill="rgba(${{c}},.85)" style="filter:drop-shadow(0 0 5px rgba(${{c}},.6))"/>`
           + `<text x="${{x(p.start) + 6}}" y="${{y + 21}}" fill="#06070B" font-size="12" font-weight="700">${{p.n}}</text>`;
      if (k < d.plan.length - 1)   // poignée : la fin du relais (pas le dernier, qui finit avec la course)
        svg += `<rect class="hdl" data-k="${{k}}" x="${{xe - 7}}" y="${{y + 2}}" width="9" height="${{rowH - 6}}" rx="3" fill="#fff" fill-opacity=".9" stroke="#06070B" style="cursor:ew-resize"/>`;
    }});
  }});
  if (d.team && d.team.time_left != null) {{     // ligne « maintenant » pendant la course
    const nowM = total - d.team.time_left / 60, H = (names.length + 1) * rowH + 10;
    if (nowM >= 0 && nowM <= total) svg += `<line x1="${{x(nowM)}}" y1="14" x2="${{x(nowM)}}" y2="${{H}}" stroke="#3DFFA2" stroke-width="2" style="filter:drop-shadow(0 0 4px #3DFFA2)"/>`
      + `<text x="${{x(nowM) + 4}}" y="${{H}}" fill="#3DFFA2" font-size="11" font-family="JetBrains Mono,monospace">${{T.pw_now}}</text>`;
  }}
  svg += "</svg>";
  $("tl").innerHTML = svg;
  $("tlreset").hidden = !((d.cfg.stint_tanks || []).length || (d.cfg.stint_mins || []).length);
  tlScale = {{ W, left, total }};
}}
// ---- frise à la souris : faire glisser la fin d'un relais pour l'allonger ou le raccourcir
let tlScale = null;
$("tl").addEventListener("pointerdown", e => {{
  const h = e.target.closest(".hdl"); if (!h || !lastD || !tlScale) return;
  e.preventDefault();
  const k = +h.dataset.k, svgEl = $("tl").querySelector("svg"), d = lastD, pleins = d.cfg.mode === "pleins";
  const perMin = (tlScale.W - tlScale.left - 10) / tlScale.total * svgEl.getBoundingClientRect().width / tlScale.W;   // pixels écran par minute
  const x0 = e.clientX, rect = $("st" + k), w0 = +rect.getAttribute("width"), hx0 = +h.getAttribute("x");
  const base = d.plan.map(p => p.end - p.start), tk = d.plan.map(p => p.tanks || d.cfg.tanks), full = d.fuel_stint_min || 0;
  let delta = 0;
  const calc = dx => {{
    const dm = dx / perMin;
    if (pleins) return full ? Math.max(1 - tk[k], Math.min(10 - tk[k], Math.round(dm / full))) : 0;
    const step = Math.round(dm / 5) * 5;   // par pas de 5 min, chaque relais garde au moins 10 min
    return Math.max(10 - base[k], Math.min(base[k + 1] - 10, step));
  }};
  dragging = true; h.setPointerCapture(e.pointerId);
  const move = ev => {{
    delta = calc(ev.clientX - x0);
    const dm = pleins ? delta * full : delta, dpx = dm * perMin * tlScale.W / svgEl.getBoundingClientRect().width;
    rect.setAttribute("width", Math.max(3, w0 + dpx)); h.setAttribute("x", hx0 + dpx);
    $("tlmsg").textContent = pleins ? `${{T.n}} ${{k + 1}} : ${{tk[k] + delta}} ${{T.tl_tanks}}` : `${{T.n}} ${{k + 1}} : ${{base[k] + delta}} min · ${{T.n}} ${{k + 2}} : ${{base[k + 1] - delta}} min`;
  }};
  const up = async () => {{
    h.removeEventListener("pointermove", move); h.removeEventListener("pointerup", up); h.removeEventListener("pointercancel", up);
    dragging = false; $("tlmsg").textContent = "";
    if (!delta) {{ draw(d, false); return; }}
    const cfg = Object.assign({{}}, d.cfg);
    if (pleins) {{ tk[k] += delta; cfg.stint_tanks = tk; }}
    else {{ base[k] += delta; base[k + 1] -= delta; cfg.stint_mins = base; }}
    draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(cfg) }})).json(), false);
  }};
  h.addEventListener("pointermove", move); h.addEventListener("pointerup", up); h.addEventListener("pointercancel", up);
}});
// pilote choisi à la main pour un relais
$("plan").addEventListener("change", async e => {{
  const sel = e.target.closest(".pick"); if (!sel || !lastD) return;
  const k = +sel.dataset.k, sd = lastD.plan.map((p, i) => (lastD.cfg.stint_drivers || [])[i] || "");
  sd[k] = sel.value;
  draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(Object.assign({{}}, lastD.cfg, {{ stint_drivers: sd }})) }})).json(), false);
}});
$("plan").addEventListener("change", async e => {{
  const sel = e.target.closest(".tpick"); if (!sel || !lastD) return;
  const k = +sel.dataset.k, tr = lastD.plan.map((p, i) => (lastD.cfg.stint_tyres || [])[i] || "");
  tr[k] = sel.value;
  draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(Object.assign({{}}, lastD.cfg, {{ stint_tyres: tr }})) }})).json(), false);
}});
$("autoorder").onclick = async () => {{
  if (!lastD) return;
  draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(Object.assign({{}}, lastD.cfg, {{ stint_drivers: [], stint_tyres: [] }})) }})).json(), false);
}};
$("tlreset").onclick = async () => {{
  if (!lastD) return;
  draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(Object.assign({{}}, lastD.cfg, {{ stint_tanks: [], stint_mins: [] }})) }})).json(), false);
}};
$("sharebtn").onclick = async () => {{
  let ok = false;
  try {{ await navigator.clipboard.writeText(shareTxt); ok = true; }} catch (_) {{
    const a = document.createElement("textarea"); a.value = shareTxt; document.body.appendChild(a); a.select();
    try {{ ok = document.execCommand("copy"); }} catch (__) {{}} a.remove(); }}
  $("sharemsg").textContent = ok ? T.copied : "";
  if (ok) fetch("/api/share/open", {{ method: "POST", body: "{{}}" }});
}};
$("teambtn").onclick = async () => {{
  $("sharemsg").textContent = "…";
  let ok = false;
  try {{ ok = (await (await fetch("/api/share/text", {{ method: "POST", body: JSON.stringify({{ text: shareTxt }}) }})).json()).ok; }} catch (_) {{}}
  $("sharemsg").textContent = ok ? "✓" : "✗";
}};
async function load(form) {{ draw(await (await fetch("/api/relais")).json(), form); }}
function modeRows() {{ const p = $("mode").value === "pleins"; $("rowtanks").hidden = !p; $("rowtm").hidden = !p; $("rowst").hidden = p; }}
$("mode").onchange = modeRows;
$("add").onclick = () => {{ if (drivers.length < 8) {{ drivers.push(""); drawDrivers(); }} }};
$("save").onclick = async () => {{
  const cfg = Object.assign(formCfg());
  // relais retouchés dans la frise : gardés, sauf si le mode ou la longueur habituelle d'un relais a changé
  const c0 = lastD ? lastD.cfg : null;
  if (c0 && c0.mode === cfg.mode && c0.tanks === cfg.tanks && c0.stint_min === cfg.stint_min) Object.assign(cfg, lens());
  draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(cfg) }})).json(), true);
  // retour clair (18/12, Laurent : « ça marque enregistré mais rien ne se passe ») : où voir le résultat,
  // et rappel si le mode relais n'est pas activé pour la course
  $("ok").innerHTML = T.saved_plan + (cfg.on ? "" : `<br><span style="color:#FFB020">⚠ ${{T.saved_off}}</span>`);
  clearTimeout(window._okT); window._okT = setTimeout(() => $("ok").textContent = "", cfg.on ? 4000 : 12000);
}};
// Nouvelle course : on efface nom, date, heure et indisponibilités (on garde les pilotes et les réglages de relais)
let armNew = null;
$("newrace").onclick = () => {{
  if (!armNew) {{
    $("newrace").textContent = T.new_sure;
    armNew = setTimeout(() => {{ armNew = null; $("newrace").textContent = T.new; }}, 4000);
    return;
  }}
  clearTimeout(armNew); armNew = null; $("newrace").textContent = T.new;
  $("rn").value = ""; $("rd").value = ""; $("rs").value = ""; $("pe").value = $("pq").value = $("pa").value = ""; $("on").checked = false;
  Object.keys(busy).forEach(k => delete busy[k]);
  drawDrivers();
  $("save").click();
}};
// Mes courses : garder la course affichée, en recharger une autre, en supprimer une
function drawRaces(list, current) {{
  const sel = $("races"); if (document.activeElement === sel) return;
  sel.innerHTML = "";
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = list.length ? T.races_pick : T.races_none; sel.appendChild(o0);
  list.forEach(r => {{ const o = document.createElement("option"); o.value = r.key;
    o.textContent = r.name + (r.date ? " · " + r.date.split("-").reverse().join("/") : "") + (r.start ? " · " + r.start : "");
    if (r.key === current) o.selected = true; sel.appendChild(o); }});
  $("dropr").disabled = !sel.value;
}}
async function raceAction(body) {{ draw(await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify(body) }})).json(), true); }}
$("races").onchange = () => {{ $("dropr").disabled = !$("races").value; if ($("races").value) raceAction({{ _race: "load", key: $("races").value }}); }};
// ---- envoyer / recevoir une course entre coéquipiers (.apexrace)
$("sendrace").onclick = async () => {{
  const cfg = Object.assign(formCfg(), lens());
  $("racemsg").textContent = "…";
  try {{ const r = await (await fetch("/api/relais/export", {{ method: "POST", body: JSON.stringify(cfg) }})).json();
    $("racemsg").textContent = r.ok ? (r.clip ? T.sent : T.sent2) : "✗"; }} catch (_) {{ $("racemsg").textContent = "✗"; }}
}};
async function importRace(file) {{
  let x = null;
  try {{ x = JSON.parse(await file.text()); }} catch (_) {{}}
  if (!x || x.apexrace !== 1) {{ $("racemsg").textContent = T.badrace; return; }}
  const d = await (await fetch("/api/relais", {{ method: "POST", body: JSON.stringify({{ _race: "import", race: x }}) }})).json();
  if (d.error) {{ $("racemsg").textContent = T.badrace; return; }}
  draw(d, true); $("racemsg").textContent = T.imported;
}}
$("imprace").onclick = () => $("racefile").click();
$("racefile").onchange = e => {{ if (e.target.files[0]) importRace(e.target.files[0]); e.target.value = ""; }};
addEventListener("dragover", e => e.preventDefault());
addEventListener("drop", e => {{ e.preventDefault(); const f = [...e.dataTransfer.files].find(f => /\\.(apexrace|json)$/i.test(f.name)); if (f) importRace(f); }});
$("keep").onclick = async () => {{
  const cfg = Object.assign(formCfg(), lens());
  await raceAction(Object.assign({{ _race: "store" }}, cfg));
  $("ok").textContent = T.kept; setTimeout(() => $("ok").textContent = "", 2500);
}};
let armDrop = null;
$("dropr").onclick = () => {{
  const k = $("races").value; if (!k) return;
  if (!armDrop) {{ $("dropr").textContent = T.drop_sure; armDrop = setTimeout(() => {{ armDrop = null; $("dropr").textContent = T.drop; }}, 4000); return; }}
  clearTimeout(armDrop); armDrop = null; $("dropr").textContent = T.drop;
  raceAction({{ _race: "drop", key: k }});
}};
{PW_JS}
load(true); setInterval(() => load(false), 3000);
</script>"""
    return debrief._page(L("Relais", "Stints"), body)
