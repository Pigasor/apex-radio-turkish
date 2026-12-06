"""
Relevé suspension / garde au sol (fiche 7, étape 0).

Apex ne conseille RIEN ici : il note seulement, à chaque tour propre, une ligne dans le journal avec la garde au sol
mini avant / arrière (et où), le débattement des suspensions, les chocs verticaux (vibreurs, bosses) et la part
d'appui à l'avant à basse et haute vitesse. Ces relevés servent à fixer les bons seuils, voiture par voiture,
avant d'écrire les conseils de l'atelier setup.

Données LMU uniquement (les autres jeux ne donnent pas ces valeurs : le relevé reste muet).
"""

from __future__ import annotations

G = 9.81
SHOCK = 2.0 * G  # choc vertical : plus de 2 g d'écart à la normale
SLOW, FAST = 150 / 3.6, 200 / 3.6  # m/s : virages / lignes « lents » et « rapides » pour l'appui


class SuspLog:
    def __init__(self, beh=None, out=print) -> None:
        self.beh = beh  # pour dire dans quel virage (Behavior.corner_at)
        self.out = out
        self._lap = None
        self._new()

    def _new(self) -> None:
        self.dirty = False
        self.n = 0
        self.ride_min = [None, None]  # (hauteur m, f, vitesse m/s) avant / arrière
        self.defl = [[None, None] for _ in range(4)]  # (min, max) par roue, en m
        self.vbase = None  # accélération verticale « normale » (lissée), pour mesurer les chocs
        self.shocks = 0
        self.shocks_curb = 0
        self._in_shock = False
        self.df = {"slow": [0.0, 0.0, 0], "fast": [0.0, 0.0, 0]}  # appui avant, arrière, nb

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
        for i, h in enumerate(m.get("ride") or []):
            if h is not None and (self.ride_min[i] is None or h < self.ride_min[i][0]):
                self.ride_min[i] = (h, m.get("f", 0.0), sp)
        for i, d in enumerate(defl[:4]):
            lo, hi = self.defl[i]
            self.defl[i] = [d if lo is None else min(lo, d), d if hi is None else max(hi, d)]
        # chocs : écart brusque à l'accélération verticale « normale » (lissée sur ~1 s)
        self.vbase = vacc if self.vbase is None else 0.96 * self.vbase + 0.04 * vacc
        big = abs(vacc - self.vbase) > SHOCK
        if big and not self._in_shock:
            self.shocks += 1
            if m.get("curb"):
                self.shocks_curb += 1
        self._in_shock = big
        dfa = m.get("dfa")
        if dfa and sp > 0:
            k = "fast" if sp >= FAST else "slow" if sp <= SLOW else None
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

    def _end(self, lap: int) -> None:
        if self.dirty or self.n < 200:
            return
        parts = []
        for name, r in (("AV", self.ride_min[0]), ("AR", self.ride_min[1])):
            if r:
                parts.append(f"{name} {r[0] * 1000:.0f} mm ({self._where(r[1])}, {r[2] * 3.6:.0f} km/h)")
        d = " ".join(
            f"{n} {lo * 1000:.0f}/{hi * 1000:.0f}" for n, (lo, hi) in zip(("AVG", "AVD", "ARG", "ARD"), self.defl) if lo is not None
        )
        share = []
        for k, lbl in (("slow", "lent"), ("fast", "rapide")):
            f, r, n = self.df[k]
            if n > 20 and f + r > 0:
                share.append(f"{lbl} {100 * f / (f + r):.0f} %")
        self.out(
            f"  Suspension tour {lap} : sol mini {' · '.join(parts) or '?'} · débattement mm (min/max) {d or '?'}"
            f" · chocs {self.shocks} (dont vibreurs {self.shocks_curb})" + (f" · appui avant {' / '.join(share)}" if share else "")
        )
