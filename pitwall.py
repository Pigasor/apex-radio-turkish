"""
Mode « pitwall » (idée de Winnie) : l'écran de l'ingénieur sur le muret, pour un 2e écran ou une tablette (/pitwall).

Ta voiture d'un côté (le tableau de bord l'a déjà : /api/state), et ici le classement détaillé de TOUS les concurrents,
catégorie par catégorie, suivi tour après tour :
- position générale et dans la catégorie, écart au leader de la catégorie, intervalle avec la voiture devant ;
- écart avec toi (ta catégorie) et sa tendance sur les 3 derniers tours (il revient / il s'éloigne) ;
- dernier tour, meilleur tour (le plus rapide de la catégorie en violet), rythme = moyenne des 3 derniers tours propres ;
- nombre d'arrêts, tours depuis le dernier arrêt, aux stands en ce moment, voiture qui perd beaucoup de temps.
LMU ne donne pas l'essence ni l'usure des pneus des autres voitures : on ne les invente pas.
"""

from __future__ import annotations

import time

SLOW = 1.08  # tour 8 % plus lent que son rythme : il perd du temps (souci, accident, trafic)
KEEP = 8  # tours gardés par voiture


class Pitwall:
    def __init__(self) -> None:
        self.cars = {}  # id -> suivi
        self.key = None  # (circuit, séance) : on repart de zéro à chaque séance

    # ------------------------------------------------------------ suivi
    def feed(self, s) -> None:
        if not getattr(s, "on_track", False) or not s.cars:
            return
        key = (s.track, getattr(s, "session_code", 0))
        if key != self.key:
            self.key, self.cars = key, {}
        me = next((c for c in s.cars if c.get("me")), None)
        lap_ref = s.last_lap or s.best_lap or 0
        for c in s.cars:
            cid = c.get("id")
            if cid is None:
                continue
            t = self.cars.setdefault(
                cid, {"lap": None, "laps": [], "gaps": [], "stops": c.get("stops"), "stint0": None, "pit_lap": False, "out_lap": False}
            )
            n = int(c.get("laps") or 0)
            stops = c.get("stops")
            if t["stint0"] is None:
                t["stint0"] = n
            if stops is not None and t["stops"] is not None and stops > t["stops"]:
                t["stint0"] = n  # nouvel arrêt : le relais repart de ce tour
            t["stops"] = stops if stops is not None else t["stops"]
            if c.get("pits"):
                t["pit_lap"] = True
            if t["lap"] is None:
                t["lap"] = n
            elif n > t["lap"]:
                # tour terminé : on garde son temps (et s'il passait par les stands) et l'écart avec toi
                clean = not t["pit_lap"] and not t["out_lap"]
                if c.get("last"):
                    t["laps"] = (t["laps"] + [(c["last"], clean)])[-KEEP:]
                t["out_lap"] = t["pit_lap"]  # le tour d'après un arrêt est un tour de sortie
                t["pit_lap"] = bool(c.get("pits"))
                t["lap"] = n
                g = self._gap_me(c, me, lap_ref)
                if g is not None:
                    t["gaps"] = (t["gaps"] + [g])[-KEEP:]

    @staticmethod
    def _gap_me(c, me, lap_ref) -> float | None:
        """Écart avec toi en secondes (> 0 : il est devant), seulement dans ta catégorie."""
        if not me or c.get("me") or c.get("cls") != me.get("cls") or c.get("tbl") is None or me.get("tbl") is None:
            return None
        laps = (me.get("lbl") or 0) - (c.get("lbl") or 0)
        if laps and not lap_ref:
            return None
        return (me["tbl"] - c["tbl"]) + laps * lap_ref

    # ------------------------------------------------------------ affichage
    def ui(self, s) -> dict:
        if not getattr(s, "on_track", False) or not s.cars:
            return {"classes": [], "ts": time.time()}
        me = next((c for c in s.cars if c.get("me")), None)
        lap_ref = s.last_lap or s.best_lap or 0
        groups = {}
        for c in sorted(s.cars, key=lambda c: c.get("p") or 999):
            groups.setdefault(c.get("cls") or "", []).append(c)
        out = []
        for cls, cars in groups.items():
            best_cls = min((c["best"] for c in cars if c.get("best")), default=None)
            lead = cars[0]
            rows = []
            for k, c in enumerate(cars):
                t = self.cars.get(c.get("id"), {})
                clean = [x for x, ok in t.get("laps", []) if ok]
                pace = sum(clean[-3:]) / len(clean[-3:]) if len(clean) >= 2 else None
                last = c.get("last")
                slow = bool(last and pace and last > pace * SLOW and not c.get("pits") and t.get("laps") and t["laps"][-1][1])
                gaps = t.get("gaps", [])
                trend = None
                if len(gaps) >= 2:
                    n = min(3, len(gaps) - 1)
                    trend = (abs(gaps[-1]) - abs(gaps[-1 - n])) / n  # < 0 : l'écart se réduit
                rows.append(
                    {
                        "id": c.get("id"),
                        "p": c.get("p"),
                        "cp": k + 1,
                        "name": c.get("name", ""),
                        "car": c.get("car", ""),
                        "me": bool(c.get("me")),
                        "laps": int(c.get("laps") or 0),
                        "leader": _gap(c, lead, lap_ref) if k else None,
                        "interval": _gap(c, cars[k - 1], lap_ref) if k else None,
                        "gap_me": self._gap_me(c, me, lap_ref),
                        "trend": round(trend, 2) if trend is not None else None,
                        "last": last,
                        "best": c.get("best"),
                        "fastest": bool(best_cls and c.get("best") and c["best"] <= best_cls + 1e-4),
                        "pace": round(pace, 3) if pace else None,
                        "sec": c.get("sec"),
                        "stops": c.get("stops"),
                        "stint": int(c.get("laps") or 0) - t["stint0"] if t.get("stint0") is not None else None,
                        "pits": bool(c.get("pits")),
                        "slow": slow,
                        "dnf": bool(c.get("dnf")),
                        "note": _note(c),  # pilote noté dangereux / propre (pilotes.py)
                    }
                )
            out.append({"cls": cls, "c": cars[0].get("c", 0), "mine": bool(me and me.get("cls") == cls), "rows": rows})
        out.sort(key=lambda g: not g["mine"])  # ta catégorie d'abord
        return {"classes": out, "ts": time.time()}


def _note(c) -> str | None:
    if c.get("me"):
        return None
    try:
        from pilotes import PILOTES

        return PILOTES.note_of(c.get("name"))
    except Exception:
        return None


def _gap(c, ref, lap_ref) -> dict | None:
    """Écart de c derrière ref : {"s": secondes} ou {"laps": n} quand il a des tours de retard."""
    if c.get("tbl") is None or ref.get("tbl") is None:
        return None
    laps = (c.get("lbl") or 0) - (ref.get("lbl") or 0)
    secs = c["tbl"] - ref["tbl"]
    if laps > 0 and (not lap_ref or secs + laps * lap_ref > lap_ref * 0.98):
        return {"laps": laps}
    return {"s": round(secs + laps * lap_ref, 3)}
