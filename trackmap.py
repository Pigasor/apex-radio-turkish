"""
Carte du circuit.

Le tracé est appris automatiquement : chaque voiture en piste donne sa position
et sa progression dans le tour ; on range ces points dans 400 cases (une par
0,25 % du tour) et on en fait la moyenne. Dès que le tour est couvert, la carte
est sauvegardée dans maps/ et réutilisée les fois suivantes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from telemetry import Snapshot

HERE = Path(__file__).parent
from paths import DATA  # noqa: E402

MAPS = DATA / "maps"
BINS = 400
SAMPLES = 6  # points moyennés par case avant de la figer


def plausible(points: list) -> bool:
    """Une vraie carte avance par petits pas réguliers : quelques sauts énormes = des points mal placés."""
    import math

    pts = [p for p in points if p]
    if len(pts) < 10:
        return False
    steps = sorted(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:] + pts[:1]))
    med = steps[len(steps) // 2] or 0.1
    big = sum(1 for d in steps if d > max(60.0, 6 * med))
    return big <= 10  # 27/12 : les bonnes cartes de Laurent en ont 0 à 3, la fausse 125


def _fname(track: str) -> Path:
    return MAPS / (re.sub(r"[^A-Za-z0-9_-]+", "_", track).strip("_") + ".json")


class TrackMap:
    def __init__(self) -> None:
        self.track = None
        self.sum = []
        self.count = []
        self.sector = []
        self.saved = False
        self.version = 0

    def _load(self, track: str) -> None:
        self.track = track
        self.sum = [[0.0, 0.0] for _ in range(BINS)]
        self.count = [0] * BINS
        self.sector = [None] * BINS
        self.saved = False
        self.version += 1
        try:
            import cornernames

            cornernames.ACTIVE = {}  # nouveau circuit : on oublie les noms de l'ancien
        except Exception:
            pass
        try:
            d = json.loads(_fname(track).read_text(encoding="utf-8"))
            if not plausible(d["points"]):
                print(f"  Carte enregistrée incohérente, je la refais : {track}")
                return
            for i, (x, z, sec) in enumerate(d["points"]):
                self.sum[i] = [x * SAMPLES, z * SAMPLES]
                self.count[i] = SAMPLES
                self.sector[i] = sec
            self.saved = True
        except Exception:
            pass

    def coverage(self) -> float:
        return sum(1 for c in self.count if c) / BINS

    def update(self, s: Snapshot) -> None:
        # on apprend aussi le tracé quand on regarde un coéquipier rouler (mode équipier) : les voitures bougent
        if not (s.on_track or getattr(s, "team", None)) or not s.track:
            return
        if s.track != self.track:
            self._load(s.track)
        if self.saved:
            return
        changed = False
        for c in s.cars:
            if c["pits"] or not (0 <= c["f"] < 1):
                continue
            i = min(BINS - 1, int(c["f"] * BINS))
            if self.count[i] >= SAMPLES:
                continue
            self.sum[i][0] += c["x"]
            self.sum[i][1] += c["z"]
            self.count[i] += 1
            self.sector[i] = c["s"]
            changed = True
        if changed:
            self.version += 1
        if self.coverage() >= 0.97:
            self._fill_gaps()
            if not plausible(self.points()):
                # 27/12 (AC EVO, Brands Hatch) : carte pleine de traits en étoile, des points mal placés. On recommence
                # plutôt que d'enregistrer une carte fausse
                print(f"  Carte refusée (points incohérents), on recommence : {self.track}")
                self._load(self.track)
                return
            MAPS.mkdir(parents=True, exist_ok=True)
            _fname(self.track).write_text(json.dumps({"track": self.track, "points": self.points()}), encoding="utf-8")
            self.saved = True
            self.version += 1
            print(f"  Carte enregistrée : {self.track}")

    def _fill_gaps(self) -> None:
        """Bouche les quelques cases vides en interpolant entre voisines."""
        filled = [i for i in range(BINS) if self.count[i]]
        for i in range(BINS):
            if self.count[i]:
                continue
            prev = max((j for j in filled if j < i), default=filled[-1])
            nxt = min((j for j in filled if j > i), default=filled[0])
            a = self.sum[prev][0] / self.count[prev], self.sum[prev][1] / self.count[prev]
            b = self.sum[nxt][0] / self.count[nxt], self.sum[nxt][1] / self.count[nxt]
            self.sum[i] = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
            self.count[i] = 1
            self.sector[i] = self.sector[prev]

    def points(self) -> list:
        out = []
        count, sums, sect = self.count, self.sum, self.sector  # copie : la carte peut être remise à zéro pendant la lecture
        for i in range(min(BINS, len(count), len(sums), len(sect))):
            if count[i]:
                k = count[i]
                out.append([round(sums[i][0] / k, 1), round(sums[i][1] / k, 1), sect[i]])
            else:
                out.append(None)
        return out

    def corners(self) -> list[dict]:
        """Virages repérés sur le tracé (là où il tourne avec un rayon < 220 m)."""
        if not self.saved:
            return []
        if getattr(self, "_corners_v", None) == self.version:
            return self._corners
        import math

        pts = despike([p for p in self.points()])
        noisy = noise(pts) >= NOISY
        if noisy:
            pts = dezigzag(pts)
        n = len(pts)
        head, step = [], []
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            head.append(math.atan2(b[1] - a[1], b[0] - a[0]))
            step.append(math.hypot(b[0] - a[0], b[1] - a[1]) or 0.1)
        curv = []
        for i in range(n):
            # courbure lissée sur +-3 cases
            tot_h, tot_s = 0.0, 0.0
            for k in range(-3, 3):
                h1, h2 = head[(i + k) % n], head[(i + k + 1) % n]
                tot_h += (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
                tot_s += step[(i + k) % n]
            curv.append(abs(tot_h) / tot_s)
        hot = [c > 1 / 220 for c in curv]
        groups, cur = [], []
        for i in range(n):
            if hot[i]:
                cur.append(i)
            elif cur:
                groups.append(cur)
                cur = []
        if cur:
            if groups and groups[0][0] == 0:
                groups[0] = cur + groups[0]
            else:
                groups.append(cur)
        # fusionner les virages très proches (chicanes = 1 virage chacun mais trous de 1-2 cases)
        merged = []
        for g in groups:
            if merged and (g[0] - merged[-1][-1]) % n <= 2:
                merged[-1] += g
            else:
                merged.append(g)
        out = []
        for g in merged:
            if len(g) < 3:
                continue
            # une courbe courte qui tourne de moins de 20° en tout, c'est une ligne droite un peu bosselée (carte apprise
            # avec du bruit, Brands Hatch Indy sur AC EVO, 21/12). Une courbe longue et douce reste un virage
            # (virage 1 d'Indianapolis : 12° sur 20 cases), comme une chicane serrée (23° sur 4 cases).
            turn = abs(math.degrees(sum((head[(i + 1) % n] - head[i % n] + math.pi) % (2 * math.pi) - math.pi for i in [g[0] - 1, *g])))
            if noisy and (turn < 10 or (turn < 20 and len(g) < 12)):
                continue
            mid = g[len(g) // 2]
            p = pts[mid]
            out.append({"id": len(out) + 1, "start": g[0] / n, "end": (g[-1] + 1) / n, "mid": mid / n, "x": p[0], "z": p[1]})
        try:  # numéros officiels, puis noms des virages célèbres (le Raidillon, Mulsanne…) pour ce circuit
            import cornernames

            cornernames.renumber(self.track or "", out)
            names = cornernames.names_for(self.track or "", out)
            for c in out:
                if c["id"] in names:
                    c["name"] = names[c["id"]]
            cornernames.ACTIVE = names
        except Exception:
            pass
        self._corners, self._corners_v = out, self.version
        return out

    def dist_to_line(self, x: float, z: float, f: float) -> float | None:
        """Distance (m) entre un point et la trajectoire moyenne apprise, autour de la position f dans le tour."""
        if not self.saved:
            return None
        import math

        i0 = int(f * BINS)
        best = None
        for k in range(-6, 7):
            i = (i0 + k) % BINS
            if not self.count[i]:
                continue
            px, pz = self.sum[i][0] / self.count[i], self.sum[i][1] / self.count[i]
            d = math.hypot(px - x, pz - z)
            best = d if best is None or d < best else best
        return best

    def info(self) -> dict:
        return {"track": self.track, "version": self.version, "ready": self.saved, "coverage": round(self.coverage() * 100)}


def noise(pts: list) -> int:
    """Nombre de cases où le tracé fait un écart impossible (plus de 50° d'un coup, ou gauche-droite de plus de 20°).
    Une carte propre en a 0 à 15 ; Brands Hatch Indy (AC EVO, 21/12) : 44, Silverstone National : 98."""
    import math

    n = len(pts)
    if n < 20 or any(p is None for p in pts):
        return 0
    head = [math.atan2(pts[(i + 1) % n][1] - pts[i][1], pts[(i + 1) % n][0] - pts[i][0]) for i in range(n)]
    turns = [(head[i] - head[i - 1] + math.pi) % (2 * math.pi) - math.pi for i in range(n)]
    big = sum(abs(x) > math.radians(50) for x in turns)
    alt = sum(turns[i] * turns[(i + 1) % n] < 0 and min(abs(turns[i]), abs(turns[(i + 1) % n])) > math.radians(20) for i in range(n))
    return big + alt


NOISY = 40  # au-delà, la carte est nettoyée plus fort (les cartes propres ne changent pas : leurs numéros de virages restent)


def dezigzag(pts: list, passes: int = 4) -> list:
    """Enlève les zigzags : plusieurs cases d'affilée décalées (Brands Hatch Indy sur AC EVO, 21/12 : 12 « virages »
    pour un tracé de 7, dont un faux « virage 12 » près de la ligne). D'une case à la suivante (~5 m), une voiture ne
    tourne jamais de plus de 50°, même en épingle ; un pas 3 fois plus long que les autres est aussi un saut."""
    import math

    n = len(pts)
    if n < 20 or any(p is None for p in pts):
        return pts
    for _ in range(passes):
        steps = [math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
        med = max(sorted(steps)[n // 2], 0.5)
        head = [math.atan2(pts[(i + 1) % n][1] - pts[i][1], pts[(i + 1) % n][0] - pts[i][0]) for i in range(n)]
        turns = [(head[i] - head[i - 1] + math.pi) % (2 * math.pi) - math.pi for i in range(n)]
        bad = set()
        for i in range(n):
            if abs(turns[i]) > math.radians(50):
                bad.add(i)
            nxt = turns[(i + 1) % n]
            if turns[i] * nxt < 0 and min(abs(turns[i]), abs(nxt)) > math.radians(20):
                bad.add(i)  # gauche-droite d'une case à l'autre : du bruit, pas une chicane (une chicane prend 10 cases)
            if steps[i] > 3 * med:
                bad.update({i, (i + 1) % n})
        if not bad or len(bad) > n // 4:
            break
        pts = _fill(pts, bad)
    return pts


def despike(pts: list) -> list:
    """Remplace les points aberrants par l'interpolation de leurs voisins sains.

    Sur la ligne d'arrivée, quelques cases de la carte reçoivent des positions d'un autre endroit (passage de ligne,
    sortie des stands, attente sur la grille) : un saut de 80 à 110 m sur une ligne droite, ou dix cases au même point. Indianapolis (08/12) : Apex voyait un faux
    « virage 1 » sur la ligne, et toute la numérotation était décalée d'un cran.
    """
    import math

    n = len(pts)
    if n < 10 or any(p is None for p in pts):
        return pts
    steps = sorted(math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n))
    lim = 4 * max(steps[n // 2], 0.5)
    bad = set()
    for i in range(n):
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
        if math.hypot(p[0] - (a[0] + b[0]) / 2, p[1] - (a[1] + b[1]) / 2) > lim:
            bad.add(i)
        elif math.hypot(p[0] - a[0], p[1] - a[1]) < lim / 20:
            bad.add(i)  # même point que le précédent (voiture arrêtée sur la grille) : pas de direction, faux virage
    if not bad or len(bad) > n // 5:
        return pts if not bad else pts
    return _fill(pts, bad)


def _fill(pts: list, bad: set) -> list:
    """Remplace les cases de `bad` par l'interpolation entre les cases saines les plus proches."""
    n = len(pts)
    out = [list(p) for p in pts]
    for i in bad:
        j = next(((i - k) % n for k in range(1, n) if (i - k) % n not in bad), None)
        m = next(((i + k) % n for k in range(1, n) if (i + k) % n not in bad), None)
        if j is None or m is None:
            continue
        dj, dm = (i - j) % n, (m - i) % n
        f = dj / (dj + dm)
        out[i] = [pts[j][0] + (pts[m][0] - pts[j][0]) * f, pts[j][1] + (pts[m][1] - pts[j][1]) * f, *pts[i][2:]]
    return out
