"""
Tactique de course :
- Penalties : annonce des pénalités à purger (drive-through / stop-go) et des tours qui restent.
- Undercut  : quand la voiture devant / derrière s'arrête, ou quand tu peux tenter de la passer au stand.
- Pace      : tous les 5 tours propres, une phrase sur ton rythme, ta régularité et l'usure.
- FuelBook  : mémorise ta conso et la durée des courses par circuit pour calculer l'essence de départ.
"""

from __future__ import annotations

import json
import math
import statistics
import time
from pathlib import Path

from i18n import L, dec
from phrases import pick

HERE = Path(__file__).parent
from paths import DATA  # noqa: E402

FUELBOOK = DATA / "fuelbook.json"
PENALTY_LAPS = 3  # LMU laisse normalement 3 tours pour purger une pénalité

# type de la pénalité en cours (LMU) : l'estimation d'arrêt de LMU (/rest/strategy/pitstop-estimate) compte
# les secondes d'arrêt dues aux pénalités. > 0 = stop and go de N secondes ; 0 avec une pénalité = drive-through.
PEN_KIND = {"kind": None, "secs": 0}


def _read_penalty_kind() -> dict:
    """Une seule question au jeu, seulement quand une pénalité tombe (pas d'interrogation en continu)."""
    try:
        import pitmenu

        st, j = pitmenu._req("GET", "/rest/strategy/pitstop-estimate")
        secs = float((j or {}).get("penalties") or 0) if isinstance(j, dict) else None
    except Exception:
        secs = None
    print(f"  Pénalité : estimation d'arrêt LMU -> {secs!r} s")
    if secs is None:
        return {"kind": None, "secs": 0}
    return {"kind": "stopgo", "secs": int(round(secs))} if secs >= 1 else {"kind": "drive", "secs": 0}


def penalty_how() -> str:
    """Ce qu'il faut faire pour purger la pénalité, en clair (vide si on ne sait pas)."""
    k = PEN_KIND.get("kind")
    if k == "stopgo":
        n = PEN_KIND.get("secs") or 0
        return L(
            f"C'est un stop and go de {n} secondes : entre aux stands, arrête-toi à ton emplacement, tu repars au bout de {n} secondes.",
            f"It's a {n}-second stop and go: enter the pits, stop in your box, you leave after {n} seconds.",
        )
    if k == "drive":
        return L(
            "C'est un drive-through : tu traverses la voie des stands à vitesse limitée, sans t'arrêter.",
            "It's a drive-through: go through the pit lane at the speed limit, without stopping.",
        )
    return ""


TACTIC_GAP = 45.0  # s : au plus une annonce tactique toutes les 45 s
PACE_EVERY = 5


def _lap(t: float) -> str:
    m, r = divmod(t, 60)
    return dec(f"{int(m)} minute {r:.1f}") if m else dec(L(f"{r:.1f} secondes", f"{r:.1f} seconds"))


def _dix(x: float) -> str:
    d = round(abs(x) * 10)
    if d >= 10:
        return dec(L(f"{abs(x):.1f} seconde{'s' if abs(x) >= 2 else ''}", f"{abs(x):.1f} seconds"))
    return L(f"{max(1, d)} dixième{'s' if d > 1 else ''}", f"{max(1, d)} tenth{'s' if d > 1 else ''}")


