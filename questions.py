"""
Réponses de l'ingénieur aux questions du pilote (étape 3).

On repère des mots-clés dans la phrase reconnue et on répond avec les vraies
données de course. Plusieurs sujets dans la même phrase = plusieurs réponses.
"""

from __future__ import annotations

import re
import time
import i18n
import unicodedata

from strategy import Plan
from telemetry import Snapshot
from i18n import L, dec
from phrases import pick, persona


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", t)


def _f(v: float, d: int = 1) -> str:
    return dec(f"{v:.{d}f}".replace(".0", "")) if d else f"{v:.0f}"


def _laptime(s: float | None) -> str:
    if not s:
        return L("pas encore de temps", "no time yet")
    m, r = divmod(s, 60)
    return dec(L(f"{int(m)} minute {r:.1f}", f"{int(m)} minute {r:.1f}")) if m else dec(L(f"{r:.1f} secondes", f"{r:.1f} seconds"))


def _tyre_names(idx: list[int]) -> str:
    names = L("avant gauche|avant droit|arrière gauche|arrière droit", "front left|front right|rear left|rear right").split("|")
    return ", ".join(names[i] for i in idx)


# --------------------------------------------------------------------- sujets
def fuel(s: Snapshot, p: Plan) -> str:
    now = _pit_now_answer(s, p)
    if now:
        return now
    q = _f(s.fuel, 0)
    out = pick(
        "a_fuel",
        [
            (f"Il te reste {q} litres.", f"You have {q} litres left."),
            (f"{q} litres dans le réservoir.", f"{q} litres in the tank."),
            (f"Côté essence, tu as {q} litres.", f"Fuel-wise, you've got {q} litres."),
        ],
    )
    if p.fuel_per_lap:
        c, n = _f(p.fuel_per_lap), _f(s.fuel / p.fuel_per_lap)
        out += " " + pick(
            "a_fuel2",
            [
                (f"Tu consommes {c} par tour, ça fait {n} tours d'essence.", f"You're using {c} a lap, that's {n} laps of fuel."),
                (f"À {c} litres par tour, tu tiens {n} tours.", f"At {c} litres a lap, you can do {n} laps."),
                (f"Ça te laisse {n} tours, avec une conso de {c} par tour.", f"That gives you {n} laps, using {c} a lap."),
            ],
        )
    else:
        out += L(
            " J'ai besoin d'encore un ou deux tours propres pour calculer la conso.",
            " I need one or two more clean laps to work out consumption.",
        )
    if p.stops_needed == 0:
        out += " " + pick(
            "a_fuel3",
            [
                ("C'est bon pour aller au bout.", "That's enough to the finish."),
                ("Largement de quoi finir.", "Plenty to make the finish."),
                ("Tu es tranquille jusqu'à l'arrivée.", "You're fine all the way to the flag."),
            ],
        )
    if p.save_per_lap and (p.stops_needed or 0) > 1:
        out += L(
            f" Si tu économises {_f(p.save_per_lap)} litre par tour, on fait un arrêt de moins.",
            f" Save {_f(p.save_per_lap)} litres a lap and we make one stop fewer.",
        )
    elif p.save_per_lap:
        out += L(
            f" Si tu économises {_f(p.save_per_lap)} litre par tour, on évite l'arrêt.",
            f" Save {_f(p.save_per_lap)} litres a lap and we skip the stop.",
        )
    return out


def to_finish(s: Snapshot, p: Plan) -> str:
    """« Il manquera combien d'essence / d'énergie pour finir ? » : le manque, pas juste ce qu'il y a dans le réservoir."""
    if not p.ready or not p.laps_to_finish:
        return L("Je calcule encore, donne-moi un ou deux tours propres.", "Still calculating, give me one or two clean laps.")
    nrg = s.energy is not None and p.energy_per_lap and (p.limited_by == "énergie" or re.search(r"energi", QUESTION_TEXT or ""))
    if nrg:
        need = p.laps_to_finish * p.energy_per_lap - s.energy
        if need <= 0:
            return L(
                f"Rien, tu as assez d'énergie pour finir, avec {_f(-need / p.energy_per_lap)} tour de marge.",
                f"Nothing, you've got enough energy to finish, with {_f(-need / p.energy_per_lap)} laps to spare.",
            )
        out = (
            L("C'est l'énergie virtuelle qui limite, pas l'essence. ", "Virtual energy is the limit, not fuel. ")
            if re.search(r"essence|carbu|litre", QUESTION_TEXT or "")
            else ""
        )
        out += L(
            f"Il te manque environ {_f(need * 100, 0)} % d'énergie pour aller au bout.",
            f"You're about {_f(need * 100, 0)} % energy short of the finish.",
        )
    elif p.fuel_per_lap:
        need = p.laps_to_finish * p.fuel_per_lap - s.fuel
        if need <= 0:
            return L(
                f"Rien, tu as assez d'essence pour finir, avec {_f(-need / p.fuel_per_lap)} tour de marge.",
                f"Nothing, you've got enough fuel to finish, with {_f(-need / p.fuel_per_lap)} laps to spare.",
            )
        out = L(f"Il te manque environ {_f(need, 0)} litres pour aller au bout.", f"You're about {_f(need, 0)} litres short of the finish.")
    else:
        return L(
            "Je n'ai pas encore ta consommation, fais un ou deux tours propres.",
            "I don't have your consumption yet, do one or two clean laps.",
        )
    if p.stops_needed:
        out += " " + pit(s, p)
    return out


def why_strategy(s: Snapshot, p: Plan) -> str:
    """« Pourquoi tu ne fais pas le plein ? » : on explique le choix, on ne change pas le menu (c'est une question)."""
    tail = L(" Si tu veux quand même le plein, dis-moi « fais le plein ».", " If you still want a full tank, say \"fill it up\".")
    if not p.ready:
        return L(
            "Je n'ai pas encore assez de tours pour choisir, je te dis ça dans un ou deux tours.",
            "I don't have enough laps to decide yet, I'll tell you in a lap or two.",
        )
    if (p.stops_needed or 0) >= 2:
        return (
            L(
                f"Parce qu'avec {p.stops_needed} arrêts, chaque ravitaillement est court et la voiture reste légère. "
                "Le plein complet, c'est un arrêt plus long et une voiture plus lourde, pour rien : il faudra s'arrêter quand même.",
                f"Because with {p.stops_needed} stops, each refuel is short and the car stays light. A full tank means a longer "
                "stop and a heavier car for nothing: you'd still have to stop again.",
            )
            + tail
        )
    if p.stops_needed == 1:
        return (
            L(
                "Parce qu'on met juste ce qu'il faut pour finir, avec une marge. Plus, ce serait du temps perdu au stand "
                "et des kilos en trop dans la voiture.",
                "Because we only put in what's needed to finish, with a margin. More would be time lost in the pits "
                "and extra weight in the car.",
            )
            + tail
        )
    return L("Parce que tu as déjà de quoi finir : pas besoin de rentrer.", "Because you already have enough to finish: no need to pit.")


def energy(s: Snapshot, p: Plan) -> str:
    if s.energy is None:
        return L(
            "Pas d'énergie virtuelle sur cette voiture, c'est l'essence qui compte.", "No virtual energy on this car, fuel is what counts."
        )
    out = L(f"Énergie à {_f(s.energy * 100, 0)} %.", f"Energy at {_f(s.energy * 100, 0)} %.")
    if p.energy_per_lap:
        out += L(
            f" {_f(p.energy_per_lap * 100)} % par tour, soit {_f(s.energy / p.energy_per_lap)} tours.",
            f" {_f(p.energy_per_lap * 100)} % a lap, so {_f(s.energy / p.energy_per_lap)} laps.",
        )
    return out


