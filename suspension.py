"""
Relevé suspension / garde au sol (fiche 7) et conseils « amortisseurs rapides / butées » pour l'atelier setup.

À chaque tour propre : une ligne dans le journal avec la garde au sol mini avant / arrière (et où), le débattement
des suspensions, les chocs verticaux (vibreurs, bosses) et la part d'appui à l'avant à basse et haute vitesse.

Conseils (findings, utilisés par l'atelier setup), sur la moyenne des 3 derniers tours propres, par essieu :
- vibreurs mal encaissés (chocs sur les vibreurs, attribués à l'essieu qui bouge le plus vite)
  -> compression rapide plus souple ;
- roue qui décolle juste après un choc (charge du pneu presque nulle)
  -> détente rapide plus souple (la roue revient plus vite au sol) ;
- suspension qui talonne sur sa butée (débattement bloqué au même maximum, chocs à ce moment-là), sans fond plat
  qui touche -> un cran de butée en moins (plus de débattement) ;
- fond plat qui touche le sol sur 2 des 3 derniers tours, par essieu : à haute vitesse (appui aéro) -> 3e élément
  plus ferme ou caisse plus haute sur cet essieu ; à basse vitesse (bosses, vibreurs) -> caisse plus haute ;
- fond qui reste à plus de 25 mm du sol aux deux essieux sur 3 tours -> à essayer : un cran plus bas partout
  (plus d'appui, même assiette). Laurent (Oreca, 20/12 : 12 à 21 mm à l'avant) ne le déclenche pas.
Seuils volontairement prudents : le relevé de Laurent (Oreca, Watkins Glen) n'en déclenche aucun.

Données LMU uniquement (les autres jeux ne donnent pas ces valeurs : le relevé reste muet).
"""

from __future__ import annotations

G = 9.81
SHOCK = 2.0 * G  # choc vertical : plus de 2 g d'écart à la normale
SLOW, FAST = 150 / 3.6, 200 / 3.6  # m/s : virages / lignes « lents » et « rapides » pour l'appui
LAPS = 3  # tours propres regardés pour un conseil
PER_LAP = 2.0  # au moins 2 fois par tour en moyenne
AIR_N = 300.0  # N : pneu presque sans charge = la roue décolle
AIR_SAMPLES = 4  # ~0,08 s à 50 lectures par seconde
AFTER_SHOCK = 25  # lectures (~0,5 s) après un choc où l'on surveille une roue qui décolle
AT_STOP = 0.0007  # m : à moins de 0,7 mm du débattement maxi du tour = sur la butée
FLOOR = 0.0005  # m : fond plat qui touche le sol
HIGH = 0.025  # m : fond jamais à moins de 25 mm du sol = la voiture pourrait descendre d'un cran