# ===================================================================== pénalités
class Penalties:
    def __init__(self) -> None:
        self.count = 0
        self.given_lap = None
        self.said_lap = None
        self.key = None

    def update(self, s, say) -> None:
        if not s.on_track:
            return
        key = (s.track, s.session_code)
        if key != self.key:
            self.key, self.count, self.given_lap = key, s.penalties, (s.laps_done if s.penalties else None)
            return
        warn = bool(getattr(s, "pen_warning", False))
        if warn and not getattr(self, "_warn", False):
            say(
                None,
                L(
                    "Avertissement de la direction de course, drapeau noir et blanc. Attention, la prochaine fois c'est la pénalité.",
                    "Warning from race control, black and white flag. Careful, next time it's a penalty.",
                ),
                urgent=True,
            )
        self._warn = warn
        mb = bool(getattr(s, "meatball", False))
        if mb and not getattr(self, "_mb", False):
            say(
                None,
                L(
                    "Drapeau noir à rond orange : la voiture est trop abîmée, rentre au stand pour réparer.",
                    "Black and orange flag: the car is too damaged, box to repair.",
                ),
                urgent=True,
            )
        self._mb = mb
        # AC EVO : temps gagné en coupant la piste. On le dit une fois (s'il vaut le coup), puis quand il est rendu
        cut = int(getattr(s, "cut_gain_ms", 0) or 0)
        told = getattr(self, "_cut_told", False)
        if cut >= 250 and not told:
            self._cut_told = True
            t = round(cut / 1000, 1)
            t = int(t) if t == int(t) else t
            say(
                None,
                L(
                    f"Tu as gagné {str(t).replace('.', ',')} seconde{'s' if t >= 2 else ''} en coupant la piste : lève le pied pour la rendre, sinon pénalité.",
                    f"You gained {t} seconds cutting the track: lift to give it back, or it's a penalty.",
                ),
                urgent=True,
            )
        elif cut == 0 and told:
            self._cut_told = False
            if not s.penalties:
                say(None, L("C'est bon, l'avantage est rendu.", "Good, the advantage is given back."))
        # limites de piste (LMU) : avertissements cumulés avant la pénalité
        tl, tlmax = int(getattr(s, "tl_steps", 0) or 0), int(getattr(s, "tl_per_penalty", 0) or 0)
        last_tl = getattr(self, "_tl", None)
        tl_pen = False
        if last_tl is not None and tl != last_tl:
            print(f"  Limites de piste : {last_tl} -> {tl} (pénalité à {tlmax})")
            if tl > last_tl and tlmax and tl >= tlmax:
                tl_pen = True  # la pénalité tombe (les avertissements sont annoncés par alerts.TrackLimits)
            elif (
                tl == 0
                and last_tl
                and tlmax
                and last_tl >= tlmax - max(1, int(getattr(s, 'tl_per_point', 1) or 1))
                and s.game_phase != 8
                and not getattr(s, "finish_status", 0)
            ):
                # (après le damier, le compteur repart à zéro tout seul : ce n'est pas une pénalité, 23/11)
                tl_pen = True  # compteur remis à zéro : la pénalité vient d'être donnée
        self._tl = tl
        if tl_pen:
            self._tl_pen_t = s.elapsed
        n = s.penalties
        if n != self.count:
            print(f"  Pénalités : {self.count} -> {n}")
        if n > self.count:
            self.given_lap = self.said_lap = s.laps_done
            why = L(" pour les limites de piste", " for track limits") if s.elapsed - getattr(self, "_tl_pen_t", -1e9) < 20 else ""
            self._tl_pen_t = -1e9

            def tell(why=why):
                time.sleep(1.5)  # le temps que LMU mette à jour son estimation d'arrêt
                PEN_KIND.update(_read_penalty_kind())
                how = penalty_how()
                if how:
                    say(
                        None,
                        L(
                            f"Pénalité{why} ! {how} Tu as normalement {PENALTY_LAPS} tours pour la faire.",
                            f"Penalty{why}! {how} You normally have {PENALTY_LAPS} laps to serve it.",
                        ),
                        urgent=True,
                    )
                else:
                    say(
                        None,
                        L(
                            f"Pénalité{why} ! Drive-through ou stop and go, regarde l'écran. Il faut la purger aux stands, "
                            f"normalement tu as {PENALTY_LAPS} tours.",
                            f"Penalty{why}! Drive-through or stop and go, check the screen. You need to serve it in the pits, "
                            f"you normally have {PENALTY_LAPS} laps.",
                        ),
                        urgent=True,
                    )

            import threading

            threading.Thread(target=tell, daemon=True).start()
        elif n == self.count and 5 < s.elapsed - getattr(self, "_tl_pen_t", -1e9) < 60:
            # 5 s plus tard, toujours rien dans le compteur de pénalités du jeu : on la dit quand même
            self._tl_pen_t = -1e9
            say(
                None,
                L(
                    "Pénalité pour les limites de piste ! Regarde l'écran, il faudra sûrement passer par les stands.",
                    "Track limits penalty! Check the screen, you'll probably have to go through the pits.",
                ),
                urgent=True,
            )
        elif n < self.count and (s.game_phase == 8 or getattr(s, "finish_status", 0)):
            # au damier, LMU remet le compteur à zéro : ce n'est PAS une pénalité purgée (on disait « purgée » à tort, 28/11)
            self.given_lap = None
            PEN_KIND.update({"kind": None, "secs": 0})
        elif n < self.count:
            if n == 0:
                PEN_KIND.update({"kind": None, "secs": 0})
                self.given_lap = None
                say(
                    None,
                    pick(
                        "pen_ok",
                        [
                            ("Pénalité purgée, c'est bon.", "Penalty served, all good."),
                            ("C'est bon, pénalité effacée. On repart.", "Done, penalty cleared. Let's go."),
                            (
                                "Pénalité purgée, on n'en parle plus. Remets du rythme.",
                                "Penalty served, forget it. Build the pace back up.",
                            ),
                        ],
                    ),
                )
            else:
                say(None, L(f"Une pénalité purgée, il en reste {n}.", f"One penalty served, {n} left."))
        elif n and self.given_lap is not None and s.laps_done != self.said_lap and not s.in_pits:
            self.said_lap = s.laps_done
            left = PENALTY_LAPS - (s.laps_done - self.given_lap)
            if left == 1:
                how = penalty_how()
                say(
                    None,
                    L(
                        f"Dernier tour pour purger la pénalité, rentre au stand à la fin de ce tour, sinon c'est la disqualification ! {how}",
                        f"Last lap to serve the penalty, box at the end of this lap or you'll be disqualified! {how}",
                    ).strip(),
                    urgent=True,
                )
            elif left > 1:
                say(
                    None,
                    pick(
                        "pen_left",
                        [
                            (f"Pénalité toujours à purger, plus que {left} tours.", f"Penalty still to serve, {left} laps left."),
                            (
                                f"N'oublie pas la pénalité : il te reste {left} tours pour la faire.",
                                f"Don't forget the penalty: {left} laps left to serve it.",
                            ),
                            (
                                f"Rappel, pénalité à purger dans les {left} prochains tours.",
                                f"Reminder, penalty to serve within {left} laps.",
                            ),
                        ],
                    ),
                )
        self.count = n

    def ui(self, s) -> dict:
        left = None
        if s.penalties and self.given_lap is not None:
            left = max(0, PENALTY_LAPS - (s.laps_done - self.given_lap))
        return {"count": s.penalties, "laps_left": left}


