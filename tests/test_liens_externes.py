"""Pas de lien de téléchargement hors de GitHub dans le dépôt.

16/12/2026 : GitHub a bloqué le compte ApexRadio pendant 2 jours parce qu'un README ajouté (module rF2) pointait vers
un .zip sur MediaFire : « ce schéma est souvent associé à des campagnes de virus ». Ce test refuse :
- les liens vers des sites de partage de fichiers (MediaFire, Mega, Google Drive, Dropbox…) ;
- les liens vers un .zip / .exe / .msi / .7z / .rar / .msix hébergé hors de GitHub, sauf la courte liste
  ci-dessous (téléchargements faits par le code ou par la fabrication de l'installateur, sites officiels).
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOSTS = r"mediafire\.com|mega\.nz|mega\.co\.nz|drive\.google\.com|docs\.google\.com/uc|dropbox\.com|wetransfer\.com|we\.tl|cdn\.discordapp\.com|media\.discordapp\.net|1drv\.ms|onedrive\.live\.com|sendspace\.com|anonfiles|gofile\.io|pixeldrain\.com|transfer\.sh|filebin"
FILES = re.compile(r"https?://[^\s\"'<>)\]]+\.(zip|exe|msi|msix|7z|rar)\b", re.I)
SHARE = re.compile(r"https?://[^\s\"'<>)\]]*(" + HOSTS + r")", re.I)
ALLOWED = {
    "https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip",  # modèle vocal (quickcmd.py), site officiel Vosk
    "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
    "https://alphacephei.com/vosk/models/vosk-model-small-tr-0.3.zip",  # version turque (quickcmd.py, installateur)
    "https://www.python.org/ftp/python/$py/python-$py-embed-amd64.zip",  # installateur : Python embarqué officiel
}


def _tracked():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except Exception:
        out = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and ".venv" not in p.parts]
    return [ROOT / f for f in out]


def test_pas_de_lien_de_telechargement_externe():
    bad = []
    for f in _tracked():
        if f.suffix.lower() in {
            ".png",
            ".jpg",
            ".ico",
            ".gif",
            ".webp",
            ".ttf",
            ".otf",
            ".woff",
            ".woff2",
            ".mp3",
            ".wav",
            ".onnx",
            ".pdf",
        }:
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in list(FILES.finditer(text)) + list(SHARE.finditer(text)):
            url = m.group(0)
            if url in ALLOWED or re.match(r"https?://(github\.com|objects\.githubusercontent\.com|raw\.githubusercontent\.com)/", url):
                continue
            bad.append(f"{f.relative_to(ROOT)}: {url}")
    assert not bad, "Lien de téléchargement hors de GitHub (risque de blocage du compte) :\n" + "\n".join(bad)
