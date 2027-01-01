"""
Menu des stands de LMU (étape 4) : Jessica règle l'arrêt toute seule.

Lecture  : GET  /rest/garage/PitMenu/receivePitMenu  (liste des lignes du menu)
Écriture : POST /rest/garage/PitMenu/loadPitMenu     (même liste, valeurs modifiées)
Chaque ligne : {"PMC Value": id, "name": "FUEL:", "currentSetting": index, "settings": [{"text": ...}, ...]}
  id 7  = essence (niveau voulu APRÈS l'arrêt, ex. "41l/15 laps")
  id 8  = pneus (0 = "Aucun changement", puis "Neuf Medium", "Neuf Mouillé"...)
  id 2  = réparations
Après écriture on relit le menu pour vérifier que LMU a bien pris les valeurs.
"""

from __future__ import annotations

import json
import math
import re
import threading
import time
import urllib.error
import urllib.request

from i18n import L

BASE = "http://localhost:6397"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
FUEL, TIRES, DAMAGE = 7, 8, 2
WHEELS = (13, 14, 15, 16)  # FL TIRE, FR TIRE, RL TIRE, RR TIRE : un pneu à la fois


def _req(method: str, path: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(
        BASE + path, data=data, method=method, headers={"Content-Type": "application/json", "Accept": "application/json"}
    )
    with _OPENER.open(r, timeout=3) as resp:
        raw = resp.read().decode("utf-8", "replace")
        return resp.status, (json.loads(raw) if raw.strip().startswith(("[", "{")) else raw)


def read_menu() -> list:
    status, j = _req("GET", "/rest/garage/PitMenu/receivePitMenu")
    return j if isinstance(j, list) else []


def _item(menu: list, pmc: int):
    return next((it for it in menu if it.get("PMC Value") == pmc), None)


def _liters(text: str) -> float | None:
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", text or "")
    return float(m.group(1).replace(",", ".")) if m else None


def _pct(text: str) -> float | None:
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*%", text or "")
    return float(m.group(1).replace(",", ".")) if m else None


def _energy_item(menu: list):
    """Voitures à énergie virtuelle (GT3, Hypercars) : la ligne « VIRTUAL ENERGY » en %, c'est elle qui compte.
    La ligne 7 y est le « FUEL RATIO », à ne jamais prendre pour des litres."""
    return next(
        (
            it
            for it in menu
            if "ENERGY" in (it.get("name") or "").upper() and any(_pct(x.get("text")) is not None for x in it.get("settings", []))
        ),
        None,
    )


RATIO_LAPS = (0.2, 0.5)  # marge d'essence sur un plein d'énergie, en tours : au moins 0,2, au plus 0,5 (retour joueur)


def ratio_item(menu: list):
    return next((it for it in menu if "RATIO" in (it.get("name") or "").upper()), None)


def _num(text) -> float | None:
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*$", str(text or ""))
    return float(m.group(1).replace(",", ".")) if m else None


def ratio_target(cur, f0, e0, fpl, epl) -> tuple[float, float] | None:
    """« Fuel ratio » visé (Hypercars, GT3), en (mini, maxi). L'essence mise au stand est proportionnelle à
    ratio × énergie : au départ du relais on avait f0 litres pour e0 d'énergie (0..1) avec le ratio `cur`.
    Sur un plein d'énergie (100 %), l'essence doit durer entre 0,2 et 0,5 tour de plus que l'énergie,
    avec la conso mesurée (fpl litres et epl d'énergie par tour)."""
    if not (cur and f0 and e0 and fpl and epl) or min(cur, f0, e0, fpl, epl) <= 0:
        return None
    per_ratio = f0 / (cur * e0)  # litres pour un plein d'énergie avec un ratio de 1
    lo, hi = ((1 / epl + m) * fpl / per_ratio for m in RATIO_LAPS)
    return (lo, hi) if 0.05 <= lo <= 1.2 else None


def ratio_laps(r: float, f0, e0, cur, fpl, epl) -> float:
    """Marge (en tours) sur un plein d'énergie avec le ratio r."""
    return r * f0 / (cur * e0) / fpl - 1 / epl


def plan_menu(
    menu: list,
    fuel_total: float | None,
    tyres: str | None,
    compound: str,
    repair,
    energy_total: float | None = None,
    energy_now: float | None = None,
    ratio: tuple[float, float] | None = None,
) -> tuple[list, list]:
    """repair : None = on ne touche pas, False = « Ne pas réparer », "body" = carrosserie, "all" = tout réparer."""
    """Retourne (menu modifié, liste de ce qui change en clair). tyres : None/"keep"/"same"/"Wet"/"dry".
    fuel_total == 0 : on n'ajoute rien (essence ou énergie). energy_total : niveau d'énergie voulu (0..1)."""
    menu = json.loads(json.dumps(menu))  # copie
    changes = []
    ve = _energy_item(menu)
    it = None if ve else _item(menu, FUEL)
    if it and "RATIO" in (it.get("name") or "").upper():
        it = None
    if ve and (fuel_total == 0 or energy_total is not None):
        opts = [(i, _pct(x.get("text"))) for i, x in enumerate(ve["settings"])]
        opts = [(i, v) for i, v in opts if v is not None]
        if opts:
            if fuel_total != 0 and energy_total is not None and energy_now is not None and energy_total <= energy_now:
                fuel_total = 0  # assez d'énergie pour finir : on n'en remet pas (et on ne vise pas plus bas)
            if fuel_total == 0:  # on n'ajoute rien : le niveau le plus haut qui ne dépasse pas ce qu'on a déjà
                cur = (energy_now or 0) * 100
                low = [o for o in opts if o[1] <= cur + 0.5]
                idx, v = max(low, key=lambda o: o[1]) if low else min(opts, key=lambda o: o[1])
                changes.append(L("pas d'énergie", "no energy"))
            else:
                want = energy_total * 100
                ok = [o for o in opts if o[1] >= want]
                idx, v = min(ok, key=lambda o: o[1]) if ok else max(opts, key=lambda o: o[1])
                changes.append(L(f"énergie à {v:.0f} %", f"energy to {v:.0f} %"))
            ve["currentSetting"] = idx
    ri = ratio_item(menu) if ratio and ve and fuel_total != 0 else None
    ropts = [(i, _num(x.get("text"))) for i, x in enumerate((ri or {}).get("settings", []))]
    ropts = [(i, v) for i, v in ropts if v is not None]
    if ropts:
        lo, hi = ratio
        # le plus grand ratio qui reste sous la marge maxi, sinon le plus petit au-dessus de la marge mini
        ok = [o for o in ropts if lo - 1e-6 <= o[1] <= hi + 1e-6]
        up = [o for o in ropts if o[1] >= lo - 1e-6]
        ridx, rv = max(ok, key=lambda o: o[1]) if ok else min(up, key=lambda o: o[1]) if up else max(ropts, key=lambda o: o[1])
        if ri["currentSetting"] != ridx:
            ri["currentSetting"] = ridx
            rs = f"{rv:.2f}"
            changes.append(L(f"ratio d'essence à {rs.replace('.', ',')}", f"fuel ratio to {rs}"))
    if it and fuel_total == 0:  # le pilote a dit « pas d'essence » : niveau le plus bas = on n'ajoute rien
        opts = [(i, _liters(s.get("text"))) for i, s in enumerate(it["settings"])]
        opts = [(i, l) for i, l in opts if l is not None]
        if opts:
            it["currentSetting"] = min(opts, key=lambda o: o[1])[0]
            changes.append(L("pas d'essence", "no fuel"))
    elif it and fuel_total is not None:
        opts = [(i, _liters(s.get("text"))) for i, s in enumerate(it["settings"])]
        opts = [(i, l) for i, l in opts if l is not None]
        if opts:
            # plus petit niveau qui couvre le besoin, sinon le plein
            ok = [o for o in opts if o[1] >= fuel_total]
            idx, lit = min(ok, key=lambda o: o[1]) if ok else max(opts, key=lambda o: o[1])
            if it["currentSetting"] != idx:
                it["currentSetting"] = idx
            changes.append(L(f"réservoir à {lit:.0f} litres", f"tank to {lit:.0f} litres"))
    it = _item(menu, TIRES)
    if isinstance(tyres, tuple):  # ordre du pilote, pneu par pneu
        return _plan_wheels(menu, tyres, compound, changes, repair)
    if it and tyres:
        idx = 0
        if tyres != "keep":
            want = None if tyres in ("same", "dry") else tyres
            cur = (compound or "").strip().lower()
            for i, s in enumerate(it["settings"]):
                t, typ = s.get("text", ""), (s.get("type") or "")
                if i == 0 or s.get("isUsed") or "INVALID" in t.upper() or "mixte" in t.lower():
                    continue  # « Pneus mixtes » : simple résumé quand les roues diffèrent, pas un train de pneus
                if want == "Wet" and typ == "Wet":
                    idx = i
                    break
                if tyres == "same" and typ.lower() == cur:
                    idx = i
                    break
                if tyres == "dry" and typ != "Wet":
                    idx = i
                    break
            if idx == 0 and tyres == "same":  # composé actuel introuvable : premier pneu sec neuf
                idx = next(
                    (
                        i
                        for i, s in enumerate(it["settings"])
                        if i
                        and not s.get("isUsed")
                        and s.get("type") != "Wet"
                        and "INVALID" not in s.get("text", "").upper()
                        and "mixte" not in s.get("text", "").lower()
                    ),
                    0,
                )
        it["currentSetting"] = idx
        typ = (it["settings"][idx].get("type") or "") if idx else ""
        changes.append(
            L("on garde les pneus", "keep the tyres")
            if idx == 0
            else L("pneus pluie neufs", "new wet tyres")
            if typ == "Wet"
            else L(f"pneus neufs {typ.lower()}", f"new {typ.lower()} tyres").strip()
        )
    return _plan_damage(menu, changes, repair)


def _plan_damage(menu: list, changes: list, repair) -> tuple[list, list]:
    it = _item(menu, DAMAGE)
    if it and repair:
        print(f"  Menu stand, réparations possibles : {[s.get('text') for s in it.get('settings', [])]}")
    if it and repair and len(it["settings"]) > 1:
        opts = [(i, s.get("text", "").lower()) for i, s in enumerate(it["settings"])]
        opts = [
            (i, t)
            for i, t in opts
            if ("répar" in t or "repair" in t or "fix" in t) and not any(n in t for n in ("ne pas", "not", "no ", "aucun"))
        ]
        # LMU : « Ne pas réparer », « Réparer la carrosserie », « Tout réparer »
        want_all = repair == "all"
        pick = next(
            (o for o in opts if any(k in o[1] for k in (("tout", "all", "full") if want_all else ("carross", "body", "aero")))), None
        )
        pick = pick or (opts[-1] if want_all and opts else opts[0] if opts else None)
        if pick:
            it["currentSetting"] = pick[0]
            got_all = any(k in pick[1] for k in ("tout", "all", "full"))  # certaines voitures (GT3) n'ont pas « Tout réparer »
            changes.append(L("on répare tout", "full repairs") if got_all else L("réparation de la carrosserie", "bodywork repairs"))
    if it and repair is False and len(it["settings"]) > 1:  # le pilote a dit « pas de réparation »
        idx = next(
            (
                i
                for i, s in enumerate(it["settings"])
                if any(n in s.get("text", "").lower() for n in ("ne pas", "pas de", "not", "no ", "none", "aucun"))
            ),
            0,
        )
        it["currentSetting"] = idx
        changes.append(L("pas de réparation", "no repairs"))
    return menu, changes


def _new_tyre_index(settings: list, compound: str) -> int:
    """Indice du pneu neuf du même type que celui monté (sinon le premier sec neuf)."""
    cur = (compound or "").strip().lower()
    ok = [
        (i, s)
        for i, s in enumerate(settings)
        if i and not s.get("isUsed") and "INVALID" not in s.get("text", "").upper() and "mixte" not in s.get("text", "").lower()
    ]
    same = next((i for i, s in ok if cur and (cur in (s.get("type") or "").lower() or cur in s.get("text", "").lower())), None)
    dry = next((i for i, s in ok if (s.get("type") or "") != "Wet" and "mouill" not in s.get("text", "").lower()), None)
    return same or dry or 0


WHEEL_NAMES = ("FL TIRE:", "FR TIRE:", "RL TIRE:", "RR TIRE:")


def _text(it: dict | None, idx) -> str:
    try:
        return str(it["settings"][idx].get("text", "")).strip()
    except (TypeError, IndexError, KeyError):
        return ""


def _mismatches(new: list, check: list) -> tuple[list, dict]:
    """Lignes importantes dont la valeur relue n'est pas celle écrite. On compare le TEXTE du choix (« Neuf Medium »),
    pas son numéro : la liste des choix peut changer après l'écriture (jeux de pneus en ligne). La ligne TIRES
    (tous les pneus) n'est qu'un résumé quand on règle roue par roue : on ne la compte pas si les 4 roues sont bonnes.
    Renvoie (noms, {nom: (voulu, lu, est_une_roue)})."""
    bad, detail = [], {}
    for it in new:
        pmc = it["PMC Value"]
        if not (pmc in (FUEL, TIRES, DAMAGE) + WHEELS or "ENERGY" in (it.get("name") or "").upper()):
            continue
        c = _item(check, pmc)
        if not c:
            continue
        want, got = _text(it, it["currentSetting"]), _text(c, c["currentSetting"])
        same = (want.lower() == got.lower()) if (want and got) else c["currentSetting"] == it["currentSetting"]
        if not same:
            bad.append(it["name"])
            detail[it["name"]] = (want, got, pmc in WHEELS)
    wheels_ok = all(n not in bad for n in WHEEL_NAMES) and any(_item(new, w) for w in WHEELS)
    if wheels_ok and "TIRES:" in bad:
        bad.remove("TIRES:")
        detail.pop("TIRES:", None)
    return bad, detail


def _fix_by_text(new: list, check: list) -> list:
    """Dans le menu relu `check`, remet sur chaque ligne de pneus / essence le choix voulu, retrouvé par son texte.
    Renvoie les noms des lignes corrigées (check est modifié sur place)."""
    fixed = []
    for it in new:
        pmc = it["PMC Value"]
        if pmc not in (FUEL, TIRES) + WHEELS:
            continue
        c = _item(check, pmc)
        want = _text(it, it["currentSetting"]).lower()
        if not c or not want or _text(c, c["currentSetting"]).lower() == want:
            continue
        idx = next((i for i, x in enumerate(c.get("settings") or []) if str(x.get("text", "")).strip().lower() == want), None)
        if idx is not None:
            c["currentSetting"] = idx
            fixed.append(it.get("name", str(pmc)))
    return fixed


def _wheels_said(names: list, lang: str = "fr") -> str:
    fr = {"FL TIRE:": "l'avant gauche", "FR TIRE:": "l'avant droit", "RL TIRE:": "l'arrière gauche", "RR TIRE:": "l'arrière droit"}
    en = {"FL TIRE:": "the front left", "FR TIRE:": "the front right", "RL TIRE:": "the rear left", "RR TIRE:": "the rear right"}
    if set(names) == {"RL TIRE:", "RR TIRE:"}:
        return "l'arrière" if lang == "fr" else "the rear"
    if set(names) == {"FL TIRE:", "FR TIRE:"}:
        return "l'avant" if lang == "fr" else "the front"
    w = [(fr if lang == "fr" else en)[n] for n in names if n in fr]
    return (" et " if lang == "fr" else " and ").join(w)


def _plan_wheels(menu: list, wheels: tuple, compound: str, changes: list, repair) -> tuple[list, list]:
    from questions import wheels_text

    per = [_item(menu, pmc) for pmc in WHEELS]
    allw = _item(menu, TIRES)
    # 12/12 : en ligne, plus aucun pneu neuf proposé (« Aucun changement », « INVALID »…) : Apex annonçait « 4 pneus neufs »
    # puis « je n'ai pas réussi à régler le menu ». On ne touche plus aux pneus et on le dit.
    lines = [x for x in [allw, *per] if x]
    if wheels and lines and not any(_new_tyre_index(x["settings"], compound) for x in lines):
        changes.append(L("plus de pneus neufs disponibles, on garde les pneus", "no new tyres left, keeping the tyres"))
        return _plan_damage(menu, changes, repair)
    if wheels and len(wheels) < 4 and not all(per):
        changes.append(
            L("pas de choix pneu par pneu sur cette voiture, je change les quatre", "no tyre-by-tyre choice on this car, changing all four")
        )
        wheels = (0, 1, 2, 3)
    if allw is not None:
        if not wheels:
            allw["currentSetting"] = 0
        elif len(wheels) == 4:
            allw["currentSetting"] = _new_tyre_index(allw["settings"], compound)
        else:  # « Pneus mixtes » : c'est la ligne de chaque roue qui compte
            mixed = next(
                (i for i, s in enumerate(allw["settings"]) if "mixte" in s.get("text", "").lower() or "mixed" in s.get("text", "").lower()),
                None,
            )
            if mixed is not None:
                allw["currentSetting"] = mixed
    for k, it in enumerate(per):
        if it:
            it["currentSetting"] = _new_tyre_index(it["settings"], compound) if k in wheels else 0
    changes.append(
        wheels_text(wheels)
        if not wheels
        else L("4 pneus neufs", "four new tyres")
        if len(wheels) == 4
        else L(f"pneus neufs : {wheels_text(wheels)}", f"new tyres: {wheels_text(wheels)}")
    )
    menu, changes = _plan_damage(menu, changes, repair)
    return menu, changes


def orders_open(s) -> bool:
    """Le menu des stands peut-il encore être réglé ? Plus après le drapeau à damier (la séance est finie)."""
    return not (getattr(s, "done", False) or (getattr(s, "session", "") == "course" and getattr(s, "game_phase", 0) == 8))


class PitCrew:
    """Règle le menu des stands au moment du « box » (mode Auto) ou à la demande."""

    def __init__(self, cfg: dict, demo: bool = False) -> None:
        self.cfg = cfg
        self.demo = demo
        self.mode = cfg.get("pit_auto", "demande")  # "auto" / "demande" / "off" (par défaut : à la demande, retours joueurs)
        self.done_for = None  # n° d'arrêt déjà préparé
        self.no_fuel_for = None  # n° d'arrêt pour lequel le pilote a dit « pas d'essence »
        self.tyres_for = None  # (n° d'arrêt, roues) : « change juste les deux avant »
        self.amount_for = None  # (n° d'arrêt, litres|None, énergie|None) : « énergie à 100 % »
        self.compound_for = None  # (n° d'arrêt, "Wet"|"dry") : « mets les pneus pluie »
        self.ratio_force = None  # (n° d'arrêt, ratio) : « mets le ratio à 0,96 »
        self.status = ""  # pour le tableau de bord
        self.busy = False
        self.say = None
        self.dumped = False  # liste des lignes du menu déjà écrite dans le journal
        self.pitlane_for = None  # n° d'arrêt pour lequel le menu a été réajusté à l'entrée de la voie des stands
        self.quiet_same = False  # réajustement automatique : ne rien dire si le menu est déjà bon

    def _dump(self) -> None:
        """Écrit une fois dans le journal toutes les lignes du menu des stands (pour préparer le choix pneu par pneu)."""
        try:
            for it in read_menu():
                opts = [x.get("text", "") for x in it.get("settings", [])]
                print(f"  Menu stand [{it.get('PMC Value')}] {it.get('name')} : {len(opts)} choix, ex. {opts[:4]}")
        except Exception as e:
            self.dump_tries = getattr(self, "dump_tries", 0) + 1
            if self.dump_tries < 4:  # LMU pas encore prêt (« Invalid state ») : on réessaiera
                self.dump_at = time.time() + 30
                self.dumped = False
            print(f"  Menu stand : lecture impossible ({e.__class__.__name__}){', nouvel essai dans 30 s' if not self.dumped else ''}")

    def update(self, s, p) -> None:
        if getattr(s, "game", "lmu") not in ("lmu", "iracing"):  # menu des stands : LMU et iRacing (ordres du SDK)
            return
        if s.game == "lmu":
            self._calibrate(s)
        if s.game == "lmu" and not self.dumped and s.on_track and not self.demo and time.time() >= getattr(self, "dump_at", 0):
            self.dumped = True
            threading.Thread(target=self._dump, daemon=True).start()
        # entrée dans la voie des stands en course : on réajuste le menu pour un arrêt MAINTENANT (essence, énergie),
        # même si on rentre avant le tour prévu (12/12). Une fois par arrêt, en silence si rien ne change.
        if (
            s.in_pits
            and self.mode != "off"
            and s.session == "course"
            and getattr(p, "pit_now", False)
            and self.pitlane_for != s.pit_stops
            and not self.busy
        ):
            self.pitlane_for = s.pit_stops
            self.quiet_same = True
            self.prepare(s, p, asked=True)
            return
        if self.mode != "auto" or not s.on_track or s.in_pits or s.session != "course" or s.game_phase == 8:
            return
        if p.ready and p.stops_needed and p.laps_until_box is not None and p.laps_until_box <= 1:
            if self.done_for != s.pit_stops:
                self.prepare(s, p)

    def _calibrate(self, s) -> None:
        """Départ d'un relais avec le plein fait (sortie du garage ou arrêt avec essence) : on note essence, énergie et
        le ratio du menu (celui qui vient d'être appliqué), pour calculer ensuite le bon « fuel ratio »."""
        if not s.on_track or self.demo:
            self._prev_pits = None
            return
        car = (getattr(s, "car", ""), getattr(s, "track", ""))
        if getattr(self, "_cal_car", None) != car:  # autre voiture ou autre circuit : on recalibre
            self._cal_car, self.cal = car, None
        prev = getattr(self, "_prev_pits", None)
        energy, fuel = getattr(s, "energy", None), getattr(s, "fuel", None)
        if prev is None and not s.in_pits and getattr(s, "laps_done", 1) == 0:
            prev = True  # départ de course sur la grille : voiture remplie au chargement, comme en sortie de garage
        if s.in_pits:
            if prev is False:
                self._fuel_in = fuel  # essence à l'entrée des stands
            self._prev_pits = True
            return
        self._prev_pits = False
        laps = getattr(s, "laps_done", 0)
        if prev is True:
            fin = getattr(self, "_fuel_in", None)
            self._fuel_in = None
            # arrêt sans essence : l'essence n'a pas été réglée par le ratio
            self._pending = None if fin is not None and fuel is not None and fuel < fin + 1 else laps
        # 13/12 : sur la grille, l'énergie n'est pas encore donnée par le jeu : on attend qu'elle arrive (même tour)
        start = getattr(self, "_pending", None)
        if start is None or not energy or not fuel:
            return
        self._pending = None
        if laps > start:
            return  # trop tard (un tour bouclé) : les niveaux ne sont plus ceux du départ
        f0, e0 = fuel, energy

        def read():
            try:
                ri = ratio_item(read_menu())
                cur = _num(ri["settings"][ri["currentSetting"]].get("text")) if ri else None
                if cur:
                    self.cal = (cur, f0, e0)
                    print(f"  Ratio d'essence : départ de relais {f0:.1f} l pour {e0 * 100:.0f} % d'énergie, ratio {cur:.2f}")
            except Exception as e:
                print(f"  Ratio d'essence : lecture du menu impossible ({e.__class__.__name__})")

        threading.Thread(target=read, daemon=True).start()

    def ratio_for(self, p) -> tuple[float, float] | None:
        cal = getattr(self, "cal", None)
        if not cal or self.cfg.get("no_fuel_ratio"):
            return None
        return ratio_target(cal[0], cal[1], cal[2], getattr(p, "fuel_per_lap", None), getattr(p, "energy_per_lap", None))

    def ratio_text(self, s, p) -> str:
        """Réponse à « quel ratio ? » / « calcule mon ratio d'essence »."""

        def fr(x: float, n: int = 2) -> str:
            return L(f"{x:.{n}f}".replace(".", ","), f"{x:.{n}f}")

        if s is None or not getattr(s, "energy", None):
            return L(
                "Ta voiture n'a pas d'énergie virtuelle : pas de ratio d'essence à régler.",
                "Your car has no virtual energy: no fuel ratio to set.",
            )
        cal = getattr(self, "cal", None)
        if not cal:
            return L(
                "Je n'ai pas encore de quoi le calculer : il me faut le départ d'un relais avec le plein, puis deux ou trois tours.",
                "I can't work it out yet: I need a stint started with a full load, then two or three laps.",
            )
        t = self.ratio_for(p)
        fpl, epl = getattr(p, "fuel_per_lap", None), getattr(p, "energy_per_lap", None)
        if not t:
            return L(
                "Il me faut encore deux ou trois tours propres pour mesurer ta conso.",
                "I need two or three more clean laps to measure your usage.",
            )
        lo, hi = t
        r = math.floor(hi * 100 + 1e-6) / 100
        if r < lo - 1e-6:
            r = math.ceil(lo * 100 - 1e-6) / 100
        cur = cal[0]
        m = ratio_laps(r, cal[1], cal[2], cur, fpl, epl)
        if abs(r - cur) < 0.005:
            return L(
                f"Ton ratio de {fr(cur)} est bon : sur un plein, l'essence dure {fr(m, 1)} tour de plus que l'énergie.",
                f"Your {fr(cur)} ratio is right: on a full load, fuel lasts {fr(m, 1)} lap longer than energy.",
            )
        now = ratio_laps(cur, cal[1], cal[2], cur, fpl, epl)
        auto = self.mode != "off" and not self.cfg.get("no_fuel_ratio")
        return L(
            f"Je te conseille un ratio de {fr(r)}, tu es à {fr(cur)}. Sur un plein, l'essence durerait {fr(m, 1)} tour de plus "
            f"que l'énergie, contre {fr(now, 1)} maintenant." + (" Je le règle au prochain arrêt." if auto else ""),
            f"I'd go for a {fr(r)} ratio, you're on {fr(cur)}. On a full load, fuel would last {fr(m, 1)} lap longer than energy, "
            f"against {fr(now, 1)} now." + (" I'll set it at the next stop." if auto else ""),
        )

    def prepare(self, s, p, asked: bool = False, mark_done: bool = True, only: str | None = None) -> None:
        if self.busy or s is None or getattr(s, "game", "lmu") not in ("lmu", "iracing"):
            return
        if not orders_open(s):
            return  # séance finie : plus d'arrêt (13/12 : « je n'arrive pas à régler le menu » après le damier)
        if not p or p.fuel_to_add is None and not asked:
            return
        if mark_done:
            self.done_for = s.pit_stops
        # arrêt imprévu (crevaison, dégâts, changement de pilote…) : le calcul met déjà 0 si l'essence / l'énergie
        # suffit jusqu'au bout, et complète sinon. Avant, on ne remettait RIEN dès que l'arrêt n'était pas prévu :
        # si l'estimation était un peu juste, la voiture repartait sans assez d'énergie (retour joueur).
        keep = self.no_fuel_for == s.pit_stops
        fuel_total = 0.0 if keep else getattr(p, "fuel_total", None)
        energy_total = None if keep else getattr(p, "energy_target", None)
        if energy_total is None and not keep and fuel_total and s.energy and s.fuel and s.fuel > 0.5:
            # voiture à énergie virtuelle sans objectif calculé : on convertit l'essence voulue en énergie,
            # sinon le menu reste sur le plein complet
            energy_total = min(1.0, fuel_total * s.energy / s.fuel)
        tyres = (
            "Wet"
            if p.tyre_compound == "pluie"
            else "dry"
            if p.tyre_compound == "slicks"
            else "same"
            if p.change_tyres
            else "keep"
            if p.change_tyres is False
            else None
        )
        if self.tyres_for and self.tyres_for[0] == s.pit_stops and not p.tyre_compound:
            tyres = tuple(self.tyres_for[1])  # l'ordre du pilote passe avant le calcul
        if self.compound_for and self.compound_for[0] == s.pit_stops:
            tyres = self.compound_for[1]  # « mets les pneus pluie » : le pilote décide
        if self.amount_for and self.amount_for[0] == s.pit_stops and self.no_fuel_for != s.pit_stops:
            _, litres, energy = self.amount_for  # « énergie à 100 % » / « fais le plein » : le pilote décide
            if energy is not None:
                energy_total = energy
                fuel_total = litres if litres else (s.fuel_capacity * energy if s.fuel_capacity else fuel_total)
            elif litres:
                fuel_total = litres
                energy_total = min(1.0, litres * s.energy / s.fuel) if s.energy and s.fuel and s.fuel > 0.5 else None
        repair = (
            ("all" if getattr(p, "repair_all", False) else "body")
            if getattr(p, "repair", False)
            else False
            if getattr(p, "no_repair", False)
            else None
        )
        if only == "tyres":
            # 27/12 (joueur) : « quand je lui dis de ne pas remplacer les pneus, il rajoute de l'essence ».
            # Un ordre sur les pneus ne touche qu'aux pneus ; l'essence sera réglée à l'approche de l'arrêt, comme d'habitude
            fuel_total = energy_total = None
            repair = None
        self.busy = True
        if getattr(s, "game", "lmu") == "iracing" and not self.demo:
            add = None if fuel_total is None else max(0.0, fuel_total - (s.fuel or 0.0))
            secs = (getattr(s, "ir_repair", 0.0) or 0.0) + (getattr(s, "ir_repair_opt", 0.0) or 0.0)
            threading.Thread(
                target=self._run_iracing, args=(add, tyres, repair, getattr(s, "ir_fast_repairs", 0) or 0, secs), daemon=True
            ).start()
            return
        threading.Thread(
            target=self._run,
            args=(
                fuel_total,
                energy_total,
                s.energy,
                tyres,
                s.compound,
                repair,
            ),
            daemon=True,
        ).start()

    def _run_iracing(self, fuel_add, tyres, repair=None, fast_left=0, repair_secs=0.0) -> None:
        """iRacing : ordres de stand du SDK (comme #fuel / #lf dans le chat). La réparation rapide (comptée) n'est
        demandée que si le pilote a dit « répare tout »."""
        try:
            import iracing

            done = iracing.set_pit(fuel_add, tyres, repair, fast_left, repair_secs)
            if done:
                self.status = L("✓ Réglé : ", "✓ Set: ") + ", ".join(done)
                self._say(L("Stand réglé : ", "Pit stop set: ") + ", ".join(done) + ".")
                print(f"  iRacing, ordres de stand : {done}")
        except Exception as e:
            self.status = L(f"⚠ Impossible de régler l'arrêt ({e.__class__.__name__})", f"⚠ Couldn't set the stop ({e.__class__.__name__})")
            print(f"  iRacing, ordres de stand : erreur {e!r}")
            self._say(
                L(
                    "Je n'arrive pas à régler l'arrêt dans iRacing, fais-le à la main cette fois.",
                    "I can't set the stop in iRacing, do it manually this time.",
                )
            )
        finally:
            self.busy = False

    def _run(self, fuel_total, energy_total, energy_now, tyres, compound, repair, ratio=None) -> None:
        try:
            if self.demo:
                time.sleep(0.5)
                txt = ", ".join(
                    x
                    for x in [
                        L(f"réservoir à {fuel_total:.0f} litres", f"tank to {fuel_total:.0f} litres")
                        if fuel_total
                        else L("pas d'essence", "no fuel")
                        if fuel_total == 0
                        else "",
                        {
                            "keep": L("on garde les pneus", "keep the tyres"),
                            "same": L("pneus neufs", "new tyres"),
                            "Wet": L("pneus pluie", "wet tyres"),
                            "dry": L("pneus slicks", "slick tyres"),
                        }.get(tyres, ""),
                        (L("on répare tout", "full repairs") if repair == "all" else L("réparation de la carrosserie", "bodywork repairs"))
                        if repair
                        else L("pas de réparation", "no repairs")
                        if repair is False
                        else "",
                    ]
                    if x
                )
                self.status = L(f"✓ Réglé (démo) : {txt}", f"✓ Set (demo): {txt}")
                self._say(L(f"Stand réglé : {txt}.", f"Pit menu set: {txt}."))
                return
            menu = read_menu()
            if not menu:
                raise RuntimeError("menu des stands vide")
            before = {it.get("PMC Value"): it.get("currentSetting") for it in menu}
            new, changes = plan_menu(menu, fuel_total, tyres, compound, repair, energy_total, energy_now, ratio)
            if self.quiet_same and all(before.get(it.get("PMC Value")) == it.get("currentSetting") for it in new):
                print(f"  Menu stand : déjà bon à l'entrée des stands ({', '.join(changes)})")
                return  # réajustement à l'entrée des stands : rien ne change, on ne dit rien
            status, _ = _req("POST", "/rest/garage/PitMenu/loadPitMenu", new)
            time.sleep(0.4)
            check = read_menu()
            bad, detail = _mismatches(new, check)
            if bad:
                # 13/12 : en ligne, après l'écriture de « TIRES », LMU refait la liste des choix de chaque roue : le même
                # numéro désignait alors « Neuf Mouillé » à l'arrière. On réécrit les lignes fautives en cherchant le
                # choix voulu PAR SON TEXTE dans la liste relue, puis on revérifie.
                fixed = _fix_by_text(new, check)
                if fixed:
                    print(f"  Menu stand : 2e écriture par le texte du choix ({', '.join(fixed)})")
                    status, _ = _req("POST", "/rest/garage/PitMenu/loadPitMenu", check)
                    time.sleep(0.4)
                    check = read_menu()
                    bad, detail = _mismatches(new, check)
            wet = [n for n, d in detail.items() if d[2] and "mouill" in d[1].lower() and "mouill" not in d[0].lower()]
            if wet:
                # jamais de pneus pluie qu'on n'a pas demandés : on remet « Aucun changement » sur ces roues
                for it in check:
                    if it.get("name") in wet:
                        it["currentSetting"] = 0
                _req("POST", "/rest/garage/PitMenu/loadPitMenu", check)
                print(f"  Menu stand : pneus pluie non demandés sur {wet}, remis à « Aucun changement »")
            wheels_bad = [n for n in bad if n in detail and detail[n][2]]
            if bad and detail:
                print(f"  Menu stand : voulu / lu {[(n, d[0], d[1]) for n, d in detail.items()]}")
            if wheels_bad and len(wheels_bad) < 4 and not [n for n in bad if n not in wheels_bad]:
                # 13/12 : en ligne, LMU a refusé les pneus neufs sur certaines roues (plus assez de pneus neufs ?)
                got = [n for n in WHEEL_NAMES if n not in wheels_bad]
                self.status = L("⚠ Pneus neufs refusés sur : ", "⚠ New tyres refused on: ") + ", ".join(wheels_bad)
                self._say(
                    L(
                        f"Attention, le jeu refuse les pneus neufs sur {_wheels_said(wheels_bad)}. Vérifie le menu des stands.",
                        f"Careful, the game refuses new tyres on {_wheels_said(wheels_bad, 'en')}. Check the pit menu.",
                    )
                )
                print(f"  Menu stand : pneus neufs refusés sur {wheels_bad}, pris sur {got} (statut {status})")
            elif bad:
                self.status = L("⚠ Menu non pris en compte : ", "⚠ Menu not applied: ") + ", ".join(bad)
                self._say(
                    L(
                        "Attention, je n'ai pas réussi à régler tout le menu des stands, vérifie-le.",
                        "Careful, I couldn't set the whole pit menu, check it.",
                    )
                )
                print(f"  Menu stand : écart après écriture sur {bad} (statut {status})")
            else:
                self.status = L("✓ Réglé : ", "✓ Set: ") + (", ".join(changes) or L("rien à changer", "nothing to change"))
                if changes:
                    self._say(L("Stand réglé : ", "Pit menu set: ") + ", ".join(changes) + ".")
                elif not self.quiet_same:
                    self._say(L("Le menu des stands est déjà bon, rien à changer.", "The pit menu is already right, nothing to change."))
                print(f"  Menu stand réglé : {changes}")
        except Exception as e:
            self.status = L(f"⚠ Impossible de régler le menu ({e.__class__.__name__})", f"⚠ Couldn't set the menu ({e.__class__.__name__})")
            print(f"  Menu stand : erreur {e!r}")
            self._say(
                L(
                    "Je n'arrive pas à régler le menu des stands, fais-le à la main cette fois.",
                    "I can't set the pit menu, do it manually this time.",
                )
            )
        finally:
            self.busy = False
            self.quiet_same = False

    def _say(self, text: str) -> None:
        if self.say:
            self.say(None, text, urgent=True)