# ===================================================================== undercut / overcut
class Undercut:
    def __init__(self) -> None:
        self.prev = {"ahead": (None, False), "behind": (None, False)}
        self.stint = None
        self.offered = False
        self.pitted = set()  # voitures déjà passées au stand pendant ce relais
        self.last = -99.0

    def _say(self, say, text: str) -> None:
        now = time.monotonic()
        if now - self.last < TACTIC_GAP:
            return
        self.last = now
        say(None, text)

    def update(self, s, plan, say) -> None:
        if not s.on_track or s.session != "course" or s.game_phase != 5:
            self.prev = {"ahead": (None, False), "behind": (None, False)}
            return
        if s.pit_stops != self.stint:
            self.stint, self.offered, self.pitted = s.pit_stops, False, set()
        for side in ("ahead", "behind"):
            car = getattr(s, side) or {}
            name, pits = car.get("name"), bool(car.get("in_pits"))
            pname, ppits = self.prev[side]
            self.prev[side] = (name, pits)
            if s.in_pits or not name or name != pname or not pits or ppits:
                continue
            # cette voiture vient d'entrer au stand
            self.pitted.add(name)
            if side == "ahead":
                self._ahead_pits(s, plan, say, name)
            else:
                self._behind_pits(s, plan, say)
        # avant que la voiture devant ne s'arrête : tenter l'undercut ?
        if (
            not self.offered
            and plan.ready
            and plan.stops_needed
            and plan.laps_until_box in (2, 3)
            and plan.change_tyres
            and s.gap_class_ahead
            and s.gap_class_ahead < 2.5
            and s.ahead
            and not s.ahead.get("in_pits")
            and s.ahead.get("name") not in self.pitted
        ):
            self.offered = True
            self._say(
                say,
                L(
                    f"Tu es à {dec(f'{s.gap_class_ahead:.1f}')} seconde de {s.ahead.get('name') or 'la voiture devant'}. "
                    "Si tu rentres un tour avant lui avec des pneus neufs, tu peux le passer à l'undercut. "
                    "Demande-moi de préparer le stand si tu veux y aller.",
                    f"You're {s.gap_class_ahead:.1f} seconds behind {s.ahead.get('name') or 'the car ahead'}. "
                    "Pit a lap before him on new tyres and you can undercut him. "
                    "Ask me to prepare the pit stop if you want to go for it.",
                ),
            )

    def _ahead_pits(self, s, plan, say, name) -> None:
        if not plan.ready:
            return
        if not plan.stops_needed:
            self._say(
                say,
                L(
                    f"{name} rentre au stand. Toi tu vas au bout sans t'arrêter : tu prends sa place.",
                    f"{name} is pitting. You go to the end without stopping: you take his place.",
                ),
            )
        elif plan.laps_until_box is not None and plan.laps_until_box >= 2:
            n = min(plan.laps_until_box, 3)
            self._say(
                say,
                L(
                    f"{name} rentre au stand. Pousse à fond les {n} prochains tours pendant qu'il ressort "
                    "avec des pneus froids : tu peux le passer à l'overcut.",
                    f"{name} is pitting. Push hard for the next {n} laps while he's on cold tyres: you can overcut him.",
                ),
            )
        else:
            self._say(
                say,
                L(
                    f"{name} rentre au stand en même temps que toi. Arrêt propre et sortie des stands nickel, tu peux ressortir devant.",
                    f"{name} is pitting at the same time. Clean stop and a tidy pit exit, you can come out ahead.",
                ),
            )

    def _behind_pits(self, s, plan, say) -> None:
        if not plan.ready or not plan.stops_needed or plan.laps_until_box is None:
            return
        g = s.gap_class_behind
        if g is not None and g < 5 and plan.laps_until_box <= 3:
            self._say(
                say,
                L(
                    f"La voiture derrière rentre au stand, elle était à {dec(f'{g:.1f}')} seconde. "
                    "Rentre au prochain tour pour couvrir l'undercut, ou pousse fort ce tour-ci.",
                    f"The car behind is pitting, it was {g:.1f} seconds back. Box next lap to cover the undercut, or push hard this lap.",
                ),
            )


