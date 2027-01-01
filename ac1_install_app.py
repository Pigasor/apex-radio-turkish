"""Installe l'application ApexRadioAC1 dans Assetto Corsa (a lancer avec Installer-app-AC1.bat)."""

import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "ac1_app" / "ApexRadioAC1"


def valid(root) -> bool:
    return bool(root) and (Path(root) / "acs.exe").exists() and (Path(root) / "apps" / "python").is_dir()


def from_running_game():
    """Le jeu tourne : Windows sait ou se trouve acs.exe."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-Process acs -ErrorAction SilentlyContinue | Select-Object -First 1).Path"],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=20,
        ).stdout.strip()
        return Path(out).parent if out else None
    except Exception:
        return None


def steam_libraries():
    libs = []
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            libs.append(Path(winreg.QueryValueEx(k, "SteamPath")[0]))
    except Exception:
        pass
    for p in (r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"):
        libs.append(Path(p))
    for lib in list(libs):
        vdf = lib / "steamapps" / "libraryfolders.vdf"
        try:
            for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                libs.append(Path(m.group(1).replace("\\\\", "\\")))
        except OSError:
            pass
    seen, out = set(), []
    for lib in libs:
        if str(lib).lower() not in seen:
            seen.add(str(lib).lower())
            out.append(lib)
    return out


def find_game():
    root = from_running_game()
    if valid(root):
        return root
    for lib in steam_libraries():
        root = lib / "steamapps" / "common" / "assettocorsa"
        if valid(root):
            return root
    return None


def install(root) -> Path:
    dst = Path(root) / "apps" / "python" / "ApexRadioAC1"
    shutil.copytree(SRC, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


def main() -> None:
    print("INSTALLATION DE L'APPLICATION APEXRADIOAC1 DANS ASSETTO CORSA")
    print()
    if not SRC.is_dir():
        print("Dossier ac1_app introuvable a cote de ce fichier : recopie bien tout le contenu du zip.")
        return
    root = find_game()
    if root:
        print("Assetto Corsa trouve :", root)
    else:
        print("Je ne trouve pas Assetto Corsa tout seul.")
        print("Astuce : lance le jeu, puis relance cet installateur.")
        print("Ou colle ici le dossier d'Assetto Corsa (celui qui contient acs.exe), par exemple")
        print(r"D:\SteamLibrary\steamapps\common\assettocorsa")
        while True:
            try:
                txt = input("Dossier : ").strip().strip('"')
            except EOFError:
                return
            if not txt:
                return
            if valid(txt):
                root = Path(txt)
                break
            print("Ce dossier ne contient pas acs.exe et apps\\python. Reessaie (ligne vide pour quitter).")
    try:
        dst = install(root)
    except PermissionError:
        print()
        print("Windows refuse d'ecrire dans ce dossier. Fais un clic droit sur Installer-app-AC1.bat,")
        print("puis 'Executer en tant qu'administrateur'. Ou copie a la main le dossier")
        print(f"{SRC}  vers  {Path(root) / 'apps' / 'python'}")
        return
    print()
    print("OK : application installee dans", dst)
    print()
    print("Derniere etape, UNE SEULE FOIS : activer l'application.")
    print("1. Dans Content Manager : Parametres > Python apps, coche 'ApexRadioAC1'.")
    print("   (Si elle n'apparait pas dans la liste, ferme et rouvre Content Manager.)")
    print("2. Lance la course et monte dans la voiture.")
    print("3. Amene la souris tout au bord DROIT de l'ecran du jeu : une barre d'icones apparait.")
    print("   Clique sur 'ApexRadioAC1' : une petite fenetre 'Apex Radio' s'ouvre (OK : N voitures).")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
