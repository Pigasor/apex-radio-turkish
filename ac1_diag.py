"""Diagnostic Assetto Corsa pour Apex Radio : a lancer avec Diagnostic-AC1.bat PENDANT que tu es dans la voiture."""

import ctypes as C
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


class _Tee:
    """Affiche le texte ET le garde dans diagnostic_ac1.txt (a cote de ce fichier), pour pouvoir le copier tranquillement."""

    def __init__(self, path):
        self.out = sys.stdout
        self.f = open(path, "w", encoding="utf-8")

    def write(self, s):
        self.out.write(s)
        self.f.write(s)
        self.f.flush()

    def flush(self):
        self.out.flush()


try:
    sys.stdout = _Tee(os.path.join(HERE, "diagnostic_ac1.txt"))
except Exception:
    pass


def titre(t):
    print()
    print("=" * 60)
    print(t)
    print("=" * 60)


def main():
    print("DIAGNOSTIC ASSETTO CORSA POUR APEX RADIO")
    print("Python", sys.version.split()[0], "-", "64 bits" if sys.maxsize > 2**32 else "32 bits")
    if sys.platform != "win32":
        print("Ce diagnostic ne marche que sous Windows.")
        return
    print("Ce texte est aussi enregistre dans le fichier diagnostic_ac1.txt (dossier d'Apex Radio).")
    try:
        print("Droits administrateur :", "OUI" if C.windll.shell32.IsUserAnAdmin() else "non")
    except Exception:
        pass

    titre("ETAPE 1 : le jeu tourne-t-il ?")
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=15).stdout
    names = sorted({l.split('","')[0].strip('"') for l in out.splitlines() if l.strip()})
    hits = [
        n
        for n in names
        if n.lower() in ("acs.exe", "acs_x86.exe") or "assetto" in n.lower() or n.lower().startswith(("ac2", "acevo", "content"))
    ]
    print("Programmes lies a Assetto Corsa trouves :", hits or "AUCUN")
    if not any(n.lower() in ("acs.exe", "acs_x86.exe") for n in names):
        print(">>> acs.exe n'est pas en cours d'execution : lance la course d'abord, puis relance ce diagnostic.")

    titre("ETAPE 2 : memoire partagee")
    import ctypes.wintypes as WT

    k32 = C.WinDLL("kernel32", use_last_error=True)
    k32.OpenFileMappingW.restype = WT.HANDLE
    k32.OpenFileMappingW.argtypes = [WT.DWORD, WT.BOOL, WT.LPCWSTR]
    ok_all = True
    for n in ("physics", "graphics", "static"):
        res = None
        for prefix in ("Local\\", "Global\\", ""):
            h = k32.OpenFileMappingW(4, False, prefix + "acpmf_" + n)
            if h:
                res = prefix
                k32.CloseHandle(h)
                break
            err = C.get_last_error()
        if res is None:
            ok_all = False
            expl = {2: "introuvable (le jeu ne l'a pas cree)", 5: "ACCES REFUSE (jeu et Apex Radio n'ont pas les memes droits)"}.get(
                err, ""
            )
            print(f"  acpmf_{n} : ECHEC, code {err} {expl}")
        else:
            print(f"  acpmf_{n} : OK (nom utilise : {res or '(sans prefixe)'}acpmf_{n})")
    if not ok_all:
        print(">>> La memoire partagee n'est pas lisible : c'est la cause du probleme.")
        return

    titre("ETAPE 3 : les donnees bougent-elles ? (8 secondes)")
    from ac1 import Graphics, Physics, Static, _Page, _txt

    pages = {k: _Page("acpmf_" + k) for k in ("physics", "graphics", "static")}
    for p in pages.values():
        p.open()
    st = pages["static"].read(Static)
    print("  Voiture :", _txt(st.carModel), "| Circuit :", _txt(st.track), "| Version AC :", _txt(st.acVersion))
    print(
        "  Reglages de la seance (valeurs brutes du jeu) : usure pneus =",
        round(st.aidTireRate, 3),
        "| consommation essence =",
        round(st.aidFuelRate, 3),
        "| degats mecaniques =",
        round(st.aidMechanicalDamage, 3),
        "| penalites =",
        st.penaltiesEnabled,
    )
    for i in range(8):
        g = pages["graphics"].read(Graphics)
        p = pages["physics"].read(Physics)
        print(
            f"  status={g.status} (2=en piste) paquet={g.packetId} vitesse={p.speedKmh:.0f} km/h "
            f"essence={p.fuel:.1f} L tours={g.completedLaps} position={g.position}"
        )
        print(f"     STANDS : limiteur={p.pitLimiterOn} | voie des stands={g.isInPitLane} | au stand (box)={g.isInPit}")
        print(
            "     PNEUS (AVG, AVD, ARG, ARD) : usure brute",
            [round(x, 3) for x in p.tyreWear],
            "| saleté",
            [round(x, 3) for x in p.tyreDirtyLevel],
            "| temp coeur",
            [round(x) for x in p.tyreCoreTemperature],
            "| pression",
            [round(x, 1) for x in p.wheelsPressure],
        )
        print(
            "     DEGATS bruts (avant, arriere, gauche, droite, centre) :",
            [round(x, 2) for x in p.carDamage],
            "| roues hors piste :",
            p.numberOfTyresOut,
        )
        time.sleep(1)
    for p in pages.values():
        p.close()

    titre("ETAPE 4 : lecture par Apex Radio (source AC1)")
    from ac1 import AC1Source

    src = AC1Source()
    print("  acs.exe detecte :", src._game_running())
    print("  alive() :", src.alive())
    s = src.read()
    print("  connecte:", s.connected, "| en piste:", s.on_track, "| jeu:", s.game)
    print("  circuit:", s.track, "| voiture:", s.car, "| session:", s.session)
    print("  essence:", s.fuel, "| position:", s.position, "| tours:", s.laps_done)
    src.close()

    titre("ETAPE 5 : chaine complete d'Apex Radio (detection automatique)")
    try:
        import telemetry

        a = telemetry.AutoSource()
        for i in range(8):
            s = a.read()
            print(f"  jeu choisi: {a.cur.game} | connecte: {s.connected} | en piste: {s.on_track} | temps: {s.elapsed:.1f}")
            time.sleep(1)
        a.close()
    except Exception:
        print("  ERREUR :")
        traceback.print_exc()

    titre("ETAPE 6 : application ApexRadioAC1 dans le jeu (spotter et ecarts)")
    try:
        from ac1 import AC1Source, feed_path

        src = AC1Source()
        fp = feed_path()
        print("  fichier :", fp, "| existe :", fp.exists())
        feed = None
        for i in range(10):
            src.spot_sample()
            feed = src._cars.get()
            if feed:
                break
            time.sleep(0.3)
        if not feed:
            print("  >>> Aucune voiture recue. L'application n'est pas activee dans le jeu (barre d'icones au bord droit de l'ecran),")
            print(
                "      ou elle n'est pas cochee dans Content Manager (Parametres > Python apps), ou pas installee (Installer-app-AC1.bat)."
            )
        else:
            print("  voitures recues :", len(feed["cars"]))
            for c in feed["cars"][:6]:
                print("   ", c["id"], c["name"], c["model"], "place", c["lb"], "tours", c["laps"], "pit" if c["pit"] else "")
            for i in range(30):
                src.spot_sample()
                time.sleep(0.02)
            print("  repere detecte : miroir =", src.mirror, "| mesures", src._votes, "(0 mesure = valeur par defaut)")
        src.close()
    except Exception:
        traceback.print_exc()


try:
    main()
except Exception:
    print()
    print("ERREUR PENDANT LE DIAGNOSTIC :")
    traceback.print_exc()