# ===================================================================== rythme
class Pace:
    def __init__(self) -> None:
        self.done = 0
        self.key = None
        self.blocks = []  # pour le débrief : [(tours, moyenne, écart type)]

    def update(self, s, eng, say) -> None:
        if not s.on_track:
            return
        key = (s.track, s.session_code)
        if key != self.key:
            self.key, self.done, self.blocks = key, 0, []
        if s.session != "course" or s.game_phase != 5:
            return
        laps = [l.time for l in eng.laps if l.time and not l.dirty and l.number > 0]
        best = min(laps) if laps else None
        laps = [t for t in laps if best and t < best * 1.05]  # pas les tours avec incident
        n = len(laps) // PACE_EVERY
        if n <= self.done:
            return
        self.done = n
        last = laps[-PACE_EVERY:]
        prev = laps[-2 * PACE_EVERY : -PACE_EVERY] if len(laps) >= 2 * PACE_EVERY else None
        med, sd = statistics.median(last), statistics.pstdev(last)
        self.blocks.append((len(laps), med, sd))
        parts = [L(f"Rythme moyen {_lap(med)} sur tes 5 derniers tours", f"Average pace {_lap(med)} over your last 5 laps")]
        if prev:
            d = med - statistics.median(prev)
            if d > 0.25:
                wear = min(s.tyre_wear) * 100 if s.tyre_wear else None
                parts.append(
                    L(f"tu perds {_dix(d)} par tour par rapport aux 5 d'avant", f"you're losing {_dix(d)} a lap versus the 5 before")
                    + (L(f", les pneus sont à {wear:.0f} %", f", tyres at {wear:.0f} %") if wear is not None else "")
                )
            elif d < -0.25:
                parts.append(L(f"tu as gagné {_dix(d)} par tour, continue", f"you've gained {_dix(d)} a lap, keep it up"))
            else:
                parts.append(L("rythme stable", "steady pace"))
        if sd < 0.3:
            parts.append(L("très régulier", "very consistent"))
        elif sd > 0.8:
            parts.append(L("un peu irrégulier, vise la régularité", "a bit inconsistent, aim for consistency"))
        say(None, ", ".join(parts) + ".")