class SuspLog:
    def __init__(self, beh=None, out=print) -> None:
        self.beh = beh  # pour dire dans quel virage (Behavior.corner_at)
        self.out = out
        self._lap = None
        self.history = []  # résumé des derniers tours propres (conseils)
        self.findings = []  # [("fast_bump_soft", "F"), ...] pour l'atelier setup
        self._new()

    def _new(self) -> None:
        self.dirty = False
        self.n = 0
        self.ride_min = [None, None]  # (hauteur m, f, vitesse m/s) avant / arrière
        self.ride_sum = [0.0, 0.0]  # pour la moyenne avant / arrière
        self.ride_n = [0, 0]
        self.ride_zero = [0, 0]  # échantillons à 0 (ou moins) : le jeu bloque-t-il la valeur à 0 ?
        self.wride_min = [None] * 4  # garde au sol mini à chaque roue (m)
        self.defl = [[None, None] for _ in range(4)]  # (min, max) par roue, en m
        self.vbase = None  # accélération verticale « normale » (lissée), pour mesurer les chocs
        self.shocks = 0
        self.shocks_curb = 0
        self._in_shock = False
        self.df = {"lent": [0.0, 0.0, 0], "rapide": [0.0, 0.0, 0]}  # appui avant, arrière, nb
        # pour les conseils amortisseurs rapides / butées (par essieu : 0 = avant, 1 = arrière)
        self.curb_axle = [0, 0]  # chocs sur vibreur attribués à cet essieu
        self.air = [0, 0]  # roue qui décolle juste après un choc
        self._prev = None  # débattement à la lecture précédente (vitesse de la suspension)
        self._since_shock = 99
        self._air_run = [0, 0, 0, 0]
        self._air_axle = [False, False]
        self.shock_defl = []  # débattement des 4 roues au moment de chaque choc (butée ?)
        self.samples = []  # débattements des 4 roues (pour le temps passé sur la butée)

    def reset_history(self) -> None:
        """Nouveau setup chargé : on oublie les tours d'avant (comme l'analyse de comportement)."""
        self.history = []
        self.findings = []

    def feed(self, m: dict | None) -> None:
        if not m:
            return
        if self._lap is None:
            self._lap = m["lap"]
        if m["lap"] != self._lap:
            if m["lap"] > self._lap:
                self._end(self._lap)
            self._lap = m["lap"]
            self._new()
        if m.get("pits"):
            self.dirty = True
            return
        defl, vacc = m.get("defl"), m.get("vacc")
        if defl is None or vacc is None:
            return  # pas LMU
        sp = m.get("speed") or 0.0
        if sp < 15:
            return
        self.n += 1
        for i, h in enumerate((m.get("ride") or [])[:2]):
            if h is None:
                continue
            if self.ride_min[i] is None or h < self.ride_min[i][0]:
                self.ride_min[i] = (h, m.get("f", 0.0), sp)
            self.ride_sum[i] += h
            self.ride_n[i] += 1
            self.ride_zero[i] += h <= 0.0005
        for i, h in enumerate((m.get("wride") or [])[:4]):
            if h is not None and (self.wride_min[i] is None or h < self.wride_min[i]):
                self.wride_min[i] = h
        for i, d in enumerate(defl[:4]):
            lo, hi = self.defl[i]
            self.defl[i] = [d if lo is None else min(lo, d), d if hi is None else max(hi, d)]
        # vitesse de chaque suspension (débattement d'une lecture à l'autre) : quel essieu encaisse le choc
        vel = [abs(d - p) for d, p in zip(defl[:4], self._prev)] if self._prev else [0.0] * 4
        self._prev = list(defl[:4])
        if len(self.samples) < 20000:
            self.samples.append(tuple(defl[:4]))
        # chocs : écart brusque à l'accélération verticale « normale » (lissée sur ~1 s)
        self.vbase = vacc if self.vbase is None else 0.96 * self.vbase + 0.04 * vacc
        big = abs(vacc - self.vbase) > SHOCK
        if big and not self._in_shock:
            self.shocks += 1
            self.shock_defl.append(tuple(defl[:4]))
            self._since_shock = 0
            self._air_axle = [False, False]
            if m.get("curb"):
                self.shocks_curb += 1
                if len(vel) == 4:
                    self.curb_axle[0 if max(vel[:2]) >= max(vel[2:]) else 1] += 1
        self._in_shock = big
        # roue qui décolle juste après un choc
        self._since_shock += 1
        load = m.get("load")
        if load and len(load) >= 4:
            for i in range(4):
                self._air_run[i] = self._air_run[i] + 1 if load[i] < AIR_N else 0
                ax = 0 if i < 2 else 1
                if self._since_shock <= AFTER_SHOCK and self._air_run[i] == AIR_SAMPLES and not self._air_axle[ax]:
                    self._air_axle[ax] = True
                    self.air[ax] += 1
        dfa = m.get("dfa")
        if dfa and sp > 0:
            k = "rapide" if sp >= FAST else "lent" if sp <= SLOW else None
            if k:
                b = self.df[k]
                b[0] += dfa[0]
                b[1] += dfa[1]
                b[2] += 1

    def _where(self, f: float) -> str:
        c = None
        try:
            c = self.beh.corner_at(f) if self.beh else None
        except Exception:
            c = None
        return f"v{c}" if c else f"{f * 100:.0f} %"

    def _stops(self) -> list:
        """Par roue : (débattement maxi du tour, part du tour à moins de 0,7 mm de ce maxi)."""
        out = []
        for i in range(4):
            vals = [x[i] for x in self.samples]
            if not vals:
                out.append((None, 0.0))
                continue
            hi = max(vals)
            out.append((hi, sum(1 for v in vals if v >= hi - AT_STOP) / len(vals)))
        return out

    def _advise(self) -> None:
        """Conseils sur les LAPS derniers tours propres (moyenne par tour)."""
        h = self.history[-LAPS:]
        if len(h) < LAPS:
            self.findings = []
            return
        out = []
        for ax, name in ((0, "F"), (1, "R")):
            curb = sum(x["curb"][ax] for x in h) / len(h)
            air = sum(x["air"][ax] for x in h) / len(h)
            stop = sum(x["stop_shocks"][ax] for x in h) / len(h)
            # butée : le maxi du débattement est le même d'un tour à l'autre (bloqué) sur cet essieu
            highs = [x["hi"][ax] for x in h if x["hi"][ax] is not None]
            clamped = len(highs) == len(h) and max(highs) - min(highs) < 0.001
            floor = any(x["floor"] for x in h)
            if curb >= PER_LAP:
                out.append(("fast_bump_soft", name))
            if air >= PER_LAP:
                out.append(("fast_rebound_soft", name))
            if clamped and stop >= PER_LAP and not floor:
                out.append(("packer_less", name))
            # garde au sol de cet essieu
            mins = [(x.get("rmin") or [None, None])[ax] for x in h]
            spds = [(x.get("rspd") or [None, None])[ax] for x in h]
            touch = [i for i, v in enumerate(mins) if v is not None and v <= FLOOR]
            if len(touch) >= 2:
                fast = sum(1 for i in touch if (spds[i] or 0.0) >= FAST)
                out.append(("ride_up_fast" if fast * 2 > len(touch) else "ride_up", name))
        # trop haute partout (les deux essieux, chaque tour) : un cran plus bas, sans changer l'assiette
        if all(all(v is not None and v >= HIGH for v in ((x.get("rmin") or [None, None])[ax] for x in h)) for ax in (0, 1)):
            out += [("ride_down", name) for name in "FR"]
        self.findings = out

    def _end(self, lap: int) -> None:
        if self.dirty or self.n < 200:
            return
        st = self._stops()
        axle_hi = [None, None]
        for ax, (a, b) in enumerate(((0, 1), (2, 3))):
            his = [st[a][0], st[b][0]]
            if None not in his:
                axle_hi[ax] = max(his)
        stop_shocks = [0, 0]
        for d in self.shock_defl:
            for ax, (a, b) in enumerate(((0, 1), (2, 3))):
                if axle_hi[ax] is not None and max(d[a], d[b]) >= axle_hi[ax] - AT_STOP:
                    stop_shocks[ax] += 1
        floor = any(r is not None and r[0] <= FLOOR for r in self.ride_min)
        self.history = (
            self.history
            + [
                {
                    "curb": list(self.curb_axle),
                    "air": list(self.air),
                    "stop_shocks": stop_shocks,
                    "hi": axle_hi,
                    "floor": floor,
                    "rmin": [r[0] if r else None for r in self.ride_min],  # garde au sol mini avant / arrière (m)
                    "rspd": [r[2] if r else None for r in self.ride_min],  # vitesse à ce moment (m/s)
                }
            ]
        )[-10:]
        self._advise()
        parts = []
        for i, (name, r) in enumerate((("AV", self.ride_min[0]), ("AR", self.ride_min[1]))):
            if r:
                n = self.ride_n[i] or 1
                parts.append(
                    f"{name} {r[0] * 1000:.0f} mm ({self._where(r[1])}, {r[2] * 3.6:.0f} km/h ;"
                    f" moyenne {self.ride_sum[i] / n * 1000:.0f} mm, à 0 : {100 * self.ride_zero[i] / n:.0f} % du tour)"
                )
        wr = " ".join(f"{k} {h * 1000:.0f}" for k, h in zip(("AVG", "AVD", "ARG", "ARD"), self.wride_min) if h is not None)
        d = " ".join(
            f"{n} {lo * 1000:.0f}/{hi * 1000:.0f}" for n, (lo, hi) in zip(("AVG", "AVD", "ARG", "ARD"), self.defl) if lo is not None
        )
        share = []
        for lbl, (f, r, n) in self.df.items():
            if n > 20 and f + r > 0:
                share.append(f"{lbl} {100 * f / (f + r):.0f} %")
        self.out(
            f"  Suspension tour {lap} : sol mini {' · '.join(parts) or '?'}"
            + (f" · sol mini par roue mm {wr}" if wr else "")
            + f" · débattement mm (min/max) {d or '?'}"
            f" · chocs {self.shocks} (dont vibreurs {self.shocks_curb})"
            + (f" · appui avant {' / '.join(share)}" if share else "")
            + f" · vibreurs AV/AR {self.curb_axle[0]}/{self.curb_axle[1]} · décolle AV/AR {self.air[0]}/{self.air[1]}"
            + f" · sur butée % {' '.join(f'{100 * p:.0f}' for _, p in st)} · chocs en butée AV/AR {stop_shocks[0]}/{stop_shocks[1]}"
            + (f" · conseils {self.findings}" if self.findings else "")
        )
