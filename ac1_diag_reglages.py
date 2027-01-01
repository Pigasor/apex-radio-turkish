"""Releve des reglages (TC, ABS, repartition de freinage...) pendant que tu les changes dans Assetto Corsa.
A lancer avec Diagnostic-reglages-AC1.bat, jeu lance et voiture en piste."""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


class _Tee:
    """Affiche le texte ET le garde dans diagnostic_reglages_ac1.txt (a cote de ce fichier)."""

    def __init__(self, path):
        self.out = sys.stdout
        self.f = open(path, "w", encoding="utf-8")

    def write(self, s):
        self.out.write(s)
        self.f.write(s)
        self.f.flush()

    def flush(self):
        self.out.flush()


# champs de la memoire physique d'AC1 qui pourraient suivre un reglage de la voiture
FIELDS = ["tc", "abs", "brakeBias", "engineBrake", "ersPowerLevel", "ersRecoveryLevel", "ersHeatCharging", "turboBoost", "autoShifterOn"]


def _vals(p):
    out = {}
    for k in FIELDS:
        v = getattr(p, k)
        out[k] = round(float(v), 4)
    return out


def main(pages=None, countdown=15, duration=60, step=0.1):
    from ac1 import Physics, Static, _Page, _txt

    if pages is None:
        if sys.platform != "win32":
            print("Ce diagnostic ne marche que sous Windows.")
            return
        pages = {k: _Page("acpmf_" + k) for k in ("physics", "graphics", "static")}
        if not all(p.open() for p in pages.values()):
            print("Je n'arrive pas a lire la memoire d'Assetto Corsa : le jeu est-il lance, avec une voiture en piste ?")
            return
    st = pages["static"].read(Static)
    print("DIAGNOSTIC DES REGLAGES (TC, ABS, repartition de freinage)")
    print("Voiture :", _txt(st.carModel), "| Circuit :", _txt(st.track))
    print()
    print("CE QU'IL FAUT FAIRE :")
    print(f" 1. Dans {countdown} secondes, REVENEZ DANS LE JEU (Alt+Tab) et gardez la voiture en piste, a l'arret ou lente.")
    print(f" 2. L'enregistrement dure {duration} secondes. Pendant ce temps, avec vos touches ou votre volant :")
    print("      - augmentez l'ANTIPATINAGE (TC) d'un cran, attendez 3 s, encore un cran, attendez 3 s, puis redescendez de 2 crans ;")
    print("      - faites pareil avec l'ABS ;")
    print("      - puis changez la repartition de freinage d'un cran ou deux.")
    print(" 3. Notez a peu pres a quel moment vous avez fait chaque chose et les valeurs affichees dans le jeu (ex. TC 5 -> 6).")
    print()
    for left in range(countdown, 0, -5):
        print(f"   ... debut dans {left} s : revenez dans le jeu")
        time.sleep(min(5, left))
    print()
    print(">>> ENREGISTREMENT EN COURS : changez maintenant les reglages <<<")
    t0 = time.time()
    first = _vals(pages["physics"].read(Physics))
    last = None
    seen = {k: {first[k]} for k in FIELDS}
    print(f"[ 0.0 s] valeurs de depart : {first}")
    n = int(duration / step)
    last_line = 0.0
    for _ in range(n):
        v = _vals(pages["physics"].read(Physics))
        if time.time() - last_line >= 1.0:  # une ligne par seconde : on voit l'effet des boutons dans le temps
            last_line = time.time()
            print(f"[{last_line - t0:5.1f} s] tc={v['tc']}  abs={v['abs']}  repartition_freinage={v['brakeBias']}")
        # on n'affiche que ce qui change vraiment (l'activite de l'ABS/TC bouge sans arret : on la resume a part)
        for k in FIELDS:
            seen[k].add(v[k])
        key = {k: v[k] for k in ("brakeBias", "engineBrake", "ersPowerLevel", "ersRecoveryLevel", "ersHeatCharging", "autoShifterOn")}
        if key != last:
            if last is not None:
                changed = {k: (last[k], key[k]) for k in key if key[k] != last[k]}
                print(f"[{time.time() - t0:5.1f} s] a change : {changed}")
            last = key
        time.sleep(step)
    print()
    print("RESUME (valeurs differentes vues pendant l'enregistrement) :")
    for k in FIELDS:
        s = sorted(seen[k])
        shown = s if len(s) <= 12 else s[:6] + ["..."] + s[-6:]
        print(f"  {k:18s} {len(s):4d} valeur(s) : {shown}")
    print()
    print("TC / ABS : si ces deux champs montrent beaucoup de petites valeurs (0.0 a 1.0) qui bougent en roulant,")
    print("ce sont des ACTIVITES (l'aide intervient), pas le reglage.")
    for p in pages.values():
        try:
            p.close()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        sys.stdout = _Tee(os.path.join(HERE, "diagnostic_reglages_ac1.txt"))
    except Exception:
        pass
    try:
        main()
    except Exception:
        import traceback

        print()
        print("ERREUR PENDANT LE DIAGNOSTIC :")
        traceback.print_exc()