def laps(s: Snapshot, p: Plan) -> str:
    parts = []
    if s.max_laps:
        n = max(0, s.max_laps - s.laps_done)
        parts.append(
            pick(
                "a_laps",
                [
                    (f"Il reste {n} tours.", f"{n} laps to go."),
                    (f"Encore {n} tours.", f"{n} more laps."),
                    (f"Plus que {n} tours avant l'arrivée.", f"Just {n} laps to the finish."),
                ],
            )
        )
    elif s.time_left is not None:
        m = int(s.time_left // 60)
        left = round(p.laps_to_finish) if p.laps_to_finish else None
        if s.time_left <= 0 or (left is not None and left <= 1):
            parts.append(L("C'est le dernier tour, donne tout !", "This is the last lap, give it everything!"))
        elif m < 1:
            parts.append(
                L(f"Moins d'une minute, encore environ {left} tours.", f"Under a minute, about {left} laps to go.")
                if left
                else L("Moins d'une minute.", "Under a minute to go.")
            )
        else:
            parts.append(
                L(f"Il reste {m} minute{'s' if m > 1 else ''}", f"{m} minute{'s' if m > 1 else ''} to go")
                + (L(f", environ {left} tours.", f", about {left} laps.") if left else ".")
            )
    if not parts:
        return L(f"Tu as bouclé {s.laps_done} tours.", f"You've done {s.laps_done} laps.")
    return " ".join(parts)


PIT_NOW = r"\bsi (je|on) (vais|va|rentre|rentrais|allais|passe|passais|m arrete|s arrete|fais|faisais)\b.*\b(stand|stands|box|pit|maintenant)\b|\bif i (pit|box|stop) now\b"


def _pit_now_answer(s: Snapshot, p: Plan) -> str | None:
    """« Si je vais au stand maintenant, est-ce que je peux finir ? » (12/12) : quantité pour un arrêt tout de suite.
    Le menu des stands est réajusté tout seul à l'entrée de la voie des stands."""
    if not re.search(PIT_NOW, LAST_TEXT) or s.session != "course" or not p.ready:
        return None
    fpl, laps = p.fuel_per_lap, p.laps_to_finish
    if not fpl or laps is None:
        return None
    import math

    full = s.fuel_capacity / fpl if s.fuel_capacity else math.inf
    after = 0 if laps + 0.5 <= full else math.ceil((laps + 0.5 - full) / max(full - 0.5, 1.0))
    need = (laps / (1 + after) + 0.5) * fpl
    add = max(0.0, min(need, s.fuel_capacity or need) - s.fuel)
    if add <= 0:
        return L(
            "Tu as déjà assez d'essence pour finir, pas besoin de t'arrêter.", "You already have enough fuel to finish, no need to stop."
        )
    end = (
        L(" et tu finis sans autre arrêt.", " and you finish with no other stop.")
        if after == 0
        else L(
            f" et il faudra encore {after} arrêt{'s' if after > 1 else ''}.",
            f" and you'll need {after} more stop{'s' if after > 1 else ''}.",
        )
    )
    return (
        L(f"Si tu rentres maintenant, on met {add:.0f} litres", f"If you pit now, we put in {add:.0f} litres")
        + end
        + L(" Je règle le menu à l'entrée des stands.", " I'll set the menu at the pit entry.")
    )


def pit(s: Snapshot, p: Plan) -> str:
    now = _pit_now_answer(s, p)
    if now:
        return now
    if s.session != "course":
        return L("On n'est pas en course, pas de stratégie d'arrêt pour l'instant.", "We're not racing, no pit strategy for now.")
    if not p.ready:
        return L("Je calcule encore, donne-moi un ou deux tours propres.", "Still calculating, give me one or two clean laps.")
    if p.stops_needed == 0:
        return pick(
            "a_nopit",
            [
                ("Pas besoin de rentrer, tu as de quoi finir.", "No need to pit, you can make the finish."),
                ("Aucun arrêt prévu, on va au bout comme ça.", "No stop planned, we go to the end like this."),
                ("On ne s'arrête plus, tu as tout ce qu'il faut.", "No more stops, you've got everything you need."),
            ],
        )
    if p.laps_until_box is None or p.box_lap is None:
        when = ""  # juste après un arrêt : le tour du prochain n'est pas encore recalculé
    elif p.laps_until_box <= 1:
        when = L("Box ce tour.", "Box this lap.")
    else:
        b, n = p.box_lap, p.laps_until_box
        when = pick(
            "a_pitwhen",
            [
                (f"Tu rentres à la fin du tour {b}, dans {n} tours.", f"You pit at the end of lap {b}, in {n} laps."),
                (f"Box dans {n} tours, à la fin du tour {b}.", f"Box in {n} laps, end of lap {b}."),
                (f"On t'attend au stand dans {n} tours, tour {b}.", f"We'll see you in the pits in {n} laps, lap {b}."),
            ],
        )
    serv = []
    if p.fuel_to_add is not None and p.energy_target is None:
        serv.append(L(f"{_f(p.fuel_to_add, 0)} litres", f"{_f(p.fuel_to_add, 0)} litres of fuel"))
    if p.energy_target is not None:
        serv.append(L(f"énergie à {_f(p.energy_target * 100, 0)} %", f"energy to {_f(p.energy_target * 100, 0)} %"))
    if p.tyre_compound == "pluie":
        serv.append(L("pneus pluie", "wet tyres"))
    elif p.tyre_compound == "slicks":
        serv.append(L("retour en slicks", "back to slicks"))
    elif p.change_tyres:
        serv.append(L("4 pneus neufs", "four new tyres"))
    elif p.change_tyres is False:
        serv.append(L("on garde les pneus", "we keep the tyres"))
    extra = (
        L(f" Il faudra {p.stops_needed} arrêts au total.", f" {p.stops_needed} stops in total.")
        if p.stops_needed and p.stops_needed > 1
        else ""
    )
    return ((L(f"{when} On met {', '.join(serv)}.", f"{when} {', '.join(serv)}.") + extra) if serv else when + extra).strip()


COLD_TYRE = 55.0  # °C : en dessous, les pneus sont vraiment froids


TYRE_TEMP_Q = r"temperature|\btemp\b|chaud|froid|degre|\bhot\b|\bcold\b|\bwarm"
TYRE_WEAR_Q = r"usure|use\b|uses\b|gomme|reste.*(pneu|gomme)|wear|worn|rubber"


def _four(vals: list, unit: str) -> str:
    """« avant gauche 78, avant droit 74, arrière gauche 72 et arrière droit 70 degrés »"""
    names = L("avant gauche|avant droit|arrière gauche|arrière droit", "front left|front right|rear left|rear right").split("|")
    parts = [f"{names[i]} {_f(v, 0)}" for i, v in enumerate(vals)]
    # en morceaux : « {0} et {1} {2} » n'a pas assez de texte fixe pour être traduit (version turque)
    return f"{', '.join(parts[:3])}{L(' et ', ' and ')}{parts[3]} {unit}"


def tyre_temps(s: Snapshot) -> str | None:
    temps = [x for x in (s.tyre_temp or []) if x and x > -50]
    if len(temps) != 4:
        return None
    out = _four(temps, L("degrés", "degrees"))
    out = out[0].upper() + out[1:] + "."
    opt = getattr(s, "tyre_opt", None)
    avg = sum(temps) / 4
    if avg < COLD_TYRE:
        out += L(" Encore froids.", " Still cold.")
    elif opt and max(temps) > opt + 15:
        out += L(f" Trop chaud, l'idéal est vers {_f(opt, 0)}.", f" Too hot, ideal is around {_f(opt, 0)}.")
    return out


def tyre_wear(s: Snapshot, p: Plan) -> str | None:
    if getattr(s, "game", "lmu") == "acevo":
        return L("Ce jeu ne me donne pas l'usure des pneus.", "This game doesn't give me tyre wear.")
    wear = [w * 100 for w in s.tyre_wear]
    if not any(wear):
        return None
    out = _four(wear, "%")
    out = L("Il reste ", "Rubber left: ") + out + "."
    if p.tyre_laps_left is not None:
        out += L(f" Encore environ {_f(p.tyre_laps_left, 0)} tours.", f" About {_f(p.tyre_laps_left, 0)} more laps.")
    return out


def tyres(s: Snapshot, p: Plan) -> str:
    # 20/12 (un pilote) : « température des pneus » -> les 4 températures, « usure » -> les 4 usures
    t = LAST_TEXT
    ask_temp, ask_wear = bool(re.search(TYRE_TEMP_Q, t)), bool(re.search(TYRE_WEAR_Q, t))
    flats = [i for i, f in enumerate(getattr(s, "flat", []) or []) if f]
    if ask_temp != ask_wear:
        ans = tyre_temps(s) if ask_temp else tyre_wear(s, p)
        if ans:
            if flats:
                ans = L(f"Crevaison {_tyre_names(flats)} ! ", f"Puncture {_tyre_names(flats)}! ") + ans
            return ans
    out = []
    flats = [i for i, f in enumerate(getattr(s, "flat", []) or []) if f]
    if flats:
        out.append(L(f"Crevaison {_tyre_names(flats)} ! Rentre au stand doucement.", f"Puncture {_tyre_names(flats)}! Bring it in slowly."))
    wear = [w * 100 for w in s.tyre_wear]  # LMU : 100 % = pneu neuf
    if getattr(s, "game", "lmu") == "iracing":
        out.append(L("iRacing ne donne l'état des pneus qu'au stand.", "iRacing only gives tyre condition in the pits."))
    if getattr(s, "game", "lmu") == "acevo" or (getattr(s, "game", "lmu") == "ac1" and not getattr(s, "wear_ok", False)):
        wear = []  # AC EVO ne donne pas l'usure : ne pas dire « comme neufs »
        out.append(L("Ce jeu ne me donne pas l'usure des pneus.", "This game doesn't give me tyre wear."))
    if any(wear):
        avg = sum(wear) / 4
        worst = min(range(4), key=lambda i: wear[i])
        state = (
            L("Ils sont comme neufs", "They're like new")
            if avg >= 95
            else L("Ils sont en bon état", "They're in good shape")
            if avg >= 80
            else L("Ils commencent à s'user", "They're starting to wear")
            if avg >= 60
            else L("Ils sont bien usés", "They're well worn")
            if avg >= 40
            else L("Ils sont très usés, pense à les changer", "They're very worn, think about changing them")
        )
        out.append(
            L(
                f"{state} : il reste {_f(avg, 0)} % de gomme en moyenne, le plus usé c'est l'{_tyre_names([worst])} à {_f(wear[worst], 0)} %.",
                f"{state}: {_f(avg, 0)} % of rubber left on average, the most worn is the {_tyre_names([worst])} at {_f(wear[worst], 0)} %.",
            )
        )
    if p.tyre_laps_left is not None:
        out.append(
            L(
                f"Encore environ {_f(p.tyre_laps_left, 0)} tours avant qu'ils soient vraiment usés.",
                f"About {_f(p.tyre_laps_left, 0)} more laps before they're really worn.",
            )
        )
    temps = [x for x in (s.tyre_temp or []) if x and x > -50]
    opt = getattr(s, "tyre_opt", None)
    if len(temps) == 4:
        avg_t = sum(temps) / 4
        if opt:
            # la « température idéale » de LMU (~90 °C) n'est pas atteinte en roulage normal (69 °C en GT3,
            # comme dans le jeu) : on ne parle de pneus froids que s'ils le sont vraiment
            if avg_t < COLD_TYRE:
                out.append(L(f"Ils sont encore froids : {_f(avg_t, 0)} degrés.", f"They're still cold: {_f(avg_t, 0)} degrees."))
            elif avg_t > opt + 15:
                out.append(
                    L(
                        f"Ils sont trop chauds : {_f(avg_t, 0)} degrés, l'idéal est vers {_f(opt, 0)}. Ménage-les un peu.",
                        f"They're too hot: {_f(avg_t, 0)} degrees, ideal is around {_f(opt, 0)}. Look after them a bit.",
                    )
                )
            else:
                out.append(L(f"Bonne température, {_f(avg_t, 0)} degrés.", f"Good temperature, {_f(avg_t, 0)} degrees."))
        else:
            out.append(L(f"Températures autour de {_f(avg_t, 0)} degrés.", f"Temperatures around {_f(avg_t, 0)} degrees."))
        front, rear = (temps[0] + temps[1]) / 2, (temps[2] + temps[3]) / 2
        if abs(front - rear) > 12:
            hot = L("l'avant", "the fronts") if front > rear else L("l'arrière", "the rears")
            out.append(
                L(
                    f"{hot.capitalize()} chauffe plus, de {_f(abs(front - rear), 0)} degrés.",
                    f"{hot.capitalize()} {'are' if True else 'is'} running {_f(abs(front - rear), 0)} degrees hotter.",
                )
            )
    if not out:
        return L("Je n'arrive pas à lire tes pneus pour l'instant.", "I can't read your tyres right now.")
    return " ".join(out)


def _sec(g: float) -> str:
    return L(f"{_f(g)} seconde{'s' if g >= 2 else ''}", f"{_f(g)} second{'s' if g != 1 else ''}")


def team_answer(t: str, tm: dict) -> str | None:
    """Mode équipier : ce n'est pas toi qui roules, on répond sur ta voiture d'équipe (classement seulement)."""
    from alerts import _driver

    who = _driver(tm.get("driver")) or L("ton équipier", "your teammate")

    def lapf(x):
        return _laptime(x) if x else "–"

    pos = L(f"P{tm['cpos']} dans sa catégorie", f"P{tm['cpos']} in class")
    parts = []
    if re.search(r"relais|stint|depuis combien|combien de tours (il|elle) (a|fait)|since (the|his|her) stop", t):
        n = tm.get("stint_laps")
        if n is not None:
            return L(
                f"{who} a fait {n} tour{'s' if n > 1 else ''} depuis son dernier arrêt.",
                f"{who} has done {n} lap{'s' if n != 1 else ''} since the last stop.",
            )
    if re.search(r"secteur|sector", t) and tm.get("sectors"):
        a, b, c = (dec(f"{x:.1f}") for x in tm["sectors"])
        return L(f"Dernier tour de {who} : secteurs {a}, {b} et {c}.", f"{who}'s last lap: sectors {a}, {b} and {c}.")
    if re.search(r"pneu|tyre|tire|gomme", t) and tm.get("compound"):
        return L(
            f"{who} roule en pneus {tm['compound']}. L'usure, le jeu ne me la donne pas pour ta voiture d'équipe.",
            f"{who} is on {tm['compound']} tyres. The game doesn't give me the wear for your team car.",
        )
    if re.search(r"ecart|gap|devant|derriere|ahead|behind", t):
        a, b = tm.get("ahead"), tm.get("behind")
        if a and a.get("gap") is not None:
            parts.append(
                L(
                    f"à {_sec(a['gap'])} de P{a['cpos']} {_driver(a['name'])} devant".strip(),
                    f"{_sec(a['gap'])} to P{a['cpos']} {_driver(a['name'])} ahead".strip(),
                )
            )
        if b and b.get("gap") is not None:
            parts.append(
                L(
                    f"{_sec(b['gap'])} d'avance sur P{b['cpos']} {_driver(b['name'])}".strip(),
                    f"{_sec(b['gap'])} over P{b['cpos']} {_driver(b['name'])} behind".strip(),
                )
            )
        out = L(f"{who} est {pos}", f"{who} is {pos}") + (", " + ", ".join(parts) + "." if parts else ".")
        return re.sub(r" {2,}", " ", out)
    if re.search(r"reste|temps restant|time left|fin", t) and tm.get("time_left"):
        m = int(tm["time_left"] // 60)
        return L(
            f"Il reste {m // 60} h {m % 60:02d}." if m >= 60 else f"Il reste {m} minutes.",
            f"{m // 60} h {m % 60:02d} to go." if m >= 60 else f"{m} minutes to go.",
        )
    if re.search(r"temps|chrono|tour|lap|rythme|pace|tourne", t):
        return L(
            f"{who} : dernier tour {lapf(tm.get('last'))}, meilleur {lapf(tm.get('best'))}, {tm.get('laps', 0)} tours.",
            f"{who}: last lap {lapf(tm.get('last'))}, best {lapf(tm.get('best'))}, {tm.get('laps', 0)} laps.",
        )
    if re.search(r"arret|stand|box|pit", t):
        return L(
            f"{tm.get('stops', 0)} arrêt(s) pour l'instant." + (" Il est aux stands en ce moment." if tm.get("pits") else ""),
            f"{tm.get('stops', 0)} stop(s) so far." + (" In the pits right now." if tm.get("pits") else ""),
        )
    if re.search(r"position|place|classement|ou en est|il est ou|elle est ou|qui roule|qui conduit|ca va|point|status|ou on en est", t):
        return L(
            f"C'est {who} qui roule, {pos}, {tm.get('laps', 0)} tours, dernier tour {lapf(tm.get('last'))}.",
            f"{who} is driving, {pos}, {tm.get('laps', 0)} laps, last lap {lapf(tm.get('last'))}.",
        )
    if re.search(r"essence|carbu|fuel|energie|pneu|tyre|tire", t):
        return L(
            "Quand c'est ton équipier qui roule, le jeu ne me donne ni l'essence ni l'usure des pneus de la voiture. "
            "Je peux te dire la position, les écarts, ses temps, ses arrêts, son relais et ses pneus.",
            "When your teammate drives, the game doesn't give me the car's fuel or tyre wear. "
            "I can tell you the position, gaps, lap times, stops, stint and tyres.",
        )
    return None


def _nm(car) -> str:
    """« P5 Dupont » pour la voiture devant / derrière (nom de famille), rien si le jeu ne donne pas le nom."""
    if not car:
        return ""
    try:
        from alerts import _driver

        who = _driver(car.get("name"))
    except Exception:
        who = ""
    place = car.get("cpos") or car.get("place")
    return (f"P{place} {who}" if place else who) if who else ""


def _best_gaps(s: Snapshot, front: bool, back: bool) -> str:
    """Essais et qualif : l'écart au meilleur tour de la voiture devant / derrière au classement."""
    mine = s.best_lap

    def best_of(car):
        if not car:
            return None
        r = next((x for x in s.rivals if x.get("cpos") == car.get("cpos")), None)
        return (r or car).get("best")

    parts = []
    for side, car in (("ahead", s.ahead), ("behind", s.behind)):
        if (side == "ahead" and back and not front) or (side == "behind" and front and not back):
            continue
        his = best_of(car)
        if not car or not his:
            continue
        n = _nm(car) or (L("la voiture devant", "the car ahead") if side == "ahead" else L("la voiture derrière", "the car behind"))
        if not mine:
            parts.append(L(f"{n} a fait {_laptime(his)}", f"{n} did {_laptime(his)}"))
            continue
        d = his - mine
        if abs(d) < 0.05:
            parts.append(L(f"{n} a le même temps que toi", f"{n} has the same time as you"))
        elif d < 0:
            parts.append(L(f"{n} est {_sec(-d)} plus rapide", f"{n} is {_sec(-d)} quicker"))
        else:
            parts.append(L(f"{n} est {_sec(d)} plus lent", f"{n} is {_sec(d)} slower"))
    if not parts:
        return L(
            "Hors course, chacun roule de son côté : je compare les meilleurs tours dès que j'en ai.",
            "Outside the race everyone runs on their own: I'll compare best laps as soon as I have them.",
        )
    return L("Au meilleur tour : ", "On best lap: ") + ", ".join(parts) + "."


_REPEAT_FILL = set(
    "repete repeter repetes repetez redis redire redit re peux tu pourrais me le la les l ca ce que qu tu as dit encore "
    "s il te plait stp svp vous oui ok please repeat say that again can you could the it what you said".split()
)


def _asks_repeat(text: str) -> bool:
    """Une phrase de l'ingé qui demande de répéter (« Pas compris, répète ? ») : rien à répéter dedans."""
    return bool(re.search(r"pas compris|pas sur d avoir compris|didn t get that|not sure i got that", _norm(text)))


def _repeat_topic(t: str) -> bool:
    """« répète la température des pneus » : il reste un vrai sujet une fois les mots de « répète » retirés."""
    rest = [w for w in re.findall(r"[a-z]+", t or "") if w not in _REPEAT_FILL]
    return len(rest) >= 1 and len(" ".join(rest)) >= 4


def gaps(s: Snapshot, p: Plan) -> str:
    # écart dans ta catégorie d'abord (celui de LMU est souvent vide), sinon l'écart général
    ga = s.gap_class_ahead if s.gap_class_ahead is not None else s.gap_ahead
    gb = s.gap_class_behind if s.gap_class_behind is not None else s.gap_behind
    t = LAST_TEXT
    front = bool(re.search(r"devant|ahead|in front|attaque|premier|leader|tete|rattrap", t))
    back = bool(re.search(r"derriere|behind|revient|catching|suit", t))
    leader = s.ahead is None and (s.class_position or s.position) == 1
    if s.session in ("essais", "qualif", "warmup"):
        # 30/12 (Kinou, essais en ligne) : « Chapman est à 1108,3 secondes devant » : hors course, chacun roule de son
        # côté, l'écart sur la piste ne veut rien dire. On compare les meilleurs tours.
        return _best_gaps(s, front, back)
    # « il revient / il remonte / je reprends du temps ? » : on répond avec l'évolution de l'écart
    if re.search(
        r"rattrap|remont|revien|rapproch|mont(e|ent|ant)? fort|fond(s)? sur|reprend|recoll|s eloign|echapp|lache|creuse|catching|closing|pulling",
        t,
    ):
        try:
            from alerts import GapTrend, _dix

            tr = GapTrend.LAST
        except Exception:
            tr = None
        side = "behind" if (back and not front) or (not front and re.search(r"remont|revien|rapproch|mont", t)) else "ahead"
        r = tr.trend(side) if tr else None
        if r:
            rate, gap, place = r
            who = f"P{place}" if place else L("la voiture", "the car")
            if side == "behind":
                if rate < -0.05:
                    n = int(gap / -rate) + 1
                    return L(
                        f"Oui, {who} revient de {_dix(rate)} par tour. Il est à {_sec(gap)}, sur toi dans {n} tour{'s' if n > 1 else ''} à ce rythme.",
                        f"Yes, {who} is closing by {_dix(rate)} a lap. He's {_sec(gap)} back, on you in {n} lap{'s' if n > 1 else ''} at this pace.",
                    )
                if rate > 0.05:
                    return L(
                        f"Non, tu creuses : tu prends {_dix(rate)} par tour à {who}, il est à {_sec(gap)}.",
                        f"No, you're pulling away: {_dix(rate)} a lap on {who}, he's {_sec(gap)} back.",
                    )
                return L(f"L'écart est stable avec {who}, à {_sec(gap)}.", f"The gap to {who} is stable, {_sec(gap)}.")
            if rate < -0.05:
                n = int(gap / -rate) + 1
                return L(
                    f"Oui, tu reprends {_dix(rate)} par tour à {who}. Il est à {_sec(gap)}, dans ses roues dans {n} tour{'s' if n > 1 else ''}.",
                    f"Yes, you're gaining {_dix(rate)} a lap on {who}. He's {_sec(gap)} ahead, on his gearbox in {n} lap{'s' if n > 1 else ''}.",
                )
            if rate > 0.05:
                return L(
                    f"Non, {who} s'éloigne de {_dix(rate)} par tour, il est à {_sec(gap)}.",
                    f"No, {who} is pulling away by {_dix(rate)} a lap, {_sec(gap)} ahead.",
                )
            return L(f"L'écart est stable avec {who}, à {_sec(gap)}.", f"The gap to {who} is stable, {_sec(gap)}.")
    if front and not back:
        if ga is not None:
            n = _nm(s.ahead)
            return L(f"{n or 'La voiture devant'} est à {_sec(ga)} devant.", f"{n or 'The car ahead'} is {_sec(ga)} up the road.")
        if leader:
            return L("Tu es en tête, il n'y a personne devant toi.", "You're leading, there's nobody ahead.")
        return L(
            "Je n'arrive pas à lire l'écart avec la voiture devant pour l'instant.", "I can't read the gap to the car ahead right now."
        )
    if back and not front:
        if gb is not None:
            n = _nm(s.behind)
            return L(f"{n or 'La voiture derrière'} est à {_sec(gb)} derrière.", f"{n or 'The car behind'} is {_sec(gb)} back.")
        return L("Personne derrière toi pour l'instant.", "Nobody behind you right now.")
    parts = []
    if ga is not None:
        n = _nm(s.ahead)
        parts.append(L(f"{_sec(ga)} devant" + (f" sur {n}" if n else ""), f"{_sec(ga)} ahead" + (f" to {n}" if n else "")))
    elif leader:
        parts.append(L("tu es en tête", "you're leading"))
    if gb is not None:
        n = _nm(s.behind)
        parts.append(L(f"{_sec(gb)} derrière" + (f" avec {n}" if n else ""), f"{_sec(gb)} behind" + (f" to {n}" if n else "")))
    if not parts:
        return L("Personne de proche autour de toi.", "Nobody close around you.")
    return L("Écart : ", "Gaps: ") + ", ".join(parts) + "."


def _damage_report(s: Snapshot) -> str:
    """Dégâts lus dans LMU (aéro, suspensions), en pourcentage. Vide si rien ou si le jeu ne répond pas.
    12/12 : un pilote a demandé « mon triangle est cassé à combien de % ? » juste après « aéro endommagé à 10 % »,
    et Apex répondait « la voiture va bien »."""
    body = ""
    try:  # 20/12 (pilote) : où la voiture est touchée et son état en %, pour tous les jeux
        from overlays import damage_pct, damage_where, damage_zones

        z = damage_zones(s)
        if any(z):
            body = L(
                f"carrosserie touchée : {damage_where(z)}, voiture à {damage_pct(z)} %",
                f"bodywork hit: {damage_where(z)}, car at {damage_pct(z)} %",
            )
    except Exception:
        body = ""
    if getattr(s, "game", "lmu") != "lmu":
        return body
    try:
        import pitmenu

        _st, j = pitmenu._req("GET", "/rest/garage/UIScreen/RepairAndRefuel")
        w = (j or {}).get("wearables") or {}
    except Exception:
        return body
    parts = [body] if body else []
    aero = (w.get("body") or {}).get("aero")
    if isinstance(aero, (int, float)) and aero >= 0.01:
        parts.append(L(f"aéro abîmé à {min(aero, 1) * 100:.0f} %", f"aero damaged {min(aero, 1) * 100:.0f} %"))
    from alerts import WHEEL_NAME

    for i, v in enumerate((w.get("suspension") or [])[:4]):
        if isinstance(v, (int, float)) and v >= 0.01:
            parts.append(L(f"suspension {WHEEL_NAME(i)} à {min(v, 1) * 100:.0f} %", f"{WHEEL_NAME(i)} suspension {min(v, 1) * 100:.0f} %"))
    return ", ".join(parts)


def repairs(s: Snapshot, p: Plan) -> str:
    rep = _damage_report(s)
    if rep and not s.no_repair and not s.repair:
        return L(
            f"Dégâts : {rep}. Pas assez pour réparer, mais ça peut te coûter un peu de temps au tour. "
            "Dis « on répare » si tu veux réparer au prochain arrêt.",
            f"Damage: {rep}. Not enough to repair, but it may cost you a bit of lap time. Say \"repair it\" if you want a fix at the next stop.",
        )
    if rep and s.repair:
        return L(
            f"Dégâts : {rep}. Je prévois les réparations au prochain arrêt. Dis « pas de réparation » si tu n'en veux pas.",
            f"Damage: {rep}. I'm planning repairs at the next stop. Say \"no repairs\" if you don't want them.",
        )
    if s.no_repair:
        return L(
            "Tu m'as demandé de ne pas réparer : au prochain arrêt, on ne touche pas à la voiture.",
            "You asked for no repairs: we won't touch the car at the next stop.",
        )
    if s.repair:
        return L(
            "Oui, la voiture est abîmée : je prévois les réparations au prochain arrêt. Dis « pas de réparation » si tu n'en veux pas.",
            "Yes, the car is damaged: I'm planning repairs at the next stop. Say \"no repairs\" if you don't want them.",
        )
    return pick(
        "a_norep",
        [
            ("Pas de dégâts importants, pas besoin de réparer.", "No significant damage, no need for repairs."),
            ("La voiture va bien, rien à réparer.", "The car looks fine, nothing to fix."),
            ("Je ne vois pas de dégâts sérieux, on ne répare pas.", "No serious damage on my side, no repairs needed."),
        ],
    )


def position(s: Snapshot, p: Plan) -> str:
    out = pick(
        "a_pos",
        [
            (f"Tu es P{s.position}", f"You're P{s.position}"),
            (f"Tu roules P{s.position}", f"You're running P{s.position}"),
            (f"Position : P{s.position}", f"Position: P{s.position}"),
        ],
    )
    if s.class_position and s.class_position != s.position:
        out += L(f", P{s.class_position} dans ta catégorie", f", P{s.class_position} in class")
    return out + "."


def _forecast_text(fc: list, now: float, total: float | None, label: str) -> str:
    """Résumé des prévisions : pluie prévue (quand, combien) ou temps sec."""
    ahead = [n for n in fc if n["at"] >= now - 0.01]
    if not ahead:
        return ""
    wet = [n for n in ahead if n["rain"] >= 0.3]
    if not wet:
        return L(f"{label} : pas de pluie prévue.", f"{label}: no rain expected.")
    n = max(wet, key=lambda x: x["rain"])
    names = L(
        "dégagé|quelques nuages|nuageux|couvert|très couvert|bruine|pluie légère|pluie|forte pluie|orage|déluge",
        "clear|few clouds|cloudy|overcast|heavy overcast|drizzle|light rain|rain|heavy rain|storm|downpour",
    ).split("|")
    sky = names[n["sky"]] if 0 <= n["sky"] < len(names) else ""
    when = ""
    if total:
        mins = (n["at"] - now) * total / 60
        when = L(" maintenant", " now") if mins < 2 else L(f" dans environ {int(mins)} minutes", f" in about {int(mins)} minutes")
    else:
        when = L(
            *[
                (" au départ", " at the start"),
                (" au premier quart", " at the first quarter"),
                (" à mi-séance", " at half distance"),
                (" au troisième quart", " at the third quarter"),
                (" vers la fin", " near the end"),
            ][min(4, round(n['at'] * 4))]
        )
    return L(
        f"{label} : risque de pluie {_f(n['rain'] * 100, 0)} %{when}{', ' + sky if sky else ''}.",
        f"{label}: {_f(n['rain'] * 100, 0)} % chance of rain{when}{', ' + sky if sky else ''}.",
    )


def forecast_answer(t: str, s: Snapshot, live: bool = True) -> str:
    """« Il va pleuvoir ? », « la météo pour la course ? », « c'est pour les qualifs ou la course ? ».
    live=False (au garage) : pas les prévisions de la séance en cours, qui peuvent dater de la séance d'avant."""
    try:
        from alerts import Weather
    except Exception:
        return ""
    parts = []
    want_q = re.search(r"qualif|calif|kalif|qualy|qualifying", t)
    want_r = re.search(r"\bcourse\b|\brace\b", t)
    cur = Weather.LAST.forecast if (live and Weather.LAST) else []
    if cur and not (want_q or want_r):
        total = (s.elapsed + s.time_left) if s.time_left else None
        now = s.elapsed / total if total else 0.0
        parts.append(_forecast_text(cur, now, total, L("Pour cette séance", "This session")))
    if want_q:
        parts.append(_forecast_text(Weather.session_forecast("QUALIFY"), 0.0, None, L("Pour les qualifs", "Qualifying")))
    if want_r or (not parts and not want_q):
        parts.append(_forecast_text(Weather.session_forecast("RACE"), 0.0, None, L("Pour la course", "The race")))
    return " ".join(x for x in parts if x)


def weather(s: Snapshot, p: Plan) -> str:
    out = L(
        f"{p.weather or 'Sec'}. Air {_f(s.air_temp, 0)} degrés, piste {_f(s.track_temp, 0)}.",
        f"{p.weather or 'Dry'}. Air {_f(s.air_temp, 0)} degrees, track {_f(s.track_temp, 0)}.",
    )
    if getattr(s, "game", "lmu") != "lmu":
        if re.search(r"pleuv|pluie|prevu|prevision|va (faire|y avoir)|forecast|later|rain", LAST_TEXT):
            out += L(
                " Dans ce jeu, je n'ai pas les prévisions de pluie, mais je te préviens si la piste change de température.",
                " In this game I don't get the rain forecast, but I'll tell you if the track temperature changes.",
            )
        return out
    if re.search(
        r"pleuv|pluie|prevu|prevision|va (faire|y avoir)|course|qualif|calif|tout a l heure|plus tard|forecast|later|rain|qualy", LAST_TEXT
    ):
        fc = forecast_answer(LAST_TEXT, s)
        if fc:
            out += " " + fc
    if p.tyre_compound == "pluie":
        out += L(" Je te conseille les pneus pluie au prochain arrêt.", " I'd go to wets at the next stop.")
    elif p.tyre_compound == "slicks":
        out += L(" On peut repasser en slicks.", " We can go back to slicks.")
    return out


def weather_garage(s: Snapshot, p: Plan) -> str | None:
    """Au garage (23/12, tuto : « quelle météo » répondait « monte dans la voiture ») : le jeu donne déjà la météo de
    la séance et LMU les prévisions, avant même de rouler. None si le jeu ne donne encore rien (menus)."""
    if not getattr(s, "connected", False) or not (s.air_temp or s.track_temp):
        return None
    out = L(
        f"{p.weather or 'Sec'}. Air {_f(s.air_temp, 0)} degrés, piste {_f(s.track_temp, 0)}.",
        f"{p.weather or 'Dry'}. Air {_f(s.air_temp, 0)} degrees, track {_f(s.track_temp, 0)}.",
    )
    if getattr(s, "game", "lmu") == "lmu":
        fc = forecast_answer(LAST_TEXT, s, live=False)  # au garage, toujours les prévisions (c'est le moment de choisir)
        if fc:
            out += " " + fc
    return out


def laptimes(s: Snapshot, p: Plan) -> str:
    if not s.best_lap or not s.last_lap:
        if s.last_lap or s.best_lap:  # 27/12 : « meilleur en pas encore de temps »
            t = s.last_lap or s.best_lap
            return L(f"Dernier tour en {_laptime(t)}.", f"Last lap {_laptime(t)}.")
        return L("Pas encore de tour chronométré.", "No timed lap yet.")
    return L(
        f"Dernier tour en {_laptime(s.last_lap)}, meilleur en {_laptime(s.best_lap)}.",
        f"Last lap {_laptime(s.last_lap)}, best {_laptime(s.best_lap)}.",
    )


def status(s: Snapshot, p: Plan) -> str:
    return " ".join([position(s, p), laps(s, p), pit(s, p)])


def repair_time(s: Snapshot, p: Plan) -> str:
    """« Combien de temps pour réparer ? » : temps donnés par LMU (équipe de stand de ta voiture).
    Seulement quand on le demande (pas d'annonce automatique : Laurent ne veut pas surcharger la radio)."""
    if getattr(s, "game", "lmu") != "lmu":
        return L(
            "Le jeu ne me donne pas les temps de réparation ici, seulement dans Le Mans Ultimate.",
            "The game doesn't give me repair times here, only in Le Mans Ultimate.",
        )
    damaged = s.repair or s.repair_all or any(d for d in (s.dents or []))
    if not damaged:
        return L("Pas de dégâts à réparer pour l'instant.", "No damage to repair right now.")
    try:
        import pitmenu

        st, j = pitmenu._req("GET", "/rest/garage/UIScreen/RepairAndRefuel")
        times = (j.get("pitStopTimes") or {}).get("times") or {}
        stop = float((j.get("pitStopLength") or {}).get("timeInSeconds") or 0)
        dmg = next((it for it in (j.get("pitMenu") or {}).get("pitMenu", []) if it.get("PMC Value") == pitmenu.DAMAGE), None)
    except Exception:
        return L(
            "Je n'arrive pas à lire les temps du stand dans le jeu pour l'instant.", "I can't read the pit times from the game right now."
        )
    full = bool(s.repair_all)
    rep = float(times.get("FixAllDamage" if full else "FixAeroDamage") or 0)
    if rep <= 0:
        return L("Le jeu ne m'indique pas de temps de réparation pour cette voiture.", "The game gives no repair time for this car.")
    what = L("tout réparer", "a full repair") if full else L("réparer la carrosserie", "a bodywork repair")
    chosen = ""
    if dmg:
        try:
            chosen = str(dmg["settings"][dmg.get("currentSetting", 0)]["text"]).lower()
        except Exception:
            chosen = ""
    planned = ("répar" in chosen or "repair" in chosen or "fix" in chosen) and not any(n in chosen for n in ("ne pas", "not", "no "))
    msg = L(
        f"Pour {what}, compte jusqu'à {round(rep)} secondes au stand.", f"{what.capitalize()} takes up to {round(rep)} seconds in the pits."
    )
    if stop > 0:
        msg += " " + (
            L(
                f"Avec le menu actuel, le jeu estime l'arrêt complet à {round(stop)} secondes.",
                f"With the current menu, the game estimates the full stop at {round(stop)} seconds.",
            )
            if planned
            else L(
                f"Sans réparation, le jeu estime l'arrêt à {round(stop)} secondes.",
                f"Without repairs, the game estimates the stop at {round(stop)} seconds.",
            )
        )
    return msg


def stop_cost(s: Snapshot, p: Plan) -> str:
    """« Combien de temps va me coûter l'arrêt ? » (27/12, joueur : Apex répondait le tour d'arrêt).
    Le temps perdu, appris sur les arrêts vus ici, et le temps à l'arrêt estimé par LMU avec le menu actuel."""
    lost = None
    try:
        import tactics

        me = next((c for c in s.cars if c.get("me")), None)
        lost = tactics.PITS.estimate(s, (me or {}).get("cls"))
    except Exception:
        lost = None
    stop = 0.0
    if getattr(s, "game", "lmu") == "lmu":
        try:
            import pitmenu

            _st, j = pitmenu._req("GET", "/rest/garage/UIScreen/RepairAndRefuel")
            stop = float((j.get("pitStopLength") or {}).get("timeInSeconds") or 0)
        except Exception:
            stop = 0.0
    if lost and stop > 0:
        return L(
            f"Un arrêt te coûte environ {round(lost)} secondes en tout, dont {round(stop)} à l'arrêt avec le menu actuel.",
            f"A stop costs you about {round(lost)} seconds in total, {round(stop)} of them stationary with the current menu.",
        )
    if lost:
        return L(f"Un arrêt te coûte environ {round(lost)} secondes en tout.", f"A stop costs you about {round(lost)} seconds in total.")
    if stop > 0:
        return L(
            f"Le jeu estime l'arrêt à {round(stop)} secondes avec le menu actuel, plus le passage dans la voie des stands.",
            f"The game estimates the stop at {round(stop)} seconds with the current menu, plus the pit lane.",
        )
    return L(
        "Je ne connais pas encore le temps perdu au stand ici : je l'apprends sur les premiers arrêts.",
        "I don't know the pit loss here yet: I learn it from the first stops.",
    )


TOPICS = [
    # (mots-clés, fonction)
    (r"essence|des sens|d sens|carbu|fuel|conso|litre|reservoir|jus|gasoil|\bgas\b|petrol|consumption|\btank", fuel),
    (r"energie|batterie|virtuel|energy|battery|virtual", energy),
    (r"stand|\bbox|arret|rentr|\bpit|ravitaill|strateg|\bstop\b|come in", pit),
    (
        r"pneu|pner|peneu|pneumatique|gomme|usure|pression|crev|\betat (des?|de mes|d) ?(neu|peu|pne|ne|nu|beu|meu)\w*|\bpneus?\b|\bdes p?neus?\b|\betat d(u|e|es)\b(?!.*(voiture|caisse|carrosserie|course|jeu de la))|\btyre|\btire|rubber|\bwear|\bpressure",
        tyres,
    ),
    (
        r"ecart|devant|derriere|\bgap|\b(mes |les )?(concurrents|adversaires|rivaux)\b|attaque|rattrap|revient|remont|rapproch|monte fort|montant fort|ahead|behind|in front|catching|closing",
        gaps,
    ),
    (
        r"(?<!p)repar(?!ti)|degat|degare|dommage|abime|casse|etat (de |d |est )?(la|ma) (voiture|caisse|bagnole)|(voiture|caisse|bagnole) (est )?(en|dans) quel etat|comment (va|est) (la|ma) (voiture|caisse)|damage|repair",
        repairs,
    ),
    (
        r"position|place|classement|placement|cassement|quelle p\b|combien ?t?i?eme|combien siam|combien.*(je suis|suis je)|je suis ou\b|where am i|what p\b",
        position,
    ),
    (
        r"meteo|pluie|pleut|pleuvoir|mouill|humid|sec\b|temperature (de (la )?pistes?|pistes?|de l air|exterieur)|\btemp(erature)? (de (la )?)?pistes?\b|nuage|quel temps|temps qu il fait|temps il fait|sous la pluie|a la pluie|qualif|calif|weather|\brain|\bwet\b|\bdry\b|cloud",
        weather,
    ),
    (
        r"chrono|dernier tour|meilleur tour|temps au tour|mon tour|rythme|regularite|regulier|constance|tourne en|je tourne|lap time|last lap|best lap|\bpace\b",
        laptimes,
    ),
    (
        r"combien de tour|combien de toi\b|tours restant|reste.*tour|temps restant|reste.*minute|reste combien de temps|combien de temps.*reste|combien de temps (de|d) (la )?course|temps de course|duree de (la )?course|\bfin\b|arrivee|damier|how many laps|laps (left|to go|remaining)|time (left|remaining)|finish",
        laps,
    ),
    (
        r"point complet|fais (moi )?le point|\ble point\b|situation|resume|tout va|comment ca va|ca donne quoi|ca se passe|recap|update|summary|how are we|status|how s it going",
        status,
    ),
]


LAPTIMES = None  # branché par app.py
BEHAVIOR = None
SETUP_AFTER = None  # branché par app.py : conseil setup de la séance terminée (au garage, après tes tours)
REFLAP = None
PIT_ACTION = None  # fonction appelée pour régler le menu des stands
REPAIR_SET = None  # fonction(True/False) : réparer ou pas au prochain arrêt ; renvoie True si le menu est re-réglé
LAST_TEXT = ""  # dernière question (normalisée), pour savoir si on parle de devant ou de derrière


def pit_command(s: Snapshot, p: Plan) -> str:
    if getattr(s, "game", "lmu") != "lmu":
        out = L(
            "Je ne peux pas régler le menu des stands dans ce jeu, fais-le dans le jeu. ",
            "I can't set the pit menu in this game, do it in the game. ",
        )
        return out + pit(s, p)
    if PIT_ACTION is None:
        return L("Je ne peux pas régler le stand pour l'instant.", "I can't set the pit menu right now.")
    PIT_ACTION()
    return L("Je règle le menu des stands.", "Setting up the pit menu.")


QUESTION_TEXT = ""
# le pilote décrit ce qu'il ressent : on le croit, même si les mesures ne le montrent pas (encore)
FEEL_OVER = r"perd\w* (l |de l )?arriere|glisse.{0,20}arriere|arriere.{0,15}(glisse|decroche|part|chasse|instable|lache)|chass|decroch|instable|nerveuse|survir|sur virage|tete a queue|loose|oversteer|snap|rear (is )?(sliding|stepping|unstable)"
FEEL_UNDER = r"perd\w* (l |de l )?avant|sous vir|sousvir|tourne pas|pousse|elargi|train avant|l avant (glisse|part|decroche|ne tient)|understeer|won t turn|doesn t turn|plows"

FEEL_ASK = r"\b(tu vois|vois tu|est ce que tu|tu as vu|as tu vu|tu remarques|tu constates|tu detectes|d apres toi|selon toi|do you see|can you see|have you seen)\b"


SETUP_ASK = (
    r"(chang|conseil|modifi|amelior|touch|ajust|propos|regler|faire|ferais).{0,30}\b(setup|reglages?|satope)\b"
    r"|\b(setup|reglages?|satope)\b.{0,30}(chang|conseil|modifi|amelior|touch|ajust|propos)"
    r"|setup advice|(change|improve|adjust).{0,20}setup"
)


SETUP_CREATE = None  # branché par app.py : comme le bouton Créer de l'atelier setup (conseils proposés), renvoie la phrase
# 28/12 (un joueur : « enregistre mon setup », Apex donnait ses conseils et semblait l'avoir fait). « garde ce setup »
# n'en fait pas partie : c'est « on garde ce réglage » (pas de changement)
SETUP_SAVE = (
    r"\b(enregistr|sauvegard|sauve|cree|creer|fabrique|applique|ecri)\w*\b( moi| me| nous)?( le| la| les| mon| ma| mes| ce| ces| un| une| ton| les nouveaux| le nouveau)?"
    r"( nouveaux?| nouvelles?)? (setup|reglages?|satope|set up)\b"
    r"|\b(save|create|apply|write|make)( me)?( the| my| a| this| that| new)* (setup|set up)\b"
)


def setup_save(s) -> str:
    """« Enregistre le setup » : au garage, l'atelier écrit son fichier APEX avec les conseils proposés."""
    if getattr(s, "game", "lmu") != "lmu":
        return L(
            "L'atelier setup ne marche que sur Le Mans Ultimate pour l'instant.",
            "The setup workshop only works on Le Mans Ultimate for now.",
        )
    if getattr(s, "on_track", False) and not (getattr(s, "in_pits", False) and getattr(s, "speed", 0) < 1):
        return L(
            "Je le fais au garage : redemande-le-moi une fois rentré, je n'écris pas de setup pendant que tu roules.",
            "I'll do it in the garage: ask me again once you're in, I don't write a setup while you're driving.",
        )
    r = SETUP_CREATE() if SETUP_CREATE else None
    return r or L("Je n'ai rien à changer au setup pour l'instant.", "Nothing to change in the setup for now.")


def setup_after() -> str | None:
    """Au garage : ce que je changerais au setup d'après la séance qui vient de finir (None : pas de tours analysés)."""
    if SETUP_AFTER:
        r = SETUP_AFTER()
        if r:
            return r
    b = BEHAVIOR
    laps = getattr(b, "laps_seen", 0) if b else 0
    if not laps:
        return None
    if laps < 3:
        return L(
            "Je n'ai pas encore assez de tours pour te conseiller un réglage : fais-en au moins trois, puis redemande-moi.",
            "I don't have enough laps yet to suggest a setup change: do at least three, then ask me again.",
        )
    return b.summary()


def behavior(s: Snapshot, p: Plan) -> str:
    if not BEHAVIOR:
        return L("Analyse du comportement indisponible.", "Handling analysis unavailable.")
    t = QUESTION_TEXT or ""
    kind = "survirage" if re.search(FEEL_OVER, t) else "sous-virage" if re.search(FEEL_UNDER, t) else None
    # 15/12 : « est-ce que tu vois du sous-virage ou du survirage ? » est une question, pas un ressenti du pilote
    if kind and (re.search(FEEL_OVER, t) and re.search(FEEL_UNDER, t) or re.search(FEEL_ASK, t)):
        kind = None
    if kind:
        import behavior as _b

        return BEHAVIOR.driver_report(kind, _b.feel_phase(t))
    return BEHAVIOR.summary()


def record(s: Snapshot, p: Plan) -> str:
    return LAPTIMES.record_text(s) if LAPTIMES else L("Pas de chronos enregistrés.", "No lap times recorded.")


def coaching(s: Snapshot, p: Plan) -> str:
    """« Où je peux gagner du temps ? », « analyse mon pilotage »."""
    parts = []
    if REFLAP and REFLAP.ref and REFLAP.last_cmp:
        parts.append(REFLAP.report())
    if REFLAP:
        parts.append(REFLAP.session_text())  # sur toute la séance : le virage qui coûte le plus
    if BEHAVIOR:
        parts.append(BEHAVIOR.summary())
    return " ".join(x for x in parts if x) or L(
        "Fais quelques tours propres, je te dirai ensuite où tu peux gagner du temps.",
        "Do a few clean laps, then I'll tell you where you can gain time.",
    )


def reference(s: Snapshot, p: Plan) -> str:
    return REFLAP.report() if REFLAP else L("Pas de tour de référence.", "No reference lap.")


def sectors(s: Snapshot, p: Plan) -> str:
    if REFLAP and REFLAP.ref and REFLAP.last_cmp:  # « où je perds du temps » : d'abord face à ton meilleur tour
        return " ".join(x for x in (REFLAP.report(), REFLAP.session_text()) if x)
    if not LAPTIMES or not LAPTIMES.last:
        return L("Il me faut un tour complet et valide pour comparer les secteurs.", "I need a full valid lap to compare sectors.")
    t = LAPTIMES.summary()
    return t or L("Pas de voiture à comparer autour de toi pour l'instant.", "No car to compare with around you yet.")


def sectors_ahead(s: Snapshot, p: Plan) -> str:
    t = LAPTIMES.summary("ahead") if LAPTIMES else ""
    return t or L("Pas de comparaison possible avec la voiture devant pour l'instant.", "Can't compare with the car ahead yet.")


def sectors_behind(s: Snapshot, p: Plan) -> str:
    t = LAPTIMES.summary("behind") if LAPTIMES else ""
    return t or L("Pas de comparaison possible avec la voiture derrière pour l'instant.", "Can't compare with the car behind yet.")


def penalty(s: Snapshot, p: Plan) -> str:
    if not s.penalties:
        return L("Aucune pénalité en cours.", "No penalty pending.")
    try:
        from tactics import penalty_how

        how = penalty_how()
    except Exception:
        how = ""
    if how:
        return L(
            f"Tu as {s.penalties} pénalité{'s' if s.penalties > 1 else ''} à purger. {how}",
            f"You have {s.penalties} penalt{'ies' if s.penalties > 1 else 'y'} to serve. {how}",
        )
    return L(
        f"Tu as {s.penalties} pénalité{'s' if s.penalties > 1 else ''} à purger aux stands. Regarde l'écran pour le type.",
        f"You have {s.penalties} penalt{'ies' if s.penalties > 1 else 'y'} to serve in the pits. Check the screen for the type.",
    )


def car_fine(s: Snapshot, p: Plan) -> str:
    """« La voiture est stable » (22/12, réponse à « un souci avec la voiture ? ») : on garde le réglage."""
    return L("Parfait, alors on garde ce réglage. Dis-moi si ça change.", "Great, then we keep this setup. Tell me if it changes.")


TOPICS[:0] = [
    (
        r"^(la |ma |notre )?(voiture|caisse|bagnole|elle) (est|reste|va) (bien |tres |super |plutot |assez )?(stable|bien|equilibree|saine|parfaite?|nickel)\b|^(pas de|aucun) (souci|probleme)|^tout va bien|^(the )?car (is|feels) (stable|good|fine|great|balanced)|^no (problem|issue)s?\b",
        car_fine,
    ),
    (
        r"(manque|manquer|manquera|manquerait|faut il|faudra|faudrait|besoin|il me faut).{0,40}(finir|jusqu a la fin|aller au bout|l arrivee|la fin de la course)",
        to_finish,
    ),
    (r"penalit|drive through|stop (and|n|et) go|penalty", penalty),
    (
        r"(prepare|regle|regule|mets|programme|set up|setup the|program).*(stand|arret|box|menu|pit|stop)|(stand|arret).*(prepare|regle)|prepare (moi )?(l arret|tout|la re)|je rentre (ce tour|au stand|maintenant|ce tout)|box this lap|i m pitting|pitting this lap",
        pit_command,
    ),
    (
        r"perd\w* (l |de l )?(avant|arriere)|comporte|sous vir|sousvir|survir|equilibr|reglage|setup|conseil|satope|sur virage|plus vite|ameliorer|progresser|glisse|bloqu|patin|tient pas|braqu|tourne pas|ralenti|pousse|lourde|decroche|chasse|instable|nerveuse|freinage|\bje freine\b|freine (trop|tot|tard)|balance|understeer|oversteer|handling|advice|sliding|locking|wheelspin|loose|snap|braking|won t turn",
        behavior,
    ),
    (r"record|meilleur temps (ici|du circuit)|tour ideal|personal best|ideal lap", record),
    (
        r"(secteur|perd|gagne|reprend|compar|plus rapide|plus lent|sector|losing|gaining|faster|slower).*(devant|ahead|in front)|(devant|ahead|in front).*(secteur|perd|gagne|rapide|lent|sector|losing|gaining|faster|slower)",
        sectors_ahead,
    ),
    (
        r"(secteur|perd|gagne|reprend|compar|plus rapide|plus lent|sector|losing|gaining|faster|slower).*(derriere|behind)|(derriere|behind).*(secteur|perd|gagne|rapide|lent|sector|losing|gaining|faster|slower)",
        sectors_behind,
    ),
    (r"secteur|ou je perds?|ou je gagne|perds? du temps|compar|sector|where am i losing|where do i lose", sectors),
]


# ------------------------------------------------------------------ nouvelles questions (1.2.13)
def _last_name(d) -> str:
    return ((d or {}).get("name") or "").split(" ")[-1]


def brakes(s: Snapshot, p: Plan) -> str:
    bt = [b for b in (s.brake_temp or []) if b and b > 0]
    if len(bt) < 4:
        return L("Je n'ai pas la température des freins.", "No brake temperature data.")
    carbon = any(k in (s.car_class or "").upper() for k in ("HYPER", "LMH", "LMDH", "LMP2", "GTE"))
    cold, hot = (400, 1000) if carbon else (300, 750)  # bas de la plage : carbone ~400 °C, acier ~300 °C
    front, rear = (bt[0] + bt[1]) / 2, (bt[2] + bt[3]) / 2
    txt = L(f"Freins à {front:.0f} degrés devant et {rear:.0f} derrière.", f"Brakes at {front:.0f} degrees front and {rear:.0f} rear.")
    m = max(bt)
    if m > hot:
        i = bt.index(m)
        txt += " " + L(
            f"L'{_tyre_names([i])} chauffe beaucoup, ménage les gros freinages ou ouvre les écopes.",
            f"The {_tyre_names([i])} is very hot, ease the big stops or open the ducts.",
        )
    elif max(front, rear) < cold:
        txt += " " + L("Ils sont froids, appuie fort sur les premiers freinages.", "They're cold, brake hard to warm them.")
    else:
        txt += " " + L("C'est dans la bonne fenêtre.", "That's in the window.")
    return txt


def brake_bias(s: Snapshot, p: Plan) -> str:
    """« Mon brake bias est bon ? » : la répartition actuelle, et ce que disent les blocages et l'équilibre au freinage."""
    b = (getattr(s, "car_state", None) or {}).get("bias")
    head = L(f"Répartition à {dec(f'{b:g}')} % sur l'avant.", f"Brake bias at {b}% front.") if b else ""
    beh = BEHAVIOR
    if not beh or getattr(beh, "laps_seen", 0) < 3:
        return (
            head + " " + L("Il me faut encore deux ou trois tours propres pour juger.", "I need two or three more clean laps to judge.")
        ).strip()
    iss = list(getattr(beh, "issues", []) or [])
    lock = [i for i in iss if i.get("kind") == "blocage"]
    front = [i for i in lock if i.get("where") == "avant"]
    rear = [i for i in lock if i.get("where") == "arrière"]
    if len(front) > len(rear):
        tip = L("Tu bloques l'avant au freinage : recule-la d'un demi-point.", "You're locking the fronts: move it back half a point.")
    elif rear:
        tip = L("Tu bloques l'arrière au freinage : avance-la d'un demi-point.", "You're locking the rears: move it forward half a point.")
    elif any(i.get("kind") == "survirage" and i.get("where") == "entrée" for i in iss):
        tip = L(
            "L'arrière bouge à l'entrée des virages : un demi-point vers l'avant le calmera.",
            "The rear moves on corner entry: half a point forward will settle it.",
        )
    elif any(i.get("kind") == "sous-virage" and i.get("where") == "entrée" for i in iss):
        tip = L(
            "Ça sous-vire à l'entrée : un demi-point vers l'arrière aidera la voiture à tourner.",
            "Understeer on entry: half a point back will help it turn in.",
        )
    else:
        tip = L("Elle me paraît bonne : pas de blocage qui se répète.", "Looks good to me: no repeated lock-ups.")
    return (head + " " + tip).strip()


def track_limits(s: Snapshot, p: Plan) -> str:
    k = max(1, int(getattr(s, "tl_per_point", 1) or 1))
    pts, mx = s.tl_steps / k, s.tl_per_penalty / k
    f = lambda x: str(int(x)) if x == int(x) else str(x).replace(".", ",")
    fe = lambda x: str(int(x)) if x == int(x) else str(x)
    if not s.tl_per_penalty:
        return L(
            f"{f(pts)} point{'s' if pts >= 2 else ''} de limites de piste." if s.tl_steps else "Aucun avertissement pour limites de piste.",
            f"{fe(pts)} track limit point{'s' if pts != 1 else ''}." if s.tl_steps else "No track limit warnings.",
        )
    txt = L(f"Limites de piste : {f(pts)} point{'s' if pts >= 2 else ''} sur {f(mx)}.", f"Track limits: {fe(pts)} of {fe(mx)} points.")
    if 0 < mx - pts <= 1:
        txt += " " + L(
            "Encore une sortie et c'est la pénalité, reste bien dans les lignes.", "One more and it's a penalty, stay inside the lines."
        )
    return txt


def lap_valid(s: Snapshot, p: Plan) -> str:
    if s.lap_invalid:
        return L("Ce tour est invalidé, il ne comptera pas.", "This lap is invalidated, it won't count.")
    return L("Pour l'instant ton tour est valide.", "Your lap is valid so far.")


def leader(s: Snapshot, p: Plan) -> str:
    me = s.class_position or s.position
    if me == 1:
        b = s.behind
        tail = (
            L(f" {_last_name(b)} est à {_sec(s.gap_class_behind)}.", f" {_last_name(b)} is {_sec(s.gap_class_behind)} back.")
            if b and s.gap_class_behind
            else ""
        )
        return L("C'est toi qui mènes ta catégorie !", "You're leading your class!") + tail
    lead = next((r for r in s.rivals if r.get("cpos") == 1), None)
    if not lead:
        return L("Je ne vois pas encore le leader de ta catégorie.", "I can't see your class leader yet.")
    name = _last_name(lead) or L("le leader", "the leader")
    g = lead.get("gap")
    if lead.get("in_pits"):
        return L(f"Le leader, {name}, est aux stands. Tu es P{me}.", f"The leader, {name}, is in the pits. You're P{me}.")
    if g is None:
        return L(
            f"Le leader de ta catégorie, c'est {name}, il a au moins un tour d'avance. Tu es P{me}.",
            f"Your class leader is {name}, at least a lap ahead. You're P{me}.",
        )
    return L(
        f"Le leader de ta catégorie, c'est {name}, {_sec(abs(g))} devant toi. Tu es P{me}.",
        f"Your class leader is {name}, {_sec(abs(g))} ahead. You're P{me}.",
    )


def _who_line(car, gap, ahead: bool) -> str:
    if not car:
        return (
            L("Personne devant toi dans ta catégorie, tu es en tête !", "Nobody ahead in your class, you're leading!")
            if ahead
            else L("Personne derrière toi dans ta catégorie.", "Nobody behind you in your class.")
        )
    name = _last_name(car) or L("un pilote", "a driver")
    where = L("devant", "ahead") if ahead else L("derrière", "behind")
    txt = L(f"{where.capitalize()}, c'est {name}", f"{where.capitalize()} is {name}")
    if car.get("car"):
        txt += L(f", en {car['car']}", f", in the {car['car']}")
    if car.get("in_pits"):
        return txt + L(", il est aux stands.", ", he's in the pits.")
    if gap:
        txt += L(f", à {_sec(gap)}", f", {_sec(gap)} away")
    return txt + "."


def _irating_txt(car) -> str:
    """iRacing (28/12, joueur iRacing, comme CrewChief) : l'iRating du pilote devant ou derrière."""
    ir = (car or {}).get("irating") or 0
    return L(f" Il a {ir} d'iRating.", f" iRating {ir}.") if ir > 0 else ""


def who_ahead(s: Snapshot, p: Plan) -> str:
    from pilotes import PILOTES

    return _who_line(s.ahead, s.gap_class_ahead, True) + _irating_txt(s.ahead) + PILOTES.suffixe(s.ahead)  # « tu l'as noté dangereux »


def who_behind(s: Snapshot, p: Plan) -> str:
    from pilotes import PILOTES

    return _who_line(s.behind, s.gap_class_behind, False) + _irating_txt(s.behind) + PILOTES.suffixe(s.behind)


def iratings(s: Snapshot, p: Plan) -> str:
    """« Quel iRating ? » : le tien, et ceux de devant et derrière (iRacing seulement)."""
    if getattr(s, "game", "") != "iracing":
        return L("L'iRating n'existe que sur iRacing.", "iRating only exists on iRacing.")
    parts = []
    mine = getattr(s, "irating", 0) or 0
    if mine:
        parts.append(L(f"Tu as {mine} d'iRating.", f"Your iRating is {mine}."))
    for car, ahead in ((s.ahead, True), (s.behind, False)):
        ir = (car or {}).get("irating") or 0
        name = _last_name(car) if car else ""
        if ir and name:
            parts.append(
                L(f"Devant, {name} : {ir}.", f"Ahead, {name}: {ir}.") if ahead else L(f"Derrière, {name} : {ir}.", f"Behind, {name}: {ir}.")
            )
    return " ".join(parts) or L("Je n'ai pas l'iRating des pilotes pour l'instant.", "I don't have the drivers' iRating yet.")


def stops_count(s: Snapshot, p: Plan) -> str:
    n = s.pit_stops
    if not n:
        return L("Tu n'as pas encore fait d'arrêt.", "You haven't pitted yet.")
    return L(f"Tu as fait {n} arrêt{'s' if n > 1 else ''}.", f"You've made {n} stop{'s' if n > 1 else ''}.")


def _rival_lines(front: bool, short: str, d: int, n: int) -> str:
    """Ses arrêts par rapport aux tiens (une phrase par cas : rien de français glissé dans une autre langue)."""
    if front:
        if n == 0:
            return L(f"Devant, {short} ne s'est pas encore arrêté.", f"Ahead, {short} hasn't pitted yet.")
        if d == 0:
            return L(f"Devant, {short} s'est arrêté autant de fois que toi.", f"Ahead, {short} has pitted as many times as you.")
        if d == 1:
            return L(f"Devant, {short} s'est arrêté une fois de plus que toi.", f"Ahead, {short} has pitted once more than you.")
        if d > 1:
            return L(f"Devant, {short} s'est arrêté {d} fois de plus que toi.", f"Ahead, {short} has pitted {d} more times than you.")
        if d == -1:
            return L(f"Devant, {short} s'est arrêté une fois de moins que toi.", f"Ahead, {short} has pitted once less than you.")
        k = -d
        return L(f"Devant, {short} s'est arrêté {k} fois de moins que toi.", f"Ahead, {short} has pitted {k} fewer times than you.")
    if n == 0:
        return L(f"Derrière, {short} ne s'est pas encore arrêté.", f"Behind, {short} hasn't pitted yet.")
    if d == 0:
        return L(f"Derrière, {short} s'est arrêté autant de fois que toi.", f"Behind, {short} has pitted as many times as you.")
    if d == 1:
        return L(f"Derrière, {short} s'est arrêté une fois de plus que toi.", f"Behind, {short} has pitted once more than you.")
    if d > 1:
        return L(f"Derrière, {short} s'est arrêté {d} fois de plus que toi.", f"Behind, {short} has pitted {d} more times than you.")
    if d == -1:
        return L(f"Derrière, {short} s'est arrêté une fois de moins que toi.", f"Behind, {short} has pitted once less than you.")
    k = -d
    return L(f"Derrière, {short} s'est arrêté {k} fois de moins que toi.", f"Behind, {short} has pitted {k} fewer times than you.")


def rival_stops(s: Snapshot, p: Plan) -> str:
    """« Quand s'arrête la voiture devant ? », « les rivaux se sont arrêtés ? », « j'avance mon arrêt ? » (idée de Frank) :
    les arrêts des voitures juste devant et juste derrière dans ta catégorie (ou de la position demandée), quand elles
    devraient rentrer, et ce que ça change pour ton arrêt. Seulement quand on le demande : rien de plus à la radio."""
    from tactics import STOPS

    if s.session != "course":
        return L("Je suis la stratégie des rivaux seulement en course.", "I only follow the rivals' strategy in the race.")
    if not any(c.get("stops") is not None for c in s.cars or [] if not c.get("me")):
        return L("Dans ce jeu, je ne vois pas les arrêts des autres voitures.", "In this game I can't see the other cars' pit stops.")
    me = s.pit_stops or 0
    mine = p.laps_until_box if p.ready and p.stops_needed else None
    others = [c for c in s.cars if not c.get("me")]

    def find(rel=None, name=None, cid=None):
        """La voiture dans la liste du jeu : par son id, sinon devant / derrière dans ta catégorie, sinon par le nom."""
        for ok in (
            lambda c: cid is not None and c.get("id") == cid,
            lambda c: rel is not None and c.get("rel") == rel,
            lambda c: name and c.get("name") == name,
        ):
            c = next((c for c in others if ok(c)), None)
            if c:
                return c
        return None

    targets = []
    want = _wanted_place(QUESTION_TEXT)
    if want is not None:
        car = next((r for r in s.rivals if r.get("place") == want), None) or next((r for r in s.rivals if r.get("cpos") == want), None)
        if car:
            front = (car.get("gap") or 0) > 0
            near = car.get("name") in ((s.ahead or {}).get("name"), (s.behind or {}).get("name"))
            gap = (s.gap_class_ahead if front else s.gap_class_behind) if near else None
            targets.append((front, find(cid=car.get("id"), name=car.get("name")), gap))
    if not targets:
        front_t = (True, find(rel="ahead", name=(s.ahead or {}).get("name")) if s.ahead else None, s.gap_class_ahead)
        back_t = (False, find(rel="behind", name=(s.behind or {}).get("name")) if s.behind else None, s.gap_class_behind)
        q = QUESTION_TEXT
        only_front = re.search(r"devant|ahead|in front", q) and not re.search(r"derriere|behind", q)
        only_back = re.search(r"derriere|behind", q) and not re.search(r"devant|ahead|in front", q)
        targets = [front_t] if only_front else [back_t] if only_back else [front_t, back_t]
    out, advice, known = [], None, False
    for front, c, gap in targets:
        if not c or not c.get("name") or c.get("stops") is None:
            continue
        n = int(c.get("stops") or 0)
        out.append(_rival_lines(front, _last_name(c), n - me, n))
        if c.get("pits"):
            out.append(L("Il est aux stands en ce moment.", "He's in the pits right now."))
            continue
        nxt = STOPS.next_in(STOPS.car_key(c), c.get("laps") or 0)
        if nxt is None:
            continue
        known = True
        if p.laps_to_finish is not None and nxt > p.laps_to_finish + 1:
            out.append(L("Il ne devrait plus s'arrêter.", "He shouldn't stop again."))
            continue
        if nxt <= 0:
            out.append(L("Il devrait rentrer d'un moment à l'autre.", "He should pit any moment now."))
        elif nxt == 1:
            out.append(L("Il devrait rentrer au prochain tour.", "He should pit next lap."))
        else:
            out.append(L(f"Il devrait rentrer dans {nxt} tours.", f"He should pit in {nxt} laps."))
        # ce que ça change pour ton arrêt : seulement si on sait quand vous vous arrêtez tous les deux, et qu'il est proche
        if advice is None and mine is not None and mine <= 6:
            if front and gap is not None and gap < 3 and nxt > mine:
                advice = L(
                    "Rentre comme prévu : avec des pneus neufs, tu peux le passer à l'undercut.",
                    "Pit as planned: on new tyres you can undercut him.",
                )
            elif front and nxt < mine:
                advice = L(
                    "Il rentre avant toi : reste dehors et pousse pendant qu'il ressort avec des pneus froids.",
                    "He pits before you: stay out and push while he's on cold tyres.",
                )
            elif not front and gap is not None and gap < 3 and nxt < mine:
                advice = L(
                    "Attention à l'undercut : avance ton arrêt d'un tour pour le couvrir.",
                    "Watch the undercut: bring your stop forward a lap to cover it.",
                )
    if not out:
        return L("Je n'ai pas encore assez d'infos sur les arrêts des autres.", "I don't have enough on the others' stops yet.")
    if p.ready and p.stops_needed == 0:
        advice = advice or L("Toi, tu vas au bout sans t'arrêter.", "You go to the end without stopping.")
    elif advice is None and known and mine is not None:
        advice = L("Ton arrêt prévu tient.", "Your planned stop holds.")
    return " ".join(out + ([advice] if advice else []))


TOPICS[:0] = [
    (
        r"(quand|a quel tour|dans combien de tours)\b(?!.*\b(je|j|on|me|moi|mon|ma|nous|nos)\b).{0,60}(arret|rentr|box|stand)"
        r"|\b(rivaux|adversaires|concurrents)\b.{0,40}(arret|rentr|stand|box|strateg)|strateg\w* (des |de mes )?(rivaux|adversaires|concurrents|autres)"
        r"|(les autres|ceux devant|ceux derriere).{0,30}(arrete|rentre|stand|box)|\b(avancer?|reculer?|retarder?|decaler?)\b.{0,15}\b(mon |l |cet )?(arret|stand|box)\b"
        r"|\bundercut\b|\bovercut\b|when (will|does|is) (he|she|the car (ahead|in front|behind)|p ?\d+|my rivals?).{0,20}(pit|stop|box)"
        r"|\brivals?\b.{0,20}(pit|stop|strateg)|(bring|move) (my )?(stop|pit) (forward|earlier|later)|should i (pit|box|stop) (earlier|later)",
        rival_stops,
    ),
]


REJOIN_RX = (
    r"\b(ou|derriere qui|devant qui|en quelle position|a quelle place|quelle place|quelle position)\b.{0,30}\bressor\w*"
    r"|\bressor\w*\b.{0,25}\b(ou|derriere|devant|quelle (place|position)|trafic|air libre)\b"
    r"|\bsi (je|j|on) (rentre|rentrais|m arrete|m arretais|s arrete|box\w*)\b.{0,40}\b(ou|place|places|position|derriere|devant|trafic)\b"
    r"|position (a|en) la sortie des stands|apres (mon|l|un) arret.{0,20}\b(place|position|ou je)\b"
    r"|where (will|would|do|did|am) i (rejoin|come out|exit|be)|\brejoin\w*|position after (my|the|a) (stop|pit)"
    r"|if i (pit|box|stop) (now|this lap).{0,30}(where|position|traffic|behind|ahead)"
)
HYPOTHETICAL_RX = r"\bsi (je|j|on)\b|\bif i\b|\bwhat if\b"
CLIP_RX = (
    r"\b(garde|gardes|enregistre|sauve|sauvegarde|clippe|clip)\b( moi)? (ce moment|ca|le moment|ce passage|ce clip|cette sequence|ca en clip)\b"
    r"|^(un )?clip( ca| ce moment)?$|\bfais (un|le) clip\b|\b(save|clip|keep|mark) (that|this|the moment|this moment)\b"
)


def clip_now(s: Snapshot, p: Plan) -> str:
    """« Garde ce moment » : noté dans le journal des événements ; avec les clips OBS, OBS garde les dernières secondes."""
    import evenements
    import obsclips

    evenements.noter("moment", pos=getattr(s, "class_position", None) or None)
    if obsclips.CLIPS.on:
        return L("C'est gardé.", "Saved.")
    return L(
        "C'est noté dans le journal. Pour garder la vidéo, active les clips OBS dans les réglages.",
        "Noted in the log. To keep the video, turn on OBS clips in the settings.",
    )


def _wrap(x: float) -> float:
    """Écart sur la piste, en fraction de tour, ramené entre -0,5 et 0,5 (devant / derrière, peu importe les tours)."""
    return (x + 0.5) % 1.0 - 0.5


def rejoin(s: Snapshot, p: Plan) -> str:
    """« Où je ressors si je rentre maintenant ? » (Simulator Controller, PITWALL ONE) : avec le temps perdu au stand
    (tactics.PITS, appris sur les arrêts vus), ta place à la sortie, qui sera devant et derrière, et s'il y a du trafic.
    Seulement quand on le demande."""
    from alerts import _driver
    from tactics import PITS

    if s.session != "course":
        return L("Je calcule où tu ressors seulement en course.", "I only work out where you'd rejoin in the race.")
    if s.in_pits:
        return L("Tu es déjà aux stands.", "You're already in the pits.")
    me = next((c for c in s.cars or [] if c.get("me")), None)
    if me is None or me.get("laps") is None:
        return L(
            "Dans ce jeu, je ne vois pas assez bien les autres voitures pour savoir où tu ressors.",
            "In this game I can't see the other cars well enough to tell where you'd rejoin.",
        )
    loss = PITS.estimate(s, me.get("cls"))
    if loss is None and not any(c.get("last") for c in s.cars):
        return L(  # ACC, iRacing : pas de temps au tour des autres voitures, donc pas de temps perdu au stand à apprendre
            "Dans ce jeu, je ne vois pas assez bien les autres voitures pour savoir où tu ressors.",
            "In this game I can't see the other cars well enough to tell where you'd rejoin.",
        )
    if loss is None:
        return L(
            "Je ne sais pas encore combien de temps on perd au stand ici. Je le saurai au premier arrêt, le tien ou celui d'un autre.",
            "I don't know yet how much time a stop costs here. I'll know after the first stop, yours or someone else's.",
        )
    lap = p.avg_lap or s.last_lap or s.best_lap
    if not lap:
        return L("Donne-moi un tour complet, je n'ai pas encore ton rythme.", "Give me a full lap, I don't have your pace yet.")
    mine = float(me["laps"])
    after = mine - loss / lap  # ta place sur la piste, une fois l'arrêt payé
    others = [c for c in s.cars if not c.get("me") and c.get("laps") is not None and not c.get("dnf")]
    same = [c for c in others if c.get("cls") == me.get("cls")]
    passed = [c for c in same if after < float(c["laps"]) < mine]
    out = [
        L(
            f"Si tu rentres maintenant, l'arrêt te coûte environ {round(loss)} secondes.",
            f"If you pit now, the stop costs you about {round(loss)} seconds.",
        )
    ]
    if s.class_position:
        out.append(L(f"Tu ressors P{s.class_position + len(passed)}.", f"You rejoin P{s.class_position + len(passed)}."))
    ahead = min((c for c in same if float(c["laps"]) > after), key=lambda c: float(c["laps"]), default=None)
    behind = max((c for c in same if float(c["laps"]) <= after), key=lambda c: float(c["laps"]), default=None)
    if ahead and (float(ahead["laps"]) - after) * lap < 60:
        g = (float(ahead["laps"]) - after) * lap
        out.append(
            L(
                f"Devant toi à la sortie : {_driver(ahead.get('name'))}, à {_sec(g)}.",
                f"Ahead when you rejoin: {_driver(ahead.get('name'))}, {_sec(g)} up the road.",
            )
        )
    if behind and (after - float(behind["laps"])) * lap < 60:
        g = (after - float(behind["laps"])) * lap
        out.append(
            L(f"Derrière toi : {_driver(behind.get('name'))}, à {_sec(g)}.", f"Behind you: {_driver(behind.get('name'))}, {_sec(g)} back.")
        )
    near = [c for c in others if not c.get("pits") and abs(_wrap(float(c["laps"]) - after)) * lap < 2.0]
    if not near:
        out.append(L("Tu ressors en air libre.", "You rejoin in clean air."))
    elif len(near) == 1:
        out.append(
            L("Tu ressors dans le trafic, avec une voiture à moins de 2 secondes.", "You rejoin in traffic, with one car within 2 seconds.")
        )
    else:
        out.append(
            L(
                f"Tu ressors dans le trafic, avec {len(near)} voitures à moins de 2 secondes.",
                f"You rejoin in traffic, with {len(near)} cars within 2 seconds.",
            )
        )
    return " ".join(out)


TOPICS[:0] = [(REJOIN_RX, rejoin)]


def flags(s: Snapshot, p: Plan) -> str:
    if s.game_phase == 6:
        return L(
            "Neutralisation en cours, safety car ou full course yellow. Pas de dépassement, respecte la vitesse.",
            "Neutralisation, safety car or full course yellow. No overtaking, watch your speed.",
        )
    if s.game_phase == 7:
        return L("La course est arrêtée, drapeau rouge.", "The race is stopped, red flag.")
    if s.game_phase == 8:
        return L("Drapeau à damier, c'est le dernier tour pour toi.", "Chequered flag is out, last lap for you.")
    if s.yellow:
        return L(
            "Drapeau jaune sur la piste, prudence et pas de dépassement dans la zone.",
            "Yellow flag on track, careful and no overtaking in the zone.",
        )
    return L("Piste libre, drapeau vert.", "Track is clear, green flag.")


def field_size(s: Snapshot, p: Plan) -> str:
    cls = len(s.rivals) + 1 if s.rivals else 0
    if cls and s.num_cars and s.num_cars > cls:
        return L(f"{cls} voitures dans ta catégorie, {s.num_cars} en tout.", f"{cls} cars in your class, {s.num_cars} overall.")
    if s.num_cars:
        return L(f"{s.num_cars} voitures en piste.", f"{s.num_cars} cars on track.")
    return L("Je ne vois pas encore les autres voitures.", "I can't see the other cars yet.")


def pace_rank(s: Snapshot, p: Plan) -> str:
    mine = s.best_lap
    others = [(r.get("best"), r) for r in s.rivals if r.get("best")]
    if not mine or not others:
        return L("Il me faut un tour chrono de toi et des autres pour comparer.", "I need lap times from you and the others to compare.")
    rank = 1 + sum(1 for b, _ in others if b < mine)
    best, who = min(others, key=lambda x: x[0])
    total = len(others) + 1
    if rank == 1:
        return L(
            f"Tu as le meilleur tour de ta catégorie, {_laptime(mine)}. Le plus proche est à {_f(best - mine, 1 if best - mine >= 0.1 else 2)} seconde.",
            f"You have the fastest lap in your class, {_laptime(mine)}. Next best is {_f(best - mine, 1 if best - mine >= 0.1 else 2)} s slower.",
        )
    return L(
        f"Ton meilleur tour est le {rank}e sur {total} de ta catégorie. Le plus rapide, c'est {_last_name(who)} en {_laptime(best)}, "
        f"{_f(mine - best, 1 if mine - best >= 0.1 else 2)} seconde devant toi.",
        f"Your best lap ranks {rank} of {total} in class. Fastest is {_last_name(who)} with {_laptime(best)}, "
        f"{_f(mine - best, 1 if mine - best >= 0.1 else 2)} s quicker.",
    )


def stints(s: Snapshot, p: Plan) -> str:
    try:
        from relais import Relay
    except Exception:
        Relay = None
    if Relay is None or Relay.LAST is None:
        return L("Le planning de relais n'est pas disponible.", "The stint planner isn't available.")
    return Relay.LAST.answer()


def vmax(s: Snapshot, p: Plan) -> str:
    lt = LAPTIMES
    last = getattr(lt, "vmax_last", None)
    ref = lt.vmax_ref() if last else None
    if not last:
        return L("Pas encore de Vmax, finis un tour d'abord.", "No top speed yet, finish a lap first.")
    v, tow = last
    if ref is None:
        return L(
            f"Vmax {v} sur ce tour. Pas encore de référence, donne-moi deux ou trois tours propres.",
            f"Top speed {v} this lap. No reference yet, give me two or three clean laps.",
        )
    d = v - ref
    if d >= 3 and tow:
        return L(f"Vmax {v}, {d} de mieux qu'au départ, tu as pris l'aspiration.", f"Top speed {v}, {d} up on the start, you had a tow.")
    if d > -3:
        return L(f"Vmax {v} sur ce tour, comme au départ.", f"Top speed {v} this lap, same as at the start.")
    if d > -10:
        return L(
            f"Vmax {v}, {-d} de moins qu'au départ. Tu as peut-être de l'aéro abîmée.",
            f"Top speed {v}, {-d} down on the start. You may have aero damage.",
        )
    return L(
        f"Vmax {v}, {-d} de moins qu'au départ. Demande-moi le temps de réparation si tu hésites à rentrer.",
        f"Top speed {v}, {-d} down on the start. Ask me the repair time if you're thinking of pitting.",
    )


TOPICS[:0] = [
    (
        r"\bv ?max\b|vitesse (max|maxi|maximale|de pointe)|vitesse de point|pointe de vitesse|perdu (de la )?vitesse|je perds de la vitesse|top speed|losing speed|lost speed",
        vmax,
    ),
    (
        r"(combien de temps|combien|temps|secondes).{0,30}(coute|couter|perd|perdre|prend|prendre).{0,15}(l |un |cet |mon |le )?(arret|stand|pit)|"
        r"(arret|stand|pit).{0,20}(coute|couter) combien|temps perdu (au|aux|par l) ?(stand|arret)|how much (time )?(does )?(a |the )?(pit )?stop cost|pit loss",
        stop_cost,
    ),
    (
        r"(combien de temps|temps|long|secondes|duree).{0,25}(repar(?!ti)|reparation)|(repar(?!ti)|reparation).{0,30}(combien|temps|long|secondes|duree)|how long.{0,20}repair|repair time",
        repair_time,
    ),
    (
        r"\brelais\b|changement de pilote|change(ment|r) de pilote|qui (roule|conduit|prend le volant) (apres|ensuite)|c est qui apres|\bstints?\b|driver (change|swap)|who s (driving )?next",
        stints,
    ),
    (
        r"gagner du temps|gagner des dixiemes|ou (est ce que )?je (peux |pourrais |peut )?(gagner|perds|perdre|aller plus vite)|analys.{0,20}(pilotage|conduite)|comment (je pilote|je conduis|est mon pilotage)|ameliorer mon pilotage|where can i (gain|find) time|analy[sz]e my driving",
        coaching,
    ),
    (r"reference|par rapport a (mon|ton) meilleur|compare (a|avec) mon meilleur|best lap reference|my best lap", reference),
    (
        r"brake ?bias|\bbia[sz]\b|\bbaya?s\b|repartition (de |du |des )?(freinage|frein|freins)|balance (de |des )?freins?|"
        r"brake balance",
        brake_bias,
    ),
    (r"\bfreins?\b(?! a main)|\bdisques? de frein|\bbrakes?\b", brakes),
    (r"limites? de (la )?piste|avertissements?|track limits?|\bwarnings?\b", track_limits),
    (r"(mon |ce |le )?(tour|chrono) (est |il est )?(valide|invalide|compte)|tour valid|valid lap|lap (valid|invalid|count)", lap_valid),
    (
        r"\bleader\b|qui (mene|est premier|est en tete|gagne)|en tete de|premier de (la |ma )?(categorie|classe)|ecart (avec|sur|au) (le )?(premier|leader)|(du|au|sur le|avec le) (premier|p1)\b|who s leading|class leader",
        leader,
    ),
    (r"\bi ?rating|\baille rating|\bai rating", iratings),
    (r"(c est )?qui (est |c est )?devant|who s (ahead|in front)|who is (ahead|in front)", who_ahead),
    (r"(c est )?qui (est |c est )?derriere|who s behind|who is behind", who_behind),
    (r"combien d arrets|nombre d arrets|(arrets|arret) (j ai|deja) fait|how many (stops|pit stops)", stops_count),
    (r"safety|voiture de securite|neutralis|full course|\bfcy\b|drapeau(?! a damier)|pourquoi (jaune|rouge)|\bflags?\b|yellow", flags),
    (r"combien (de |d )(voitures|pilotes|concurrents|adversaires)|how many (cars|drivers)", field_size),
    (
        r"(suis je|je suis) (rapide|lent|dans le rythme)|mon rythme (par rapport|face)|meilleur tour de (la course|la categorie|ma categorie)|plus rapide de (la course|la categorie)|fastest lap|am i (fast|quick|slow)",
        pace_rank,
    ),
]


VOICE = None  # pour le mode silence
ENG = None  # pour répéter le dernier message

COMMANDS = [
    (
        r"\bsilence\b|tais toi|taise|chut\b|moins de message|arrete de parler|mode calme|plus que l urgent|be quiet|shut up|quiet mode|less talk|only urgent",
        "quiet",
    ),
    (
        # 23/12 : « reparle » compris « Répare-le » par la reconnaissance (et l'ingé réglait une réparation au stand !)
        r"reparle|repale|reparler|^\s*repare?s? les?\s*$|parle a nouveau|tu peux parler|fin du silence|toutes les infos|remets? (la radio|les annonces)|talk again|you can talk|all info|unmute|resume radio",
        "talk",
    ),
    (
        r"repete|repeter|redis|redire|j ai pas (compris|entendu)|pardon\b|t as dit quoi|qu est ce que tu as dit|repeat|say again|come again|what did you say",
        "repeat",
    ),
]


def command(text: str) -> str | None:
    """Commandes de radio (silence, reparle, répète) : marchent même hors de la voiture."""
    t = _norm(text)
    for pattern, cmd in COMMANDS:
        if not re.search(pattern, t):
            continue
        if cmd == "quiet" and VOICE is not None:
            VOICE.quiet = True
            return L(
                "Bien reçu, je ne te dis plus que l'urgent. Dis « reparle » pour tout réentendre.",
                "Copy, urgent calls only from now on. Say \"talk again\" to hear everything.",
            )
        if cmd == "talk" and VOICE is not None:
            VOICE.quiet = False
            return L("C'est noté, je te redonne toutes les infos.", "Copy, back to full info.")
        if cmd == "repeat" and re.search(r"\b(quel|quelle|quand|combien|a quel|dans combien|pourquoi)\b", t) and len(t.split()) > 4:
            continue  # « tu peux me répéter à quel tour je m'arrête ? » : c'est la question qui compte
        if cmd == "repeat" and _repeat_topic(t):
            continue  # 30/12 (Kinou) : « répète la température des pneus » : il redemande les pneus, pas la dernière phrase
        if cmd == "repeat" and ENG is not None:
            # 30/12 (Kinou) : « répète » juste après « Pas compris, répète ? » répétait… « Pas compris » : on le saute
            last = next((m["text"] for m in ENG.radio if not m.get("me") and not _asks_repeat(m.get("text", ""))), None)
            return L(f"Je répète : {last}", f"I repeat: {last}") if last else L("Je n'ai encore rien dit.", "I haven't said anything yet.")
    return None


# ------------------------------------------------------------ discussion
# Petites phrases de radio qui marchent partout, même hors de la voiture.
def _radio_check(s: Snapshot) -> str:
    return pick(
        "a_check",
        [
            ("Oui, je t'entends, cinq sur cinq.", "Yes, I hear you loud and clear."),
            ("Cinq sur cinq, je te reçois parfaitement.", "Five by five, reading you perfectly."),
            ("Reçu fort et clair.", "Loud and clear."),
        ],
    )


def _here(s: Snapshot) -> str:
    return pick(
        "a_here",
        [
            ("Je suis là, je t'écoute.", "I'm here, go ahead."),
            ("Toujours là, vas-y.", "Still here, go ahead."),
            ("Présent, je t'écoute.", "Here, listening."),
        ],
    )


def _hello(s: Snapshot) -> str:
    import voice

    return persona(
        "a_hello",
        [],
        chaleureux=[
            ("Salut ! Ça fait plaisir de t'entendre, on roule quand tu veux.", "Hi! Great to hear you, we roll whenever you're ready.")
        ],
        taquin=[("Salut ! Tu m'as manqué. Enfin, presque.", "Hi! I missed you. Well, almost.")],
    ) or L(f"Salut ! Je suis là, {'prête' if voice.engineer_female() else 'prêt'} quand tu veux.", "Hi! I'm here, ready when you are.")


def _thanks(s: Snapshot) -> str:
    return persona(
        "a_thanks",
        [
            ("Avec plaisir.", "You're welcome."),
            ("De rien, c'est mon boulot.", "No problem, that's my job."),
            ("Pas de quoi, on fait équipe.", "Anytime, we're a team."),
        ],
        chaleureux=[
            ("Avec grand plaisir !", "My pleasure!"),
            ("Merci à toi, c'est toi qui pilotes.", "Thank you, you're the one driving."),
        ],
        taquin=[
            ("De rien, je mets ça sur ta note.", "No problem, I'll put it on your tab."),
            ("Pas de quoi, on me paie en chronos.", "Don't mention it, I'm paid in lap times."),
        ],
    )


def _ack(s: Snapshot) -> str:
    return persona(
        "a_ack",
        [("Reçu.", "Copy."), ("Bien reçu.", "Copy that."), ("C'est noté.", "Noted.")],
        chaleureux=[("Bien reçu, merci !", "Copy that, thanks!"), ("C'est noté, merci.", "Noted, thanks.")],
        taquin=[("Reçu, cinq sur cinq.", "Loud and clear."), ("C'est noté, en gros et en rouge.", "Noted, in big red letters.")],
    )


def _who(s: Snapshot) -> str:
    import voice

    name = voice.engineer_name()
    return L(
        f"Je suis {name}, ton {'ingénieure' if voice.engineer_female() else 'ingénieur'} de course.", f"I'm {name}, your race engineer."
    )


def _help(s: Snapshot) -> str:
    import aide

    return aide.spoken()


def _time(s: Snapshot) -> str:
    import datetime

    n = datetime.datetime.now()
    h = "heure" if n.hour <= 1 else "heures"
    if n.minute:
        return L(f"Il est {n.hour} {h} {n.minute:02d}.", f"It's {n:%H:%M}.")
    return L(f"Il est {n.hour} {h}.", f"It's {n:%H:%M}.")


def _how_are_you(s: Snapshot) -> str | None:
    if s.on_track:  # en piste, « ça va ? » = le point complet (sujet status)
        return None
    import voice

    return persona(
        "a_how",
        [],
        chaleureux=[
            ("Ça va très bien, merci ! Et de ton côté, on est bons pour la course ?", "All good, thanks! And you, all set for the race?")
        ],
        taquin=[("Ça va, à part que tu ne me laisses jamais le volant.", "Fine, except you never let me drive.")],
    ) or L(
        f"Ça va très bien, merci ! {'Prête' if voice.engineer_female() else 'Prêt'} pour la course.",
        "All good, thanks! Ready for the race.",
    )


def _car(s: Snapshot) -> str:
    from alerts import car_sentence

    return car_sentence(s.car_class, s.car, game=getattr(s, "game", ""))


def _day(s: Snapshot) -> str:
    return pick(
        "a_day",
        [
            (
                "Une journée d'IA bien remplie : j'ai compté des tours et surveillé ta conso. Le meilleur moment, c'est maintenant.",
                "A busy AI day: counting laps and watching your fuel. Best part is right now.",
            ),
            (
                "Très bonne, merci ! Je n'ai pas de week-end, mais j'ai des courses. Et toi, prêt à attaquer ?",
                "Great, thanks! No weekends for me, but plenty of races. You ready to push?",
            ),
            (
                "Tranquille, j'ai fait le plein de données. On se concentre sur la tienne de journée !",
                "Easy, I've filled up on data. Let's focus on your day!",
            ),
        ],
    )


def _joke(s: Snapshot) -> str:
    return L("Les blagues, c'est après le drapeau à damier. Reste concentré !", "Jokes are for after the chequered flag. Stay focused!")


CHAT = [
    (
        r"\bm entends?\b|\bm entendez\b|\bm as t en\b|\bm attends\b|\bmentend|tu m en tends|tu me recois|me recois tu|tu recois|radio check|test radio|^\W*(r2|radio|rad?io) ?(tech|tek|chec|check|chek)k?\W*$|\ballo\b|"
        r"can you hear|do you hear|hear me|do you copy|you copy",
        _radio_check,
    ),
    (
        r"\b(t es|tu es|es tu|t es bien) la\b|t es toujours la|\b(tu es|t es|es tu) (pret|prete)s?\b|on y va\b|you there|are you there|are you ready|ready\b",
        _here,
    ),
    (r"^(bonjour|salut|hello|coucou|hey|bonsoir|hi)\b", _hello),
    (r"\bmerci\b|thank|^(bien joue|bravo|beau travail|bien vu|good job|nice|well done)\b", _thanks),
    (
        r"^(ok|okay|d accord|dac|recu|bien recu|compris|ca marche|ca roule|c est note|entendu|parfait|super|top|nickel|copy|roger|understood|got it)( (merci|ca marche|recu|compris))?$",
        _ack,
    ),
    (r"qui es tu|t es qui|tu es qui|comment tu t appelles|ton nom|ton prenom|who are you|your name", _who),
    (r"que (peux|sais) tu|qu est ce que tu (peux|sais)|sais faire|tu peux faire quoi|tu fais quoi|\baide\b|\bhelp\b|what can you", _help),
    (r"quelle heure|l heure qu il|donne moi l heure|t as l heure|tu as l heure|^l heure$|what time|the time", _time),
    (r"\bca va\b|comment vas tu|how are you", _how_are_you),
    (r"blague|joke|funny", _joke),
    (
        r"(ta|ta bonne|ta petite) journee|bonne journee (toi|de ton cote)|(bien|bonne) passee? (ta|la) journee|"
        r"tu (as|a) passe une bonne journee|how was your day|your day",
        _day,
    ),
    (
        r"\belms\b|\be l m s\b|\belm\b|\bwec\b|\bw e c\b|\bwc\b|quelle voiture|quelle categorie|quel championnat|"
        r"which car|what car|which class|which championship",
        _car,
    ),
]


FILLER = (_hello, _thanks, _ack)  # « salut », « merci » : seulement si la phrase ne demande rien d'autre


def chat(t: str, s: Snapshot, alone: bool = True) -> list[str]:
    """alone=False : la phrase demande aussi des données, on saute « salut » / « merci »."""
    out = []
    for pattern, fn in CHAT:
        if re.search(pattern, t) and (alone or fn not in FILLER):
            r = fn(s)
            if r and r not in out:
                out.append(r)
    return out


# la négation doit porter sur la réparation elle-même (« pas de réparation »), pas sur un autre mot
# de la phrase (« réparation sans ravitaillement » = on répare !)
NO_REPAIR = (
    r"\b(pas|plus|sans|aucune?) (besoin )?(de |d |la |les |des )?repar|"
    r"\b(annule|annuler|enleve|enlever|retire|retirer|supprime|supprimer|oublie|leve|lever) (les |la |des )?repar|"
    r"\bne (le |la |les )?repar\w* (pas|rien)|\brepar\w* non\b|\bne repare pas|\brepare (pas|rien)\b|\breparez pas\b|"
    r"don t (fix|repair)|no repairs?\b|skip (the )?repairs?|cancel (the )?repairs?|"
    r"\b(remove|no) (the )?(repairs?|damage)"
)
DO_REPAIR = r"\b(repare|reparer|reparez|reparation|reparations|reparte)\b|\brepart (tout|juste|la carrosserie|seulement)|\bfix (the )?(car|damage)|\brepair"


def repair_command(t: str) -> str | None:
    """« pas de réparation » / « répare la voiture » : change le menu des stands."""
    if re.search(r"^(il faut|faut il|est ce qu|on doit|je dois|tu crois|ca vaut)", t):
        return None  # c'est une question (« il faut réparer ? »), pas un ordre
    if re.search(r"combien de temps|\bcombien\b|\bduree\b|\bhow long\b|repair time|temps de (la )?repar", t):
        return None  # « combien de temps pour réparer ? » : une question (repair_time), pas un ordre
    if re.search(NO_REPAIR, t):
        want = False
    elif re.search(DO_REPAIR, t) and re.search(
        r"\b(repare|reparer|reparez|reparte|repart|tout|toutes|carrosserie|fix|repair the|do the|on repare)\b|"
        r"\b(pour|juste|seulement|avec) (la |les |une |des )?repar",
        t,
    ):
        want = True
    else:
        return None
    if REPAIR_SET is None:
        return L("Je ne peux pas changer les réparations pour l'instant.", "I can't change the repairs right now.")
    body_only = want and bool(re.search(r"carrosserie|body|aero", t)) and not re.search(r"\btout\b|\ball\b|full", t)
    menu = REPAIR_SET(want, not body_only)
    if not want:
        out = L("C'est noté, on ne répare pas au prochain arrêt.", "Copy, no repairs at the next stop.")
    elif body_only:
        out = L("C'est noté, on répare seulement la carrosserie au prochain arrêt.", "Copy, bodywork only at the next stop.")
    else:
        out = L("C'est noté, on répare tout au prochain arrêt.", "Copy, full repairs at the next stop.")
    if menu:
        out += L(" Je corrige le menu des stands.", " Updating the pit menu.")
    return out


RACE_FUEL = None  # fonction() -> réponse à « combien d'essence pour la course ? »
RACE_FUEL_RX = (
    r"(essence|carbu\w*|fuel|energie|energy|litres?|plein)\b.*\b(pour (la |cette |toute la )?course|de depart|au depart|"
    r"for (the |this )?race|to start|at the start)|(starting|race) fuel|(combien|how much).*(mettre|faut|need|put|start).*"
    r"\b(course|race|depart|start)\b"
)


BRIEFING = None  # fonction() -> briefing d'avant-course


def race_fuel_command(t: str, s: Snapshot) -> str | None:
    if BRIEFING is not None and re.search(r"\bbriefing\b|\bbrief\b|\bbriefe\b", t):
        return BRIEFING()
    # pendant la course, « combien d'essence pour finir » garde la réponse habituelle (ce qu'il reste)
    if RACE_FUEL is None or (s.session == "course" and s.game_phase >= 5) or not re.search(RACE_FUEL_RX, t):
        return None
    return RACE_FUEL()


CANCEL_SET = None  # fonction(quoi: "tout" | "pneus" | "essence") : on oublie les ordres du pilote ; renvoie True si le menu est re-réglé
CANCEL = (
    r"^(bon |non |euh |ok )?(annule|annuler|annulez|annulation|a nul|laisse tomber|laisse beton|oublie|on oublie|oublie ca|"
    r"on annule|je (veux )?annule\w*|tu peux annuler|cancel|cancel that|cancel it|forget it|never mind|nevermind|scrap that)\b"
)


def cancel_command(t: str) -> str | None:
    """« annule » / « laisse tomber » : on oublie les ordres donnés pour le prochain arrêt, Apex reprend son plan."""
    if not re.search(CANCEL, t):
        return None
    if CANCEL_SET is None:
        return L("Je ne peux pas changer le menu des stands pour l'instant.", "I can't change the pit menu right now.")
    if re.search(r"pneu|gomme|roue|tyre|tire|wheel", t):
        what, out = "pneus", L("C'est annulé pour les pneus, je reviens à mon plan.", "Tyre change cancelled, back to my plan.")
    elif re.search(r"essence|carbu|ravitaill|plein|fuel", t):
        what, out = "essence", L("C'est annulé pour l'essence, je reviens à mon plan.", "Fuel order cancelled, back to my plan.")
    else:
        what, out = (
            "tout",
            L("C'est annulé, je reviens à mon plan pour le prochain arrêt.", "Cancelled, back to my plan for the next stop."),
        )
    if CANCEL_SET(what):
        out += L(" Je corrige le menu des stands.", " Updating the pit menu.")
    return out


NO_FUEL = (
    r"\b(pas|sans|aucun|zero|0) (de |d |du )?(essence|ravitaill\w*|carbu\w*|plein|fuel|refuel\w*|litres?)\b|"
    r"\bne (mets|met|mettez|ajoute|rajoute|remets) (pas|rien) (d |de )?(essence|carbu)|"
    r"\bno (fuel|refuel\w*)\b|without (fuel|refuel\w*)|don t (add )?(any )?fuel|skip (the )?(fuel|refuel\w*)"
)
FUEL_SET = None  # fonction() : pas d'essence au prochain arrêt ; renvoie True si le menu est re-réglé


def fuel_command(t: str) -> str | None:
    """« sans ravitaillement » / « pas d'essence » : on ne remet pas d'essence au prochain arrêt."""
    if re.search(r"^(il faut|faut il|est ce qu|on doit|je dois|tu crois|ca vaut)", t) or not re.search(NO_FUEL, t):
        return None
    if FUEL_SET is None:
        return L("Je ne peux pas changer l'essence pour l'instant.", "I can't change the fuel right now.")
    menu = FUEL_SET()
    out = L("C'est noté, pas d'essence au prochain arrêt.", "Copy, no fuel at the next stop.")
    return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")


RATIO_INFO = None  # fonction() -> texte : le « fuel ratio » conseillé (Hypercars, GT3)
RATIO_SET = None  # fonction(ratio, appliquer) -> bool : « mets le ratio à 0,96 » pour le prochain arrêt
TRAFFIC_INFO = None  # fonction() -> texte : voitures plus lentes devant
AMOUNT_SET = None  # fonction(litres_total|None, energie 0..1|None) : quantité voulue au prochain arrêt
AMOUNT_GET = None  # fonction() -> (n° d'arrêt, litres|None, énergie|None) | None : ordre du pilote en cours
COMPOUND_SET = None  # fonction("Wet" | "dry") : type de pneus voulu au prochain arrêt

# ------------------------------------------------------------ stratégie à la voix (13/12)
_STOPS_NUM = {"zero": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "one": 1, "two": 2, "three": 3, "four": 4}
STRAT_AUTO = r"strategie (auto|automatique)|choisis (toi|la strategie)|c est toi qui choisis|you (choose|decide)|auto strategy"
STRAT_SAVE = (
    r"\bon economise\b|mode economie|economie d essence|un arret de moins|lift and coast|on vise moins d arrets"
    r"|\bsave fuel\b|fuel sav(e|ing) mode|one (stop less|less stop)"
)
STRAT_PUSH = (
    r"pas d economie|plus d economie|on pousse\b|on attaque\b|a fond tout le temps|un arret de plus|arrete d economiser"
    r"|no fuel sav|stop saving|\bpush\b|flat out|one more stop|extra stop"
)
STRAT_N = r"\b(on fait|on part sur|on vise|on reste sur|fais|faisons|go for|we do|let s do|make)\s+(\d|zero|une?|deux|trois|quatre|cinq|one|two|three|four)\s+(arrets?|stops?)\b"


def strategy_command(t: str, s, p) -> str | None:
    """« on économise », « on pousse », « on fait 2 arrêts », « stratégie automatique » : réglé sur l'ingénieur.
    Avant, Apex choisissait seul de viser un arrêt de moins ; le pilote peut maintenant le décider à la radio."""
    eng = ENG
    if eng is None:
        return None
    mode = None
    if re.search(STRAT_AUTO, t):
        eng.save_mode = None
        return L("C'est noté, je choisis la stratégie moi-même.", "Copy, I'll choose the strategy myself.")
    m = None if re.search(STRAT_SAVE + "|" + STRAT_PUSH, t) else re.search(STRAT_N, t)
    stops = p.stops_needed if p is not None and getattr(p, "ready", False) else None
    if m:
        n = int(m.group(2)) if m.group(2).isdigit() else _STOPS_NUM.get(m.group(2), None)
        if n is None or stops is None:
            return L("Je n'ai pas encore assez de tours pour la stratégie.", "Not enough laps yet for the strategy.")
        if n == stops:
            return L(f"C'est déjà le plan : {n} arrêt{'s' if n > 1 else ''}.", f"That's already the plan: {n} stop{'s' if n != 1 else ''}.")
        mode = n < stops
        if n < stops - 1 or (n > stops + (1 if getattr(p, "fewer_stops", False) else 0)):
            return L(
                f"{n} arrêt{'s' if n > 1 else ''}, ce n'est pas possible : le plan est à {stops}.",
                f"{n} stop{'s' if n != 1 else ''} isn't possible: the plan is {stops}.",
            )
    elif re.search(STRAT_SAVE, t):
        mode = True
    elif re.search(STRAT_PUSH, t):
        mode = False
    else:
        return None
    if stops is None:
        eng.save_mode = mode
        return L("C'est noté, j'en tiens compte dès que j'ai la conso.", "Copy, I'll use it as soon as I have the fuel usage.")
    import strategy as _st

    if mode:
        if getattr(p, "fewer_stops", False):
            eng.save_mode = True
            return L(
                f"On vise déjà {stops} arrêt{'s' if stops > 1 else ''} : économise {_st.save_txt(p.save_per_lap or 0.1)} litre par tour.",
                f"We're already going for {stops} stop{'s' if stops != 1 else ''}: save {_st.save_txt(p.save_per_lap or 0.1)} litres a lap.",
            )
        if p.save_per_lap:
            eng.save_mode = True
            k = stops - 1
            return L(
                f"C'est noté, on vise {k} arrêt{'s' if k > 1 else ''} : économise {_st.save_txt(p.save_per_lap)} litre par tour, "
                "je fais le plein à chaque arrêt.",
                f"Copy, we go for {k} stop{'s' if k != 1 else ''}: save {_st.save_txt(p.save_per_lap)} litres a lap, "
                "I'll fill the tank at each stop.",
            )
        return L(
            f"Pas possible d'enlever un arrêt, il faudrait économiser beaucoup trop. On reste sur {stops} arrêt{'s' if stops > 1 else ''}.",
            f"Can't drop a stop, it would take far too much saving. We stay on {stops} stop{'s' if stops != 1 else ''}.",
        )
    eng.save_mode = False
    n = stops + (1 if getattr(p, "fewer_stops", False) else 0)
    return L(
        f"C'est noté, pas d'économie, tu pousses : {n} arrêt{'s' if n > 1 else ''}.",
        f"Copy, no fuel saving, push: {n} stop{'s' if n != 1 else ''}.",
    )


_NUM = r"(\d+(?:[.,]\d+)?)"


# 28/12 (joueur, vocal) : en course, on pense au total dans le réservoir, pas à ce qu'il faut ajouter
_TOTAL_RX = (
    rf"\bjusqu (a|au) {_NUM} ?(litres?|l)\b|"
    rf"\b{_NUM} ?(litres?|l) (dans le reservoir|dans la voiture|au total|en tout|de total|total)\b|"
    rf"\b(reservoir|tank) (a|au|sur|de|to|at) {_NUM}\b|"
    rf"\bfill (it |her )?(up )?to {_NUM}\b|\b{_NUM} ?(litres?|liters?|l) (in the tank|in total|total)\b"
)
_LESS_RX = (
    rf"\b(retire|retirer|retirez|enleve|enlever|enlevez|ote|oter|remove|take off|take away) {_NUM} ?(litres?|l|liters?)\b|"
    rf"\b{_NUM} ?(litres?|l|liters?) (de moins|en moins|less)\b|\b(met|mets|mettez|put) {_NUM} ?(litres?|l|liters?) de moins\b"
)


def _num_in(m) -> float:
    return float(next(g for g in m.groups() if g and re.match(r"^\d", g)).replace(",", "."))


def _fuel_target(t: str, s, p) -> tuple[float | None, str | None]:
    """Total voulu dans le réservoir (« 60 litres dans le réservoir », « retire 10 litres »), ou un message."""
    m = re.search(_TOTAL_RX, t)
    if m:
        return _num_in(m), None
    m = re.search(_LESS_RX, t)
    if not m:
        return None, None
    less = _num_in(m)
    cur = AMOUNT_GET() if AMOUNT_GET is not None else None
    base = None
    if cur and s is not None and cur[0] == getattr(s, "pit_stops", None) and cur[1]:
        base = float(cur[1])  # le pilote a déjà donné une quantité pour cet arrêt : on part de là
    elif p is not None and getattr(p, "fuel_total", None):
        base = float(p.fuel_total)
    if base is None:
        return None, L(
            "Je n'ai pas encore de plan d'essence pour le prochain arrêt. Dis-moi plutôt le total voulu, par exemple « 60 litres dans le réservoir ».",
            "I don't have a fuel plan for the next stop yet. Tell me the total you want instead, like \"60 litres in the tank\".",
        )
    return max(0.0, base - less), None


def amount_command(t: str, s: Snapshot | None = None, p=None) -> str | None:
    """« mets l'énergie à 100 % » / « fais le plein » / « mets 40 litres » : quantité voulue au prochain arrêt."""
    if re.search(r"^(il faut|faut il|est ce qu|on doit|je dois|tu crois|ca vaut|combien|quel)", t):
        return None
    energy = litres = None
    target, msg = (None, None) if re.search(r"\b(energie|energy|ve|ev|nrg)\b", t) else _fuel_target(t, s, p)
    if msg:
        return msg
    if target is not None:
        if AMOUNT_SET is None:
            return L("Je ne peux pas changer le menu des stands pour l'instant.", "I can't change the pit menu right now.")
        cap = float(getattr(s, "fuel_capacity", 0) or 0) if s is not None else 0.0
        if cap and target > cap:
            target = cap
        menu = AMOUNT_SET(target, None)
        out = L(
            f"C'est noté, {target:.0f} litres dans le réservoir à la sortie du prochain arrêt.",
            f"Copy, {target:.0f} litres in the tank leaving the next stop.",
        )
        return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")
    # (le « % » disparaît dans le texte nettoyé : « énergie à 100 % » devient « energie a 100 »)
    m = (
        re.search(rf"\b(energie|energy|ve|ev|nrg|batterie)\b(?: virtuelle| virtual)?(?: a| at| to| sur| de)? {_NUM}\b", t)
        or re.search(
            # « mets l'EV à 100 % » entendu « mais levé à 100 % », « mais mon nevet à 100 % » (13/12, Whisper)
            rf"\b(mets|met|mais|mettre)( moi)? (l |le |la |mon |ma )?(leve|nevet|neve|eve|l ev|l eve)\b(?: a| sur)? {_NUM}\b",
            t,
        )
        or re.search(rf"\b{_NUM}\s*(pour ?cent|percent)?\s*(d |de |en |of )?(energie|energy|ve|ev|nrg)\b", t)
    )
    plus = re.search(r"\b(ajoute|ajouter|rajoute|rajouter|remets|remet|remettre|add|en plus|de plus|supplementaire)\b", t)
    cur_e = getattr(s, "energy", None) if s is not None else None
    if m:
        v = float(next(g for g in m.groups() if g and re.match(r"^\d", g)).replace(",", "."))
        energy = max(0.0, min(1.0, v / 100))
        if plus and cur_e is not None:
            energy = max(0.0, min(1.0, cur_e + v / 100))  # « rajoute 5 % d'énergie » : 5 % de plus que maintenant
        elif cur_e is not None and energy < cur_e - 0.005:
            # 27/12 (joueur) : « règle le stand avec 5 % d'énergie » avec 50 % dans la voiture : « énergie à 5 % »
            # puis « stand réglé : pas d'énergie ». Le menu de LMU donne le niveau à l'arrivée, pas ce qu'on ajoute
            return L(
                f"Tu as déjà {cur_e * 100:.0f} % d'énergie, le stand n'en remet donc pas pour arriver à {v:.0f} %. Pour en ajouter, dis « rajoute {v:.0f} % d'énergie ».",
                f"You already have {cur_e * 100:.0f} % energy, so the pit won't add any to reach {v:.0f} %. To add some, say \"add {v:.0f} % energy\".",
            )
    elif not re.search(
        r"\b(pas|sans|jamais|aucun|plus) (besoin )?(de |d |du |le |un )?(faire |mettre )?(le |un )?plein\b", t
    ) and re.search(
        # « mets-moi le plein », « tu peux me mettre le plein », « le plein en EV », « plein d'énergie »… (13/12, stream)
        r"\b(fais|fait|faites|faire|mets|met|mettre|mettez|remets|remet|on fait|on met)( moi| nous| me| lui)? (le|un) plein\b|"
        r"^(bon |ok |allez )?(le |un )?plein\b|\bplein complet\b|^(mets|met)( moi)? le plan\b|\ble plein (s il|stp|merci|en|d|de)\b|"
        r"\bplein (d |de |en )(energie|energy|ev|ve|nrg|essence)\b|\b(full tank|fill (it|her) up|fill up|full energy)\b|"
        r"\b(energie|energy|ev|ve|nrg) (au max|a fond|pleine|full|au maximum|a 100)\b|"
        r"\b(c est|cest|mets|met|on met|fais|en) full\b|^full\b|\b100 (%|pour ?cent) ?\?? non\b",  # 27/12 : « 100 % ? Non, c'est full. »
        t,
    ):
        energy = 1.0
        litres = float(getattr(s, "fuel_capacity", 0) or 0) or None
    else:
        m = re.search(
            rf"\b(mets|met|mettez|ajoute|rajoute|remets|prepare|prepares|preparez|regle|regles|reglez|add|put|prepare) {_NUM} ?(litres?|l|liters?)\b",
            t,
        )
        if not m:
            return None
        add = float(m.group(2).replace(",", "."))
        now = float(getattr(s, "fuel", 0) or 0) if s is not None else 0.0
        litres = now + add
        cap = float(getattr(s, "fuel_capacity", 0) or 0)
        if cap and litres > cap:
            litres = cap
            room = max(0.0, cap - now)
            if room < add - 0.5:
                # 26/12 (iRacing) : « rajoute 10 litres » avec 32 litres sur 33 : « on remplit jusqu'à 33 » puis « 1 litres »
                full = room < 1
                if AMOUNT_SET is not None and not full:
                    AMOUNT_SET(litres, None)
                if full:
                    return L("Le réservoir est déjà plein, je n'ajoute rien.", "The tank is already full, I'm not adding any.")
                return L(
                    f"Il ne reste de la place que pour {room:.0f} litres : on fait le plein au prochain arrêt.",
                    f"There's only room for {room:.0f} litres: full tank at the next stop.",
                )
    if AMOUNT_SET is None:
        return L("Je ne peux pas changer le menu des stands pour l'instant.", "I can't change the pit menu right now.")
    menu = AMOUNT_SET(litres, energy)
    if energy is not None and energy >= 0.995:
        out = L("C'est noté, on fait le plein au prochain arrêt.", "Copy, full tank at the next stop.")
    elif energy is not None:
        out = L(f"C'est noté, énergie à {energy * 100:.0f} % au prochain arrêt.", f"Copy, energy to {energy * 100:.0f} % at the next stop.")
    else:
        out = L(
            f"C'est noté, on remplit jusqu'à {litres:.0f} litres au prochain arrêt.",
            f"Copy, we fill up to {litres:.0f} litres at the next stop.",
        )
    return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")


def compound_command(t: str) -> str | None:
    """« mets les pneus pluie » / « sors les slicks » : type de pneus au prochain arrêt (le pilote décide)."""
    if re.search(r"^(il faut|faut il|est ce qu|on doit|je dois|tu crois|ca vaut|combien|quel|quand)", t):
        return None
    if not re.search(
        r"\b(mets|met|mettez|sors|sortez|sort|monte|montez|chausse|prepare|preparez|passe|passez|on passe|on met|change|swap|put|fit|go)\b",
        t,
    ):
        return None
    if re.search(r"\b(pluie|mouille|mouilles|wets?|rain)\b", t) and re.search(r"pneu|gomme|wet|pluie|mouille", t):
        kind = "Wet"
    elif re.search(r"\b(slicks?|secs?|dry)\b", t):
        kind = "dry"
    else:
        return None
    if COMPOUND_SET is None:
        return L("Je ne peux pas changer les pneus pour l'instant.", "I can't change the tyres right now.")
    menu = COMPOUND_SET(kind)
    out = (
        L("C'est noté, pneus pluie au prochain arrêt.", "Copy, wet tyres at the next stop.")
        if kind == "Wet"
        else L("C'est noté, slicks au prochain arrêt.", "Copy, slicks at the next stop.")
    )
    return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")


# ---- pneus pneu par pneu : « change juste les deux avant », « les pneus gauches », « garde les pneus »
TYRES_SET = None  # fonction(roues: tuple d'indices 0=AVG 1=AVD 2=ARG 3=ARD) ; renvoie True si le menu est re-réglé
_FRONT, _REAR, _LEFT, _RIGHT = r"avants?|fronts?", r"arrieres?|rears?|back", r"gauches?|left", r"droite?s?|right"


def wheels_text(w) -> str:
    """(0, 1) -> « les deux pneus avant »"""
    w = tuple(sorted(w))
    named = {
        (): L("on garde les pneus", "we keep the tyres"),
        (0, 1, 2, 3): L("les quatre pneus", "all four tyres"),
        (0, 1): L("les deux pneus avant", "the two fronts"),
        (2, 3): L("les deux pneus arrière", "the two rears"),
        (0, 2): L("les deux pneus gauches", "the two left tyres"),
        (1, 3): L("les deux pneus droits", "the two right tyres"),
    }
    if w in named:
        return named[w]
    if len(w) == 1:
        return L(f"le pneu {_tyre_names(list(w))}", f"the {_tyre_names(list(w))} tyre")
    names = [_tyre_names([i]) for i in w]
    return L("les pneus ", "the ") + ", ".join(names[:-1]) + L(" et ", " and ") + names[-1] + (" tyres" if i18n.LANG == "en" else "")


def parse_wheels(t: str):
    """Renvoie un tuple de roues, () pour « on garde les pneus », ou None si la phrase ne parle pas de changer des pneus."""
    if not re.search(
        r"\b(pneus?|gommes?|roues?|tyres?|tires?|wheels?)\b|\bles (deux|2|quatre|4) (avant|arriere|gauche|droit)|"
        r"\b(seulement|juste|que|change|changez|uniquement) (l |le |les )?(avant|arriere)s? (gauche|droit)",
        t,
    ):
        return None
    if re.search(r"^(il faut|faut il|est ce qu|on doit|je dois|tu crois|ca vaut|comment|combien|quel|quand)", t):
        return None  # une question sur les pneus, pas un ordre
    if re.search(r"\b(pluie|mouille|wets?|slicks?|secs?)\b", t):
        return None  # le type de pneus (pluie / slicks) est géré par la stratégie météo
    if re.search(
        r"\b(garde|gardez|garder|on garde|laisse|laisser)\b.*\b(pneus?|gommes?)\b|"
        r"\b(pas|aucun|sans) (de |d |les |le )?(changement de )?(pneus?|gommes?)\b|"
        r"\bne (change|changez|changer|touche|touchez) (pas|rien)\b.*\bpneu|keep (the )?tyres|no (new )?tyres|"
        # « annule le changement des pneus » = on ne change pas les pneus (et pas « reviens à ton plan »)
        r"\b(annule\w*|annulez|annulation|a nul|enleve|enlever|retire|retirer|supprime\w*|oublie)\b.*\b(pneus?|gommes?)\b|"
        r"\bcancel\w*\b.*\b(tyres?|tires?)\b|\bno (tyre|tire) change",
        t,
    ):
        return ()
    if not re.search(
        r"\b(change|changez|changer|changes|remplace|remplacer|mets|met|mettez|monte|chausse|prepare|preparez|prevois|"
        r"seulement|juste|que|uniquement|neufs?|nouveaux?|change|swap|new|only|just|fit)\b",
        t,
    ):
        return None
    if re.search(r"\b(quatre|4|tous|toutes|all|four)\b", t):
        return (0, 1, 2, 3)
    f, r = bool(re.search(rf"\b({_FRONT})", t)), bool(re.search(rf"\b({_REAR})", t))
    l, d = bool(re.search(rf"\b({_LEFT})\b", t)), bool(re.search(rf"\b({_RIGHT})\b", t))
    one = bool(re.search(r"\b(le|un|l|seul|one) (seul )?(pneu |tyre |tire )?(avant|arriere|front|rear)\b", t)) and not re.search(
        r"\b(les|deux|2|two|both)\b", t
    )
    if not (f or r or l or d):
        # « change les pneus » sans préciser : les quatre
        return (0, 1, 2, 3) if re.search(r"\b(change|changez|changer|remplace|mets|met)\b.*\b(pneus|tyres|tires)\b", t) else None
    fr = [0, 1] if f and not r else [2, 3] if r and not f else [0, 1, 2, 3]  # indices des roues retenues (avant / arrière)
    side = [0, 2] if l and not d else [1, 3] if d and not l else [0, 1, 2, 3]
    w = tuple(i for i in range(4) if i in fr and i in side)
    if one and len(w) > 1 and not (l or d):
        return None  # « le pneu avant » sans côté : trop flou
    return w or None


def tyre_command(t: str, s: Snapshot | None = None) -> str | None:
    w = parse_wheels(t)
    if w is None and re.search(
        r"\b(juste|seulement|uniquement|change|changer|changez|remplace|remplacer)\b.*\bpneus?\b|\bpneus? (creve|crevee|crevaison)", t
    ):
        # « juste le pneu » / « change le pneu crevé » : la ou les roues crevées ; « juste les pneus » : les quatre
        flat = tuple(i for i, f in enumerate(getattr(s, "flat", None) or []) if f)
        if re.search(r"\bpneus\b|\bles pneu", t):
            w = (0, 1, 2, 3)
        elif flat:
            w = flat
    if w is None:
        return None
    if TYRES_SET is None:
        return L("Je ne peux pas changer les pneus pour l'instant.", "I can't change the tyres right now.")
    menu = TYRES_SET(w)
    if not w:
        out = L("C'est noté, on garde les pneus au prochain arrêt.", "Copy, we keep the tyres at the next stop.")
    else:
        what = wheels_text(w)
        out = L(f"C'est noté, on change {what} au prochain arrêt.", f"Copy, we change {what} at the next stop.")
    return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")


NUM_WORDS = {
    "un": 1,
    "premier": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
    "onze": 11,
    "douze": 12,
    "treize": 13,
    "quatorze": 14,
    "quinze": 15,
}


def _wanted_place(t: str) -> int | None:
    """« P6 », « p 6 », « pe six », « le 6e », « la sixième », « position 6 » -> 6."""
    m = re.search(r"\bp ?(\d{1,2})\b|\bposition (\d{1,2})\b|\b(\d{1,2}) ?(e|eme|ieme)\b", t)
    if m:
        return int(next(g for g in m.groups()[:3] if g))
    m = re.search(r"\b(?:pe|pee|peh|p) ?(" + "|".join(NUM_WORDS) + r")\b", t)  # « pe dix », « pédix »
    if m:
        return NUM_WORDS[m.group(1)]
    m = re.search(r"\b(" + "|".join(w[:-1] if w.endswith("e") else w for w in NUM_WORDS if w not in ("un", "premier")) + r")ieme\b", t)
    if m:
        for w, n in NUM_WORDS.items():
            if (w[:-1] if w.endswith("e") else w) == m.group(1):
                return n
    return None


def rival(t: str, s: Snapshot) -> str | None:
    """Question sur une voiture précise : « où est P6 ? », « P2 roule plus vite ? », « dans quel secteur P6 est plus rapide ? »."""
    if re.search(r"\b(je suis|suis je|ma position|ma place)\b", t) and not re.search(
        r"distance|ecart|loin|combien|seconde|derriere|devant|rattrap|avance|retard", t
    ):
        return None  # « je suis P8 ? » = ma position ; « je suis à quelle distance de P8 ? » = la voiture P8
    if re.search(r"\b(quand|a quel tour|dans combien de tours|when)\b", t) and re.search(r"arret|rentr|box|stand|pit|stop", t):
        return None  # « quand P5 va s'arrêter ? » : la stratégie des rivaux (rival_stops)
    n = _wanted_place(t)
    if n is None:
        return None
    me_pos = s.class_position or s.position
    if not s.rivals:
        # AC EVO : pas de liste des autres voitures, seulement l'écart devant / derrière
        if not me_pos:
            return None
        if n == me_pos:
            return L(f"P{n}, c'est toi !", f"P{n}, that's you!")
        if n == me_pos - 1 and s.gap_ahead is not None:
            return L(f"P{n} est {_sec(s.gap_ahead)} devant toi.", f"P{n} is {_sec(s.gap_ahead)} ahead of you.")
        if n == me_pos + 1 and s.gap_behind is not None:
            return L(f"P{n} est {_sec(s.gap_behind)} derrière toi.", f"P{n} is {_sec(s.gap_behind)} behind you.")
        return L(
            f"Dans ce jeu, je ne vois que la voiture juste devant et juste derrière toi, pas P{n}.",
            f"In this game I can only see the car just ahead and just behind you, not P{n}.",
        )
    if n == me_pos and not any(r.get("place") == n for r in s.rivals):
        return L(f"P{n}, c'est toi !", f"P{n}, that's you!")
    # P = position générale si une voiture de ta catégorie l'occupe, sinon position dans ta catégorie
    car = next((r for r in s.rivals if r.get("place") == n), None) or next((r for r in s.rivals if r.get("cpos") == n), None)
    if car is None:
        return L(f"Je ne vois pas de P{n} dans ta catégorie.", f"I can't see a P{n} in your class.")
    name = (car.get("name") or "").split(" ")[-1]
    who = f"P{n}, {name}," if name else f"P{n}"
    parts = []
    g = car.get("gap")
    if car.get("in_pits"):
        parts.append(L(f"{who} est aux stands.", f"{who} is in the pits."))
    elif g is not None and s.last_lap and abs(g) > s.last_lap:
        # 13/12 : « P14 est 197,8 secondes devant toi » : plus d'un tour d'écart, on le dit en tours
        k = int(abs(g) // s.last_lap)
        parts.append(
            L(
                f"{who} a {k} tour{'s' if k > 1 else ''} {'d avance' if g > 0 else 'de retard'} sur toi.".replace("d avance", "d'avance"),
                f"{who} is {k} lap{'s' if k > 1 else ''} {'ahead of' if g > 0 else 'behind'} you.",
            )
        )
    elif g is not None:
        parts.append(
            L(
                f"{who} est {_sec(abs(g))} {'devant' if g > 0 else 'derrière'} toi.",
                f"{who} is {_sec(abs(g))} {'ahead of' if g > 0 else 'behind'} you.",
            )
        )
    elif not car.get("laps_diff"):
        parts.append(
            L(
                f"Je n'ai pas encore l'écart avec {who.rstrip(',')}, il me faut un tour complet.",
                f"I don't have the gap to {who.rstrip(',')} yet, I need a full lap.",
            )
        )
    else:
        parts.append(L(f"{who} n'est pas dans le même tour que toi.", f"{who} isn't on the same lap as you."))
    mine, his = s.last_lap, car.get("last_lap")
    if mine and his and abs(his - mine) > 0.12 * mine:
        mine = his = None  # tour avec arrêt au stand ou incident (13/12 : « 148 secondes plus vite ») : pas de comparaison
    if mine and his:
        d = his - mine
        if abs(d) < 0.1:
            parts.append(L("Vous tournez dans le même rythme.", "You're lapping at the same pace."))
        else:
            sec = f"seconde{'s' if abs(d) >= 2 else ''}"
            if d < 0:
                parts.append(
                    L(
                        f"Il tourne {_f(abs(d))} {sec} plus vite que toi au dernier tour.",
                        f"He was {_f(abs(d))} s quicker than you last lap.",
                    )
                )
            else:
                parts.append(
                    L(
                        f"Il tourne {_f(abs(d))} {sec} moins vite que toi au dernier tour.",
                        f"He was {_f(abs(d))} s slower than you last lap.",
                    )
                )
    if re.search(r"secteur|perd|plus rapide|plus vite|gagne|sector", t):
        a, b = s.sectors, car.get("sectors")
        if a and b and all(a) and all(b):
            diffs = [b[i] - a[i] for i in range(3)]
            i = min(range(3), key=lambda k: diffs[k])
            if diffs[i] < -0.05:
                parts.append(
                    L(
                        f"Il te prend le plus de temps dans le secteur {i + 1}, {_f(-diffs[i])} seconde.",
                        f"He's quickest against you in sector {i + 1}, {_f(-diffs[i])} s.",
                    )
                )
            else:
                parts.append(L("Tu es plus rapide que lui dans les trois secteurs.", "You're quicker than him in all three sectors."))
    return " ".join(parts)


# Erreurs de reconnaissance vues dans les vraies questions des joueurs (dossier questions, 30/11/2026) :
# ce que Whisper entend -> ce que le pilote a dit. Appliqué au texte normalisé (minuscules, sans accents).
FIXES = [
    (r"\bcommencons mes pneus\b|\bcomment son mes pneus\b|\bcomment sont les pneus\b", "comment sont mes pneus"),
    (r"\b(et )?t as des pneus\b|\betat de pneus?\b|\bles etats des pneus\b", "etat des pneus"),
    (r"\bon (ne )?repart pas\b", "on ne repare pas"),
    (r"\b(reostande?|reostante|reaustande?|rheostat)\b", "arret au stand"),
    (r"\bassez descendre\b|\bassez de sang\b", "assez d essence"),
    (r"\b(combien est|ou est|ou en est) (pa|p a|pe un|p un|pin)\b", "\\1 p1"),
    # « répare » entendu à la place de « prépare » quand il s'agit d'essence / de l'arrêt (on ne répare pas l'essence)
    (
        r"\brepare(s|z)?( moi)? (le |la |l |les |du |de l )?(carburant|essence|plein|plan|ravitaillement|litres?|\d+ litres?)\b",
        "prepare\\2 \\3\\4",
    ),
    (r"\bprepare( moi)? le (plan|plein)( au stand)?\b", "prepare l arret au stand"),
    (r"^mes temps$", "mes temps au tour"),
    (r"^(est ce que )?(j ai |on a )?assez d essence( tu crois)?$", "est ce que j ai assez d essence pour finir"),
    # « j'ai assez pour finir ? » sans dire « essence » (page Aide, 13/12)
    (
        r"^(est ce que )?(j ai |on a |j en ai )?assez pour (finir|aller au bout|tenir jusqu a la fin)( la course)?$",
        "est ce que j ai assez d essence pour finir",
    ),
    (r"\bpenalite d ete\b", "penalite"),
    # questions enregistrées du 04 au 06/12 (en listes : l'outil de traduction prend les paires entre parenthèses
    # pour des phrases français / anglais)
    [r"\bech ?p ?(\d+)\b", "ecart avec p\\1"],
    [r"\bpersonnes? de degats\b", "pourcentage de degats"],
    [r"\btemps de qualifier\b", "temps de qualif"],
    # 11/12 : « À combien est P5 ? » entendu « À combien, EP5 ? »
    [r"\b(a )?combien (est |e )?e ?p ?(\d+)\b", "a combien est p\\3"],
    # 13/12 (journaux de Laurent et d'un joueur) : « prépare mon pizzerie », « mets le plat »
    [r"\b(pizzerie|pizzeria|pizzeri|hypite|reopite|pitte|pitstop)\b", "pit stop"],
    [
        r"^((bon |ok )?(mets|met)( moi)?) le (plat|plan)\b",
        "\\1 le plein",
    ],  # 15/12 (ACC) : « essence » entendu « Défense » (seul : en course, « défense » n'est pas une question)
    [r"^(la |ma )?(defense|des sens|de sens)$", "essence"],
    # 30/12 (Kinou) : « Températurepeneur », « Température pénale », « température peneuse »
    [r"\btemperature ?(des |de mes )?(pe ?neu\w*|penale\w*|pneur\w*|peneur\w*)", "temperature des pneus"],
    [r"\btamperature\b", "temperature"],
    [r"\bje perds du (arriere|avant)\b", r"je perds l \1"],  # 29/12 (joueur : « Je perds du arrière. » pas compris)
]


def fix_mishearing(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip()  # « à combien, EP5 ? » -> « a combien  ep5 » : la virgule laissait deux espaces
    for pat, rep in FIXES:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t).strip()


# Pour retrouver la question la plus proche quand rien ne correspond (« et ça dipne »…) : quelques phrases types par sujet.
CANON = [
    ("comment sont mes pneus", "tyres"),
    ("etat des pneus", "tyres"),
    ("usure des pneus", "tyres"),
    ("temperature des pneus", "tyres"),
    ("combien d essence", "fuel"),
    ("il me reste combien d essence", "fuel"),
    ("assez d essence pour finir", "to_finish"),
    ("quand est ce que je rentre au stand", "pit"),
    ("a quel tour je m arrete", "pit"),
    ("prepare l arret au stand", "pit"),
    ("les ecarts", "gaps"),
    ("ecart devant", "gaps"),
    ("ecart derriere", "gaps"),
    ("ma position", "position"),
    ("je suis combien", "position"),
    ("est ce que j ai des degats", "repairs"),
    ("les degats", "repairs"),
    ("la meteo", "weather"),
    ("il va pleuvoir", "weather"),
    ("mes temps au tour", "laptimes"),
    ("mon meilleur tour", "record"),
    ("dans quel secteur je perds du temps", "sectors"),
    ("mes freins", "brakes"),
]


STOP_WORDS = {
    "et",
    "est",
    "ce",
    "c",
    "que",
    "qu",
    "j",
    "je",
    "tu",
    "t",
    "le",
    "la",
    "les",
    "l",
    "de",
    "des",
    "du",
    "d",
    "mes",
    "ma",
    "mon",
    "a",
    "au",
    "en",
    "il",
    "me",
    "ai",
    "as",
    "un",
    "une",
    "on",
    "pour",
    "quand",
    "combien",
}


def closest_topic(t: str) -> tuple[str | None, float]:
    """La question type la plus proche (mots et lettres), avec un score de 0 à 1."""
    import difflib

    best, score = None, 0.0
    for phrase, topic in CANON:
        r = difflib.SequenceMatcher(None, t, phrase).ratio()
        if r > score:
            best, score = topic, r
    return best, score


def _log_unclear(raw: str, t: str) -> None:
    """Garde les phrases non comprises (sur le PC seulement) pour ajouter les façons de dire des joueurs."""
    print(f"  [pas compris] {raw}")
    try:
        from paths import LOCAL

        d = LOCAL / "questions"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "pas_compris.txt", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{raw}\n")
    except Exception:
        pass


def ratio_command(t: str, s=None, p=None) -> str | None:
    """« mets le ratio à 0,96 » (et « … et 100 % de VE ») : ratio d'essence voulu au prochain arrêt."""
    m = re.search(r"(?<!pa)ratio\D{0,30}?\b([01])(?: virgule | |[.,])(\d{1,2})\b", t)
    if not m or re.search(r"^(quel|combien|est ce|c est quoi)|\b(est|etait|il est) (a|de)\b", t):
        return None
    v = int(m.group(1)) + int(m.group(2)) / (10 ** len(m.group(2)))
    if not 0.05 <= v <= 1.2:
        return None
    if RATIO_SET is None:
        return L("Je ne peux pas changer le menu des stands pour l'instant.", "I can't change the pit menu right now.")
    rest = t[: m.start()] + " " + t[m.end() :]
    menu = RATIO_SET(v, False)  # le menu est réglé une fois, avec l'énergie si elle est demandée aussi
    other = amount_command(rest, s) if re.search(r"\b(ve|ev|nrg|energie|energy|plein|\d+)\b", rest) else None
    if not other:
        menu = RATIO_SET(v, True)
    vs = f"{v:.2f}"
    out = L(f"C'est noté, ratio d'essence à {vs.replace('.', ',')} au prochain arrêt.", f"Copy, fuel ratio {vs} at the next stop.")
    if other:
        return out + " " + other.replace(L("C'est noté, ", "Copy, "), L("Et ", "And "))
    return out + (L(" Je corrige le menu des stands.", " Updating the pit menu.") if menu else "")


def answer(text: str, s: Snapshot, p: Plan) -> str:
    global LAST_TEXT
    text = i18n.understand(text)  # autres langues : leurs tournures deviennent la question française
    c = command(text)
    if c:
        return c
    t = _norm(text).strip()
    if not t:
        return L("Je n'ai rien entendu, répète.", "I didn't hear anything, say again.")
    if not i18n.en():
        t = fix_mishearing(t)
    # « le carrossage avant est déjà au minimum » : on le retient et on arrête de le proposer
    if re.search(r"\b(deja|suis|est|sommes|on est|c est|already|i m|it s)\b", t):
        try:
            import driverlimits as dl
            import behavior as _bh

            got = dl.parse(t, _bh.LAST_PARAM)
        except Exception:
            got = None
        if got:
            param, side = got
            dl.remember(getattr(s, "car", "") or "", param, side)
            mot = {"min": L("au minimum", "at minimum"), "max": L("au maximum", "at maximum")}.get(side, L("au bout", "at its limit"))
            return L(
                f"Bien noté, {dl.say_name(param)} est déjà {mot}. Je ne te le propose plus sur cette voiture.",
                f"Copy, {dl.say_name(param, False)} is already {mot}. I won't suggest it again on this car.",
            )
    # un seul mot souvent mal compris par la reconnaissance (« écart » → « et car », « écard », « les cartes »…)
    if (
        len(t.split()) <= 3
        and re.fullmatch(r"\s*(les? |l |des |et |eh |e )?(e ?)?(c|k)ar(t|d|re|te)?s?( [a-z]+)?\s*", t)
        and not re.search(r"essence|carbu|carros|carte des|carto", t)
        and _wanted_place(t) is None
    ):
        t = "ecart"
    if re.fullmatch(r"\s*(les? )?gaps?\s*", t):
        t = "ecart"
    LAST_TEXT = t
    if re.search(r"\bpourquoi\b|why", t) and re.search(r"plein|essence|energi|carbu|ravitaill|strategi|arret|stand|pneu|50", t):
        return why_strategy(s, p)
    if re.search(CLIP_RX, t):
        return clip_now(s, p)  # « garde ce moment » : clip OBS des dernières secondes
    if re.search(SETUP_SAVE, t):
        return setup_save(s)
    from pilotes import PILOTES

    r = PILOTES.reponse(t, s, _wanted_place(t))  # « note ce pilote dangereux », « oublie ce pilote »…
    if r:
        return r
    if s.on_track and re.search(REJOIN_RX, t) and re.search(HYPOTHETICAL_RX, t):
        return rejoin(s, p)  # « si je rentre maintenant, je ressors où / dans le trafic ? » : avant le trafic et les ordres
    if TRAFFIC_INFO and re.search(r"\b(trafic|traffic|bouchon)\b", t):
        return TRAFFIC_INFO()  # « il y a beaucoup de trafic ? » (13/12, joueur)
    # 25/12 (journal d'un joueur) : « pas de réparation » contient « ratio » (répa-RATIO-n) et finissait en conseil de
    # ratio d'essence, sans retirer la réparation du menu (« moratio » reste compris : mauvaise écoute de « mon ratio »)
    if re.search(r"(?<!pa)ratio", t) and not re.search(r"\b(pont|boite|vitesse|gear)", t):
        r = ratio_command(t, s, p)
        if r:
            return r
        if RATIO_INFO:
            return RATIO_INFO()  # « quel est mon ratio ? », « calcule mon ratio d'essence » (13/12)
    st = strategy_command(t, s, p)
    if st:
        return st
    # ordres pour le prochain arrêt : réparations et/ou essence (« répare mais sans ravitaillement »)
    f = fuel_command(t)
    a = None if f else amount_command(t, s, p)
    r = repair_command(t)
    cp = compound_command(t)
    w = None if cp else tyre_command(t, s)
    orders = [x for x in (r, cp, w, f, a) if x]
    if orders:
        # « répare, change les avants et pas d'essence » : une seule phrase, « je corrige le menu » une fois à la fin
        tail = [L(" Je corrige le menu des stands.", " Updating the pit menu.")]
        fix = any(tail[0] in o for o in orders)
        body = [o.replace(tail[0], "") for o in orders]
        noted, also = L("C'est noté, ", "Copy, "), L("Et ", "And ")
        body = [body[0]] + [b.replace(noted, also) for b in body[1:]]
        nxt = L(" au prochain arrêt", " at the next stop")
        body = [b.replace(nxt, "") for b in body[:-1]] + body[-1:]
        return " ".join(body) + (tail[0] if fix else "")
    k = cancel_command(t)
    if k:
        return k
    k = race_fuel_command(t, s)
    if k:
        return k
    if not s.on_track and getattr(s, "team", None):
        r = team_answer(t, s.team)
        if r:
            return r
    if not s.on_track and re.search(next(pat for pat, fn in TOPICS if fn is weather), t):
        r = weather_garage(s, p)
        if r:
            return r
    if not s.on_track and re.search(SETUP_ASK, t):
        # 23/12 (tuto) : au garage, après la course, « qu'est-ce que tu changerais au setup » répondait « je n'ai pas
        # encore de données, monte dans la voiture » : l'analyse des tours qu'on vient de faire est encore là
        r = setup_after()
        if r:
            return r
    if not s.on_track:
        # hors piste, « comment ça va » est une politesse, pas une demande de point complet
        polite = bool(re.search(r"\bca va\b|comment vas tu|how are you", t))
        asks_data = any(re.search(pattern, t) for pattern, fn in TOPICS if not (polite and fn is status))
        said = chat(t, s, alone=not asks_data)
        if asks_data:
            said.append(L("Je n'ai pas encore de données, monte dans la voiture.", "No data yet, get in the car."))
        if said:
            return " ".join(said)
        return L(
            "Je t'entends, mais je n'ai pas compris. Une fois en piste, demande-moi l'essence, les pneus, "
            "le stand, les écarts, la position ou la météo.",
            "I hear you, but I didn't get that. Once you're on track, ask me about fuel, tyres, pit stop, gaps, position or weather.",
        )
    rv = rival(t, s)
    if rv:
        return rv
    global QUESTION_TEXT
    QUESTION_TEXT = t
    said = chat(t, s, alone=not any(re.search(pattern, t) for pattern, _ in TOPICS))
    replies = []
    for pattern, fn in TOPICS:
        if re.search(pattern, t) and fn not in [r[0] for r in replies]:
            if fn is gaps and any(r[0] in (sectors, sectors_ahead, sectors_behind) for r in replies):
                continue
            if fn is sectors and any(r[0] in (sectors_ahead, sectors_behind) for r in replies):
                continue
            if fn is sectors and any(r[0] is coaching for r in replies) and REFLAP and REFLAP.ref and REFLAP.last_cmp:
                continue  # « où je perds du temps » : le coaching dit déjà la comparaison au meilleur tour (pas deux fois)
            if fn is laptimes and any(r[0] is record for r in replies):
                continue
            if fn is gaps and any(r[0] in (who_ahead, who_behind, leader) for r in replies):
                continue
            if fn in (repairs, pit) and any(r[0] is repair_time for r in replies):
                continue
            if fn is pit and any(r[0] is stops_count for r in replies):
                continue
            if fn in (pit, gaps, stops_count, who_ahead, who_behind, rival_stops, position) and any(r[0] is rejoin for r in replies):
                continue  # « où je ressors si je rentre ? » : la réponse dit déjà la place et les voitures autour
            if fn is pit_command and any(r[0] is rejoin for r in replies) and re.search(HYPOTHETICAL_RX, t):
                continue  # « si je rentre maintenant… » : une question, pas un ordre
            if fn in (pit, gaps, stops_count, who_ahead, who_behind) and any(r[0] is rival_stops for r in replies):
                continue  # « quand s'arrête la voiture devant ? » : la réponse des rivaux suffit
            if fn is laptimes and any(r[0] in (pace_rank, lap_valid) for r in replies):
                continue
            if fn is position and any(r[0] in (leader, field_size) for r in replies):
                continue
            if fn is laps and any(r[0] is flags for r in replies):
                continue
            if fn is behavior and any(r[0] is brakes for r in replies):
                continue
            if fn in (brakes, behavior) and any(r[0] is brake_bias for r in replies):
                continue
            if fn in (fuel, energy, pit, laps) and any(r[0] is to_finish for r in replies):
                continue
            if fn in (fuel, energy, pit, laps, repairs) and any(r[0] is penalty for r in replies):
                continue
            replies.append((fn, fn(s, p)))
    if not replies and not said:
        topic, score = closest_topic(t)
        fn = globals().get(topic) if topic else None
        if fn and score >= 0.72:
            return fn(s, p)  # presque la même phrase qu'une question connue
        _log_unclear(text, t)
        # longue phrase sans question claire (tu parlais peut-être à quelqu'un d'autre) : on demande de répéter
        if len(t.split()) > 9:
            return L(
                "Je n'ai pas compris ta question. Pose-la-moi en une phrase courte.",
                "I didn't get your question. Ask me in one short sentence.",
            )
        shared = set(t.split()) & {w for ph, tp in CANON if tp == topic for w in ph.split()} - STOP_WORDS
        if fn and score >= 0.55 and shared:
            names = {
                "tyres": ("Les pneus ?", "Tyres?"),
                "fuel": ("L'essence ?", "Fuel?"),
                "to_finish": ("L'essence pour finir ?", "Fuel to the end?"),
                "pit": ("L'arrêt au stand ?", "The pit stop?"),
                "gaps": ("Les écarts ?", "The gaps?"),
                "position": ("Ta position ?", "Your position?"),
                "repairs": ("Les dégâts ?", "Damage?"),
                "weather": ("La météo ?", "The weather?"),
                "laptimes": ("Tes temps ?", "Your lap times?"),
                "record": ("Ton record ?", "Your best lap?"),
                "sectors": ("Les secteurs ?", "Sectors?"),
                "brakes": ("Les freins ?", "Brakes?"),
            }
            fr, en = names.get(topic, ("", ""))
            return L(f"Pas sûr d'avoir compris. {fr} Répète-moi.", f"Not sure I got that. {en} Say again.")
        # phrase courte incomprise : une demande courte (le point complet prenait 10 s de radio pour rien)
        return L("Pas compris, répète ?", "Didn't get that, say again?")
    texts = []
    for r in replies[:3]:
        if r[1] not in texts:  # deux sujets qui donnent la même réponse (« si je rentre maintenant » : essence et stand)
            texts.append(r[1])
    return " ".join(said + texts)