# ===================================================================== essence de départ
class FuelBook:
    def __init__(self) -> None:
        try:
            self.data = json.loads(FUELBOOK.read_text(encoding="utf-8"))
        except Exception:
            self.data = {}
        self._race_key = None
        self.weather = None  # fonction(s) -> phrase météo pour le briefing (branchée par app.py)
        self._last_save = 0.0

    def _save(self) -> None:
        try:
            FUELBOOK.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def update(self, s, plan, eng, say=None) -> None:
        if say:
            self.pre_race(s, say)
        if not s.on_track or not s.track or s.in_pits:
            return
        d = self.data.setdefault(s.track, {})
        changed = False
        clean = [l for l in eng.laps if l.time and not l.dirty and l.number > 0]
        if plan.fuel_per_lap and len(clean) >= 3 and s.raining < 0.1:
            if d.get("class") and s.car_class and d["class"] != s.car_class:
                d.clear()  # autre voiture : sa conso ne vaut rien pour celle-ci
            if plan.energy_per_lap:
                d["epl"] = round(plan.energy_per_lap, 4)
            else:
                d.pop("epl", None)
            d.update(
                {
                    "fpl": round(plan.fuel_per_lap, 3),
                    "avg": round(plan.avg_lap or 0, 3) or d.get("avg"),
                    "cap": s.fuel_capacity or d.get("cap"),
                    "car": s.car,
                    "class": s.car_class,
                    "date": time.strftime("%d/%m/%Y"),
                }
            )
            if s.session == "course":
                # rythme et conso de COURSE (trafic, gestion) : souvent plus lents et plus sobres qu'en essais.
                # Gardés à part pour l'essence de départ, sinon Apex prévoyait 2 ou 3 tours de trop.
                d["race_fpl"], d["race_avg"] = d["fpl"], d["avg"]
            changed = True
        if s.session == "course" and s.game_phase == 5 and (s.track, s.session_code) != self._race_key:
            self._race_key = (s.track, s.session_code)
            if s.max_laps:
                d["race_laps"] = s.max_laps
                d.pop("race_min", None)
            elif s.time_left:
                # au feu vert, le temps restant = la durée de la course (le temps déjà écoulé compte la grille
                # et le tour de formation : avec, 30 minutes devenaient 32 et Apex prévoyait 3 tours de trop)
                d["race_min"] = int(round(s.time_left / 60))
                d.pop("race_laps", None)
            changed = True
        if changed and time.monotonic() - self._last_save > 30:
            self._last_save = time.monotonic()
            self._save()

    # ------------------------------------------------------- avant le départ
    def need(self, s) -> dict | None:
        """Ce qu'il faut pour la course : tours, litres (et énergie). Durée lue dans la session en cours si c'est
        la course, sinon la dernière course connue sur ce circuit. None si on ne sait pas encore."""
        d = self._mine(s)
        fpl, avg = self._pace(d)
        if not fpl:
            return None
        laps = None
        if s.session == "course" and s.max_laps:
            laps = s.max_laps
        elif s.session == "course" and s.time_left and s.time_left >= 300 and avg and s.game_phase < 5:
            # avant le départ, LMU donne parfois le compte à rebours de la grille (1 min) au lieu de la durée
            laps = math.ceil(s.time_left / avg)
        elif getattr(s, "race_laps_known", None):  # le jeu donne la course du week-end (iRacing)
            laps = s.race_laps_known
        elif getattr(s, "race_min_known", None) and avg:
            laps = math.ceil(s.race_min_known * 60 / avg)
        elif d.get("race_laps"):
            laps = d["race_laps"]
        elif d.get("race_min") and avg:
            laps = math.ceil(d["race_min"] * 60 / avg)
        if not laps:
            return None
        cap = s.fuel_capacity or d.get("cap")
        litres = math.ceil((laps + 1) * fpl)  # + 1 tour : tour de formation et marge
        stop = bool(cap and litres > cap)
        energy = None
        if s.energy is not None and d.get("epl"):
            e = (laps + 1) * d["epl"]
            stop = stop or e > 1.0
            energy = min(1.0, e)
        return {"laps": laps, "litres": min(litres, int(cap)) if cap else litres, "stop": stop, "cap": cap, "energy": energy}

    @staticmethod
    def _pace(d: dict) -> tuple:
        """Conso et temps au tour pour prévoir une course : ceux d'une vraie course s'il y en a, sinon des essais."""
        if d.get("race_fpl") and d.get("race_avg"):
            return d["race_fpl"], d["race_avg"]
        return d.get("fpl"), d.get("avg")

    def _mine(self, s) -> dict:
        """Données du circuit, seulement si elles viennent de la même catégorie de voiture."""
        d = self.data.get(s.track, {}) if s.track else {}
        if d.get("class") and s.car_class and d["class"] != s.car_class:
            return {}
        return d

    def _no_data(self, s) -> str:
        d = self._mine(s)
        if not d.get("fpl"):
            return L(
                "Je ne connais pas encore ta conso sur ce circuit. Fais au moins 3 tours propres, en essais par exemple.",
                "I don't know your consumption on this track yet. Do at least 3 clean laps, in practice for example.",
            )
        return L(
            "Je ne connais pas la durée de la course. Indique-la dans l'Atelier.", "I don't know the race length. Enter it in the Workshop."
        )

    def _tank(self, s, n) -> str:
        """Ce que tu as dans le réservoir par rapport à ce qu'il faut (avant le départ seulement)."""
        if n["stop"]:
            return ""
        pct = n["energy"] is not None
        have = (s.energy * 100 if s.energy is not None else None) if pct else s.fuel
        want = n["energy"] * 100 if pct else n["litres"]
        if not have or s.session != "course" or s.game_phase >= 5:
            return ""
        diff = have - want
        h, x = round(have), round(abs(diff))
        if diff >= (5 if pct else 3):
            return (
                L(
                    f"Tu as {h} % d'énergie, tu peux en enlever {x} %, la voiture sera plus légère.",
                    f"You have {h} % energy, you can take off {x} %, the car will be lighter.",
                )
                if pct
                else L(
                    f"Tu as {h} litres, tu peux en enlever {x}, la voiture sera plus légère.",
                    f"You have {h} litres, you can take off {x}, the car will be lighter.",
                )
            )
        if diff < -1:
            return (
                L(f"Attention, tu n'as que {h} % d'énergie, rajoute {x} %.", f"Careful, you only have {h} % energy, add {x} %.")
                if pct
                else L(f"Attention, tu n'as que {h} litres, rajoute-en {x}.", f"Careful, you only have {h} litres, add {x}.")
            )
        return L("Tu as ce qu'il faut, c'est bon.", "You've got what you need, all good.")

    def brief(self, s) -> str:
        """Réponse à « combien d'essence pour la course ? »."""
        n = self.need(s)
        if n is None:
            return self._no_data(s)
        laps = n["laps"]
        if n["stop"]:
            return L(
                f"Pour {laps} tours, un plein ne suffit pas : pars le réservoir plein, il faudra un arrêt.",
                f"For {laps} laps, one tank isn't enough: start full, you'll need a stop.",
            )
        if n["energy"] is not None:
            out = L(
                f"Pour {laps} tours, il te faut {n['energy'] * 100:.0f} % d'énergie.",
                f"For {laps} laps, you need {n['energy'] * 100:.0f} % energy.",
            )
        else:
            out = L(f"Pour {laps} tours, il te faut {n['litres']} litres.", f"For {laps} laps, you need {n['litres']} litres.")
        tank = self._tank(s, n)
        return out + (" " + tank if tank else "")

    def _stops(self, s, n) -> tuple[int, int] | None:
        """(arrêts prévus, tour du premier arrêt) en partant le plein fait."""
        d = self._mine(s)
        fpl, epl, cap = self._pace(d)[0], d.get("epl") if n["energy"] is not None else None, n["cap"]
        stint = min(cap / fpl if cap and fpl else math.inf, 1.0 / epl if epl else math.inf)
        if stint == math.inf:
            return None
        stops = max(0, math.ceil((n["laps"] + 0.5) / max(stint - 0.5, 1.0)) - 1)
        return stops, max(1, math.floor(stint - 0.2))

    def briefing(self, s) -> str:
        """Point avant le départ : durée, arrêts, essence, météo."""
        n = self.need(s)
        parts = []
        mins = (
            round(s.time_left / 60)
            if (s.session == "course" and s.time_left and s.time_left >= 60 and not s.max_laps and s.game_phase < 5)
            else None
        )
        if mins is None and not s.max_laps:
            mins = self._mine(s).get("race_min")
        if n is not None:
            laps = n["laps"]
            if s.max_laps or not mins:
                parts.append(L(f"Briefing : course de {laps} tours.", f"Briefing: {laps}-lap race."))
            elif mins == 60:
                parts.append(L(f"Briefing : course d'une heure, environ {laps} tours.", f"Briefing: one-hour race, about {laps} laps."))
            elif mins % 60 == 0:
                parts.append(
                    L(
                        f"Briefing : course de {mins // 60} heures, environ {laps} tours.",
                        f"Briefing: {mins // 60}-hour race, about {laps} laps.",
                    )
                )
            else:
                parts.append(
                    L(f"Briefing : course de {mins} minutes, environ {laps} tours.", f"Briefing: {mins}-minute race, about {laps} laps.")
                )
            st = self._stops(s, n)
            if st and st[0] == 0:
                parts.append(L("Pas d'arrêt nécessaire pour l'essence.", "No fuel stop needed."))
            elif st and st[0] == 1:
                parts.append(
                    L(
                        f"Un arrêt prévu, vers le tour {st[1]}. Pars le réservoir plein.",
                        f"One stop planned, around lap {st[1]}. Start with a full tank.",
                    )
                )
            elif st:
                parts.append(
                    L(
                        f"{st[0]} arrêts prévus, le premier vers le tour {st[1]}. Pars le réservoir plein.",
                        f"{st[0]} stops planned, the first around lap {st[1]}. Start with a full tank.",
                    )
                )
            if not n["stop"]:
                if n["energy"] is not None:
                    parts.append(
                        L(
                            f"Il te faut {n['energy'] * 100:.0f} % d'énergie au départ.",
                            f"You need {n['energy'] * 100:.0f} % energy at the start.",
                        )
                    )
                else:
                    parts.append(L(f"Il te faut {n['litres']} litres au départ.", f"You need {n['litres']} litres at the start."))
                tank = self._tank(s, n)
                if tank:
                    parts.append(tank)
        else:
            parts.append(L("Briefing.", "Briefing.") + " " + self._no_data(s))
        if self.weather:
            try:
                w = self.weather(s)
            except Exception:
                w = ""
            if w:
                parts.append(w)
        return " ".join(parts)

    def pre_race(self, s, say) -> None:
        """Une fois par course, avant le départ : le briefing (durée, arrêts, essence, météo)."""
        if s.session != "course" or s.game_phase >= 5 or not s.on_track or not s.track or not s.fuel:
            return
        key = (s.track, s.session_code, "depart")
        if getattr(self, "_pre_key", None) == key:
            return
        self._pre_key = key
        say(None, self.briefing(s))

    def set_race(self, track: str, minutes: int | None, laps: int | None = None, mode: str = "Course") -> None:
        # la qualif a sa propre durée : elle n'écrase pas celle de la course
        pre = "qual" if mode == "Qualif" else "race"
        km, kl = pre + "_min", pre + "_laps"
        d = self.data.setdefault(track, {})
        d.pop(km, None)
        d.pop(kl, None)
        if laps:
            d[kl] = int(laps)
        elif minutes:
            d[km] = int(minutes)
        self._save()

    def _suggest_qualif(self, d: dict, out: dict, fpl: float, avg: float | None) -> dict:
        """Qualif : juste l'essence qu'il faut (tour de sortie + tours lancés + tour de rentrée + ½ tour de marge),
        pour une voiture la plus légère possible."""
        if d.get("qual_laps"):
            fast = int(d["qual_laps"])
            laps = fast + 2  # + tour de sortie et tour de rentrée
        elif d.get("qual_min") and avg:
            laps = math.ceil(d["qual_min"] * 60 / avg)  # tout ce qu'on peut rouler dans la séance (sortie et rentrée comprises)
            fast = max(1, laps - 2)
        else:
            out["why"] = L(
                "Indique la durée de la qualif (ou le nombre de tours lancés) pour calculer l'essence.",
                "Enter the qualifying length (or the number of flying laps) to work out the fuel.",
            )
            return out
        litres = math.ceil((laps + 0.5) * fpl)
        cap = d.get("cap")
        if cap:
            litres = min(litres, int(cap))
        out.update(
            {
                "laps": laps,
                "litres": litres,
                "stop": False,
                "why": dec(
                    L(
                        f"{fast} tour{'s' if fast > 1 else ''} lancé{'s' if fast > 1 else ''} + sortie et rentrée, × {fpl:.2f} L + ½ tour de marge",
                        f"{fast} flying lap{'s' if fast > 1 else ''} + out and in laps, × {fpl:.2f} L + ½ lap margin",
                    )
                ),
            }
        )
        return out

    def suggest(self, track: str, mode: str = "Course") -> dict:
        d = self.data.get(track, {})
        q = mode == "Qualif"
        out = {
            "fpl": d.get("fpl"),
            "avg": d.get("avg"),
            "race_min": d.get("qual_min" if q else "race_min"),
            "race_laps": d.get("qual_laps" if q else "race_laps"),
            "cap": d.get("cap"),
            "litres": None,
            "laps": None,
            "why": "",
            "mode": mode,
        }
        fpl, avg = d.get("fpl"), d.get("avg")
        if fpl and q:
            return self._suggest_qualif(d, out, fpl, avg)
        fpl, avg = self._pace(d)
        out["fpl"], out["avg"] = fpl, avg
        if not fpl:
            out["why"] = L(
                "Fais au moins 3 tours propres sur ce circuit pour que je mesure ta conso.",
                "Do at least 3 clean laps on this track so I can measure your consumption.",
            )
            return out
        if d.get("race_laps"):
            laps = d["race_laps"]
        elif d.get("race_min") and avg:
            laps = math.ceil(d["race_min"] * 60 / avg)
        else:
            out["why"] = L(
                "Indique la durée de la course pour calculer l'essence de départ.", "Enter the race length to work out the starting fuel."
            )
            return out
        litres = math.ceil((laps + 1) * fpl)  # + 1 tour : tour de formation et marge
        cap = d.get("cap")
        stop = bool(cap and litres > cap)
        if stop:
            litres = int(cap)
        out.update(
            {
                "laps": laps,
                "litres": litres,
                "stop": stop,
                "why": dec(
                    L(f"{laps} tours × {fpl:.2f} L + 1 tour de marge", f"{laps} laps × {fpl:.2f} L + 1 lap margin")
                    + (
                        L(
                            " — plus que le réservoir : plein, et un arrêt sera nécessaire",
                            " — more than the tank: full tank, and a stop will be needed",
                        )
                        if stop
                        else ""
                    )
                ),
            }
        )
        return out
