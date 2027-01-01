"""
Voix de l'ingénieur (étape 2).

- Voix principale : Piper (gratuit, local). Plusieurs voix au choix (menu « Voix » du tableau de bord),
  par défaut « Estelle » (Pocket TTS, Kyutai) en français et « LJ » en anglais. Chaque fichier de voix (~60 à 115 Mo)
  est téléchargé une seule fois, la première fois qu'on la choisit.
- Effet radio : filtre passe-bande + légère saturation + petit "clic" de micro.
- Secours : si Piper n'est pas disponible, la voix intégrée de Windows prend le relais.

Les messages urgents (box, neutralisation) passent devant les autres.
"""

from __future__ import annotations

import evenements
import io
import queue
import re
import subprocess
import sys
import threading
import wave
from pathlib import Path

HERE = Path(__file__).parent
from paths import LOCAL  # noqa: E402

MODELS = LOCAL / "models"
BUNDLED = HERE / "bundled"  # fournie avec l'installateur (pas « models » : paths.migrate() le déplacerait)
import i18n

# Voix proposées : seulement des licences libres sans restriction commerciale (vérifié sur les MODEL_CARD de Piper).
# id -> (langue, nom du modèle, dossier sur Hugging Face, n° de voix, nom affiché, femme ?, taille en Mo)
KOKORO = "kokoro"  # « dossier » des voix Kokoro (pas sur le dépôt des voix Piper)
KOKORO_MODEL = "kokoro-v1.0"
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_RATE = 24000
# 1re lettre du nom de la voix Kokoro -> langue espeak-ng (a : américain, b : britannique, i : italien)
KOKORO_LANG = {"a": "en-us", "b": "en-gb-x-rp", "i": "it"}
# Voix Pocket TTS (Kyutai, modèle français 6 couches, CC BY 4.0), converties pour Apex Radio sans PyTorch (pocket.py,
# tools/pocket_export.py). Fichiers joints à une version de test du dépôt (jamais « latest »), pas d'autre hébergeur.
POCKET = "pocket"
POCKET_MODEL = "pocket-fr"
POCKET_URL = "https://github.com/ApexRadio/apex-radio/releases/download/voix-pocket-1/"
POCKET_FILES = ("flow_main_int8.onnx", "flow_net_int8.onnx", "mimi_decoder.onnx", "text_embed.npy", "tokenizer.json")
POCKET_RATE = 24000
VOICES = {
    # 21/12 : Estelle et Paul remplacent Jessica et Pierre (enregistrements upmc à la licence douteuse, retirés du choix)
    "estelle": ("fr", POCKET_MODEL, POCKET, "estelle", "Estelle", True, 170),  # Pocket TTS ; voix : enregistrement CC0
    "paul": ("fr", POCKET_MODEL, POCKET, "paul", "Paul", False, 170),  # Pocket TTS ; voix : VCTK p259, CC BY 4.0
    "siwis": ("fr", "fr_FR-siwis-medium", "fr/fr_FR/siwis/medium/", 0, "Siwis", True, 63),  # CC BY 4.0 (SIWIS, Univ. Édimbourg)
    # 24/12 : pack de voix (idée de Laurent : « récupérer le maximum de voix »). Les autres voix libres du catalogue
    # Pocket TTS, avec le même modèle français qu'Estelle et Paul : seul l'état de la voix (~3 Mo) est à télécharger.
    # Voix anglaises qui parlent français (léger accent). États de voix Kyutai (kyutai/pocket-tts-without-voice-cloning,
    # révision a7056f50) faits à partir de kyutai/tts-voices : VCTK (CC BY 4.0, Univ. Édimbourg), voice-zero et
    # voice-donations (CC0), alba-mackenna (CC BY 4.0). Écartées : Cosette (Expresso) et Jean (EARS), usage non commercial.
    **{
        k: ("fr", POCKET_MODEL, POCKET, k.removesuffix("_fr"), name, fem, 3)
        for k, name, fem in (
            ("alba", "Alba", True),  # alba-mackenna/casual.wav, CC BY 4.0
            ("anna", "Anna", True),  # VCTK p228
            ("azelma", "Azelma", True),  # VCTK p303
            ("eponine", "Éponine", True),  # VCTK p262
            ("eve", "Eve", True),  # VCTK p361
            ("fantine", "Fantine", True),  # VCTK p244
            ("jane", "Jane", True),  # VCTK p339
            ("mary", "Mary", True),  # VCTK p333
            ("vera", "Vera", True),  # VCTK p229
            ("caro_davy", "Caro", True),  # voice-zero, CC0
            ("george", "George", False),  # VCTK p315
            ("charles", "Charles", False),  # VCTK p254
            ("michael_fr", "Michael", False),  # VCTK p360 (id « michael » déjà pris par la voix anglaise Kokoro)
            ("bill_boerst", "Bill", False),  # voice-zero, CC0
            ("peter_yearsley", "Peter", False),  # voice-zero, CC0
            # Marius, Javert et Stuart retirées le 25/12 : « horribles » d'après Laurent
        )
    },
    "lj": ("en", "en_US-ljspeech-high", "en/en_US/ljspeech/high/", 0, "LJ", True, 114),  # domaine public (LJ Speech)
    "kristin": ("en", "en_US-kristin-medium", "en/en_US/kristin/medium/", 0, "Kristin", True, 64),  # domaine public (LibriVox)
    "john": ("en", "en_US-john-medium", "en/en_US/john/medium/", 0, "John", False, 64),  # domaine public (LibriVox)
    "northern": (
        "en",
        "en_GB-northern_english_male-medium",
        "en/en_GB/northern_english_male/medium/",
        0,
        "Northern",
        False,
        63,
    ),  # CC BY-SA 4.0 (OpenSLR 83)
    # allemand (Piper 1.5 ou plus) : données CC0 ; Kerstin affinée depuis Hi-Fi TTS 92 (CC BY 4.0), Thorsten depuis rdh (CC0)
    "kerstin": ("de", "de_DE-kerstin-medium", "de/de_DE/kerstin/medium/", 0, "Kerstin", True, 63),
    "thorsten": ("de", "de_DE-thorsten-medium", "de/de_DE/thorsten/medium/", 0, "Thorsten", False, 63),
    # espagnol, italien, portugais (Brésil), néerlandais (Piper 1.5 ou plus) : données CC0 (OHF-Voice voice-datasets),
    # sauf Sharvard (CC BY 3.0, Univ. Édimbourg) ; bases d'entraînement Hi-Fi TTS 92 (CC BY 4.0) ou rdh (CC0)
    "sharvard": ("es", "es_ES-sharvard-medium", "es/es_ES/sharvard/medium/", 1, "Sharvard", True, 77),
    "davefx": ("es", "es_ES-davefx-medium", "es/es_ES/davefx/medium/", 0, "Davefx", False, 63),
    "paola": ("it", "it_IT-paola-medium", "it/it_IT/paola/medium/", 0, "Paola", True, 63),
    # 28/12 : voix d'homme en italien (un joueur n'avait que Paola) ; Kokoro-82M, Apache 2.0
    "nicola": ("it", KOKORO_MODEL, KOKORO, "im_nicola", "Nicola (Kokoro)", False, 350),
    "faber": ("pt", "pt_BR-faber-medium", "pt/pt_BR/faber/medium/", 0, "Faber", False, 63),
    "cadu": ("pt", "pt_BR-cadu-medium", "pt/pt_BR/cadu/medium/", 0, "Cadu", False, 63),
    "nathalie": ("nl", "nl_BE-nathalie-medium", "nl/nl_BE/nathalie/medium/", 0, "Nathalie", True, 63),
    "pim": ("nl", "nl_NL-pim-medium", "nl/nl_NL/pim/medium/", 0, "Pim", False, 63),
    # anglais, moteur Kokoro (13/12 : « la voix fait robotique ») : modèle Kokoro-82M, licence Apache 2.0, local comme
    # Piper. Le « speaker » est le nom de la voix Kokoro ; un seul modèle (~350 Mo) pour toutes les voix Kokoro.
    "michael": ("en", KOKORO_MODEL, KOKORO, "am_michael", "Michael (Kokoro)", False, 350),
    "emma": ("en", KOKORO_MODEL, KOKORO, "bf_emma", "Emma (Kokoro)", True, 350),
    # turc : Ceren et Kaan parlent avec les voix neuronales de Microsoft (en ligne, voir ONLINE) ;
    # sans internet, c'est la voix Piper indiquée ici (DFKI, CC BY-NC-SA 4.0 : usage non commercial) qui prend le relais
    "ceren": ("tr", "tr_TR-dfki-medium", "tr/tr_TR/dfki/medium/", 0, "Ceren", True, 63),
    "kaan": ("tr", "tr_TR-dfki-medium", "tr/tr_TR/dfki/medium/", 0, "Kaan", False, 63),
    "kaan_cd": ("tr", "tr_TR-dfki-medium", "tr/tr_TR/dfki/medium/", 0, "Kaan", False, 63),  # « Kaan · çevrimdışı » dans le menu
}
# id -> (voix Microsoft, débit, hauteur). Service de lecture à voix haute d'Edge (paquet edge-tts) : il faut internet,
# et le texte des messages part chez Microsoft. Pas une API officielle : si elle ne répond plus, Piper prend le relais.
ONLINE = {"ceren": ("tr-TR-EmelNeural", "+5%", "+10Hz"), "kaan": ("tr-TR-AhmetNeural", "+8%", "+0Hz")}
# préparés dès le chargement de la voix en ligne : spotter d'abord, puis les messages urgents au texte fixe
PREWARM_TR = (
    "Üç araç yan yana!",
    "Solda araç!",
    "Sağda araç!",
    "Temiz.",
    "Tüm pistte sarı bayrak! Yavaşla.",
    "Sarı bayrak bitti, yarış devam ediyor.",
    "Damalı bayrak! Tebrikler.",
    "Bu tur box.",
    "Dikkat, lastikler ve frenler soğuk. İlk frenajda yavaş.",
    "Lastikler ve frenler ısındı. Hadi, artık bastırabilirsin!",
    "Cezayı çekmek için son tur, bu turun sonunda pite gir!",
    "Araçtan bir parça koptu.",
)
DEFAULT = {"fr": "estelle", "en": "lj", "de": "kerstin", "es": "sharvard", "it": "paola", "pt": "faber", "nl": "nathalie", "tr": "kaan"}
# prononciation des symboles, et virgule décimale (3,6) ou point (3.6), par langue de voix
SPOKEN = {
    "fr": (" pour cent", " degrés", True),
    "en": (" percent", " degrees", False),
    "de": (" Prozent", " Grad", True),
    "es": (" por ciento", " grados", True),
    "it": (" per cento", " gradi", True),
    "pt": (" por cento", " graus", True),
    "nl": (" procent", " graden", True),
    "tr": (" yüzde", " derece", True),
}
CHOICE = dict(DEFAULT)  # langue -> id de voix choisie (rempli depuis config.json au démarrage)


def voice_lang(lang: str | None = None) -> str:
    """Langue de la voix : celle de l'appli si on a une voix pour elle (DEFAULT), sinon l'anglais."""
    lang = lang or i18n.LANG
    return lang if lang in DEFAULT else "en"


def current_id(lang: str | None = None) -> str:
    lang = voice_lang(lang)
    vid = CHOICE.get(lang)
    return vid if vid in VOICES and VOICES[vid][0] == lang else DEFAULT[lang]


def L_ready(name: str) -> str:
    return i18n.L(f"Ici {name}, je prends la radio.", f"{name} here, I've got the radio.")


def engineer_name() -> str:
    return VOICES[current_id()][4]


def engineer_female() -> bool:
    return VOICES[current_id()][5]


PACK = {k for k, v in VOICES.items() if v[2] == POCKET and k not in ("estelle", "paul")}  # le pack de voix du 24/12
# 24/12 (idée d'un membre, relayée par Laurent) : un portrait par ingé dans le choix de la voix, une image par voix :
# ui/portraits/<id de la voix>.webp (personnages inventés, images générées par IA pour Apex Radio).
PORTRAITS = Path(__file__).resolve().parent / "ui" / "portraits"


def portrait(k: str) -> Path | None:
    """Le portrait de la voix k, s'il y en a un (sinon le tableau de bord montre l'initiale)."""
    f = PORTRAITS / f"{k}.webp"
    return f if re.fullmatch(r"[a-z_]+", k) and f.is_file() else None


def _size_mb(k: str) -> int:
    """Ce qu'il reste à télécharger : pour une voix Pocket, seulement son état (~3 Mo) si le modèle est déjà là."""
    v = VOICES[k]
    if v[2] == POCKET:
        model_here = all(f.exists() for f in Voice._files(k) if f.parent.name != "voix")
        return 3 if model_here else 170
    return v[6]


def catalog(lang: str | None = None) -> list[dict]:
    """Voix proposées pour une langue, pour le menu du tableau de bord (pack : rangées à part dans le menu)."""
    lang = voice_lang(lang)
    return [
        {
            "id": k,
            "name": v[4],
            "female": v[5],
            "mb": _size_mb(k),
            "online": k in ONLINE,
            "label": v[4] + (" · çevrimdışı" if k.endswith("_cd") else ""),
            "ready": k in ONLINE or all(f.exists() for f in Voice._files(k)),
            "pack": k in PACK,
            "portrait": portrait(k) is not None,
        }
        for k, v in VOICES.items()
        if v[0] == lang
    ]


OLD_FR = {"jessica": ("estelle", "Jessica"), "pierre": ("paul", "Pierre")}  # 21/12 : voix retirées -> remplaçantes


def migrate_choice(choice: dict) -> tuple[str, str] | None:
    """Jessica -> Estelle, Pierre -> Paul (voix retirées). Renvoie (ancien nom, nouveau nom) pour l'annoncer, ou None."""
    old = choice.get("fr")
    if old in OLD_FR:
        choice["fr"] = OLD_FR[old][0]
        return OLD_FR[old][1], VOICES[OLD_FR[old][0]][4]
    return None


BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
SPEAKER = 0
SPEED = 0.92  # < 1 = plus rapide
# 24/12 (intonation, idée de Laurent du 17/12 : débit selon l'urgence) : le spotter et les messages urgents (box,
# drapeaux, contact) un peu plus vite que les infos. 1.0 = même débit pour tout.
FAST = 1.08
EXCLAIM = True  # voix Pocket : les « ! » sont gardés (le ton change : « Victoire ! », « À gauche ! »)
# effet radio (filtre, saturation, clic de micro) ; réglable : ⚙️ Réglages > Effet radio. Coupé par défaut depuis le 23/12
# (Laurent : « les voix sont beaucoup mieux sans l'effet radio ; si les gens veulent le mettre, ils le cocheront »)
RADIO_EFFECT = False


def trim_wav(wav: bytes, lead: float = 0.03, tail: float = 0.12) -> bytes:
    """28/12 (joueurs LMU : « le spotter annonce tard ») : les voix commencent par ~0,25 s de silence, entendu comme du
    retard. On le retire des phrases prêtes à l'avance (spotter, drapeaux), en gardant un souffle avant et après."""
    try:
        import numpy as np

        with wave.open(io.BytesIO(wav)) as w:
            rate, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        if sw != 2 or ch != 1 or not len(x):
            return wav
        a = np.abs(x.astype(np.int32))
        loud = np.nonzero(a > 0.05 * a.max())[0]
        if not len(loud):
            return wav
        i, j = max(0, loud[0] - int(lead * rate)), min(len(x), loud[-1] + int(tail * rate))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(x[i:j].tobytes())
        return buf.getvalue()
    except Exception:
        return wav


# 28/12 : drapeaux préparés à l'avance (phrases figées de strategy._flags), comme le spotter
WARM_URGENT = (
    "Drapeau jaune ! Ralentis.",
    "Drapeau jaune sur tout le circuit, on ralentit !",
    "Drapeau jaune ! Pas de dépassement, on lève le pied.",
    "Drapeau bleu, voiture plus rapide derrière. Laisse-la passer.",
    "Bleu ! Une voiture plus rapide arrive, garde ta ligne et laisse passer.",
    "Full course yellow! Slow down.",
    "Full course yellow, slow it down!",
    "Full course yellow! No overtaking, ease off.",
    "Blue flag, faster car behind. Let it through.",
    "Blue flag! Faster car coming, hold your line and let it by.",
)


def debit(text: str, spot: bool = False, urgent: bool = False) -> float:
    """Débit d'une phrase : le spotter et les alertes courtes (« Box, box ! », « Limiteur ! ») un peu plus vite ;
    les infos et les réponses à tes questions (urgentes elles aussi, mais plus longues) au débit normal."""
    words = [w for w in text.split() if any(c.isalnum() for c in w)]  # « ! » seul n'est pas un mot
    return FAST if spot or (urgent and len(words) <= 5) else 1.0


_TR_UNITS = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_TR_UNITS_ORD = ["", "birinci", "ikinci", "üçüncü", "dördüncü", "beşinci", "altıncı", "yedinci", "sekizinci", "dokuzuncu"]
_TR_TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_TR_TENS_ORD = ["", "onuncu", "yirminci", "otuzuncu", "kırkıncı", "ellinci", "altmışıncı", "yetmişinci", "sekseninci", "doksanıncı"]


def ordinal_tr(n: int) -> str:
    """5 -> « beşinci », 12 -> « on ikinci », 120 -> « yüz yirminci » (1 à 999)."""
    if not 0 < n < 1000:
        return f"{n}."
    h, t, u = n // 100, n // 10 % 10, n % 10
    words = [] if not h else ["yüz"] if h == 1 else [_TR_UNITS[h], "yüz"]
    if u:
        words += [_TR_TENS[t], _TR_UNITS_ORD[u]]
    elif t:
        words.append(_TR_TENS_ORD[t])
    else:
        words[-1] = "yüzüncü"
    return " ".join(w for w in words if w)


# ------------------------------------------------------------ prononciation (turc)
# eSpeak met l'accent turc sur la dernière syllabe. C'est faux pour certains mots courants (« HAdi », « HArika »),
# pour le présent en -iyor (« kazaNIyorsun ») et pour l'impératif négatif (« bıRAKma »).
# Mot (sans accent graphique, minuscules) -> syllabe accentuée, comptée depuis 1.
_TR_STRESS = {
    "hadi": 1,
    "haydi": 1,
    "harika": 1,
    "harikasın": 1,
    "şimdi": 1,
    "sonra": 1,
    "nasıl": 1,
    "belki": 1,
    "biraz": 1,
    "yani": 1,
    "işte": 1,
    "hemen": 1,
    "henüz": 1,
    "artık": 1,
    "önce": 1,
    "aynı": 1,
    "yalnızca": 1,
    "kimse": 1,
    "nerede": 1,
    "evet": 1,
    "hayır": 1,
    "merhaba": 2,
    "lütfen": 1,
    "süper": 1,
    "bravo": 1,
    "yine": 1,
    "ancak": 1,
    "hâlâ": 1,
    "hala": 1,
    "çünkü": 1,
    "sakın": 1,
    "yavaş": 1,
    "aferin": 1,
    "tamamen": 2,
    "gerçekten": 2,
    "bırakma": 2,
    "etme": 1,
    "verme": 1,
    "yapma": 1,
    "kaçırma": 2,
    "zorlama": 2,
    "unutma": 2,
    "durma": 1,
}
_TR_VOWELS = set("aeiouyæɑɐəɛɪɔʊœøɯʏ")


def _vowel_starts(ph: str) -> list[int]:
    """Position de la voyelle de chaque syllabe : la voix a appris l'accent juste avant la voyelle (« hˈadɪ »)."""
    return [i for i, c in enumerate(ph) if c in _TR_VOWELS and (i == 0 or ph[i - 1] not in _TR_VOWELS)]


def _restress(ph: str, syllable: int) -> str:
    bare = ph.replace("ˈ", "")
    st = _vowel_starts(bare)
    if not 1 <= syllable <= len(st):
        return ph
    k = st[syllable - 1]
    return bare[:k] + "ˈ" + bare[k:]


def _tr_word_stress(word: str, ph: str) -> str:
    w = word.lower().replace("i̇", "i")
    if w in _TR_STRESS:
        return _restress(ph, _TR_STRESS[w])
    m = re.search(r"(.*?[aeıioöuü])yor(um|sun|uz|sunuz|lar|du|muş)?$", w)
    if m and "ˈ" in ph:  # présent : accent sur la voyelle juste avant -yor
        n = sum(1 for c in m.group(1) if c in "aeıioöuü")
        return _restress(ph, n)
    return ph


def tr_stress(pv) -> None:
    """Corrige l'accent des mots turcs dans la phonémisation de Piper (une seule fois par voix chargée)."""
    if getattr(pv, "_tr_stress", False):
        return
    original = pv.phonemize

    def phonemize(text: str) -> list[list[str]]:
        words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", text)
        fixes = {}
        for w in {w.lower() for w in words}:
            parts = original(w)
            if len(parts) != 1:
                continue
            ph = "".join(parts[0])
            new = _tr_word_stress(w, ph)
            if new != ph:
                fixes[ph] = new
        out = []
        for sent in original(text):
            s = "".join(sent)
            for old, new in sorted(fixes.items(), key=lambda x: -len(x[0])):
                s = re.sub(r"(?<![^\s,.!?;:])" + re.escape(old) + r"(?![^\s,.!?;:])", new, s)
            out.append(list(s))
        return out

    pv.phonemize = phonemize
    pv._tr_stress = True


# mots étrangers écrits comme ils se prononcent en turc
_TR_SPELL = [
    (re.compile(r"\bsetup", re.I), "setap"),
    (re.compile(r"\bundercut", re.I), "andırkat"),
    (re.compile(r"\bovercut", re.I), "ovırkat"),
    (re.compile(r"\bslick", re.I), "slik"),
    (re.compile(r"\bspotter", re.I), "spotır"),
    (re.compile(r"\bHypercar", re.I), "hayperkar"),
    (re.compile(r"\bELMS\b"), "E L M S"),
    (re.compile(r"\bWEC\b"), "vek"),
    (re.compile(r"\bGT(\d)\b"), r"Ge Te \1"),
    (re.compile(r"\bGTE\b"), "Ge Te E"),
    (re.compile(r"\bLMP(\d)\b"), r"L M P \1"),
    (re.compile(r"\bLMU\b"), "L M U"),
]


def spoken(text: str, exclaim: bool = False) -> str:
    """Adapte le texte pour qu'il soit bien prononcé. exclaim : garde les « ! » (voix Pocket : le ton monte, « Victoire ! »
    sonne comme une victoire ; Piper et Kokoro les lisent moins bien, elles gardent le point)."""
    pct, deg, comma = SPOKEN.get(voice_lang(), SPOKEN["en"])
    if comma:
        text = re.sub(r"(\d)\.(\d)", r"\1,\2", text)  # 3.6 -> 3,6
    if voice_lang() == "tr":
        text = re.sub(r"%\s?(\d+(?:,\d+)?)", r"yüzde \1", text)  # %50 (écriture turque) -> yüzde 50
        text = re.sub(r"(\d+(?:,\d+)?)\s?%", r"yüzde \1", text)  # 50 % -> yüzde 50
        # « 5. virajda » -> « beşinci virajda » : sinon la voix s'arrête au point
        text = re.sub(r"\b(\d{1,3})\. (?=[a-zçğıöşü])", lambda m: ordinal_tr(int(m.group(1))) + " ", text)
        for rx, rep in _TR_SPELL:
            text = rx.sub(rep, text)
    text = text.replace("%", pct).replace("°", deg)
    text = re.sub(r"\bP(\d+)\b", r"P \1", text)
    if exclaim:
        text = re.sub(r"\s+([!?.,;:])", r"\1", text)  # « À gauche ! » -> « À gauche! » (l'espace devient un mot vide)
    else:
        text = text.replace("!", ".")
    if voice_lang() == "fr":
        # « spotter » et même « spotteur » sont lus à l'anglaise par la voix (« spoté », « spotiou »).
        # Écrit « sspotteur », elle le lit enfin en français : /spɔtœʁ/ (vérifié sur les phonèmes).
        text = re.sub(r"(?i)\bspott?(?:er|eur)(s?)\b", lambda m: ("S" if m.group(0)[0] == "S" else "s") + "spotteur" + m.group(1), text)
    return text


def _download(url: str, dest: Path, progress=None) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  Téléchargement de la voix : {dest.name} …")
    import net

    with net.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 16):
            if progress and total:
                progress(done * 100 // total)
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done * 100 // total:3d} %", end="", flush=True)
    print()
    tmp.replace(dest)


# ------------------------------------------------------------ prononciation (français)
_FEM = {"place", "seconde", "minute", "pénalité", "voiture", "fois", "position"}
_WORDS = ("tour", "seconde", "minute", "litre", "arrêt", "place", "pénalité", "degré", "dixième", "voiture", "position")
_PL_RE = re.compile(r"(?<![\d,.])(\d+(?:[.,]\d+)?)\s(" + "|".join(_WORDS) + r")s?\b")
_SPELL = [
    # 23/12 (tuto) : « des bips » était lu « bipse » ; au pluriel, le s ne se prononce pas
    (re.compile(r"\b(b)ips\b", re.I), r"\1ip"),
    (re.compile(r"\bsetups\b", re.I), "sétups"),
    (re.compile(r"\bsetup\b", re.I), "sétup"),
    # lettres seules : écrites comme on les dit (un « é » seul était lu « e accent aigu », « E » seul disparaissait)
    (re.compile(r"\bTC Cut\b", re.I), "té cé, keutt,"),
    (re.compile(r"\bTC Slip\b", re.I), "TC slip"),
    (re.compile(r"\bELMS\b"), "eu èl èm èss"),
    (re.compile(r"\bABS\b"), "a bé èss"),
    (re.compile(r"\bHypercars?\b", re.I), "Hyper car"),
    # « GT 3 » était lu « gé 3 » par la voix : on épelle
    (re.compile(r"\b(LM)?GT(\d)\b"), r"gé té \2"),
    (re.compile(r"\b(LM)?GTE\b"), "gé té euh"),
    (re.compile(r"\bLMP(\d)\b"), r"L M P \1"),
    (re.compile(r"\bLMDh\b", re.I), "L M D H"),
    (re.compile(r"\bLMH\b"), "èl èm ache"),
]


def speakable_fr(text: str) -> str:
    """Texte affiché -> texte prononcé : accords (« 1 place » -> « une place », « 1 tours » -> « 1 tour »,
    « 3 minute » -> « 3 minutes »), virgule décimale, et mots que la voix lit mal (setup, ELMS, Hypercar…)."""
    t = re.sub(r"(\d)\.(\d)", r"\1,\2", text)

    def agree(m: re.Match) -> str:
        num, word = m.group(1), m.group(2)
        try:
            v = float(num.replace(",", "."))
        except ValueError:
            return m.group(0)
        if num == "1" and word in _FEM:
            return f"une {word}"
        return f"{num} {word}{'s' if v >= 2 else ''}"

    t = _PL_RE.sub(agree, t)
    for rx, rep in _SPELL:
        t = rx.sub(rep, t)
    return t


VOL_MIN, VOL_QUIET, VOL_MAX = 0.1, 0.6, 1.6  # réglage du volume (barre des Réglages)


def quiet_gain(volume: float) -> float:
    """Sous 0,6 le son baisse en proportion (0,1 = environ 6 fois moins fort) ; au-dessus, inchangé."""
    return max(VOL_MIN, min(1.0, volume / VOL_QUIET))


def _quieter(pcm16: bytes, volume: float) -> bytes:
    """Sans effet radio : même réglage de volume pour les oreilles sensibles (au-dessus de 0,6, rien ne change)."""
    g = quiet_gain(volume)
    if g >= 1.0:
        return pcm16
    import numpy as np

    x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) * g
    return x.astype(np.int16).tobytes()


def _louder(pcm16: bytes, volume: float) -> bytes:
    """Sans effet radio, pour Estelle et Paul (Pocket) : leur voix sort bien plus bas que celles de Piper (23/12,
    Laurent : « beaucoup mieux sans le mode radio, mais on ne l'entend pas beaucoup »). On la ramène à un niveau fort
    et régulier (légère compression, sans couleur radio), puis le réglage de volume s'applique."""
    import numpy as np

    x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak < 1e-4:
        return pcm16
    comp = min(max(volume, VOL_QUIET), VOL_MAX)  # 0,6 à 1,6
    k = 1.2 + 0.8 * comp  # compression douce : 1,7 à 2,5
    y = np.tanh(k * x / peak) / np.tanh(k) * min(0.97, 0.62 + 0.22 * comp) * quiet_gain(volume)
    return (y * 32767).astype(np.int16).tobytes()


def _radio(pcm16: bytes, rate: int, volume: float = 1.3) -> bytes:
    """Effet radio : bande 300–3400 Hz, saturation douce, petit clic de micro."""
    import numpy as np

    x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    gain = np.clip((f - 200) / 150, 0, 1) * np.clip((3800 - f) / 600, 0, 1)
    x = np.fft.irfft(spec * gain, n=len(x))
    # volume : plus de "compression" radio + niveau plus haut (1.0 = ancien niveau, 1.6 = max). Sous 0,6
    # (oreilles sensibles, 18/12) : même son de radio, juste plus bas, clics de micro compris
    comp = max(volume, VOL_QUIET)
    x = np.tanh(2.2 * comp * x / (np.max(np.abs(x)) or 1.0)) * min(0.99, 0.6 + 0.25 * comp) * quiet_gain(volume)
    i = np.arange(int(rate * 0.012))
    click = 0.5 * quiet_gain(volume) * np.sin(i * 0.9) * np.exp(-i / 40)
    gap = np.zeros(int(rate * 0.04))
    y = np.concatenate([click, gap, x, gap, click])
    return (np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()


def light_options(threads: int = 2):
    """Réglages du calcul de la voix : peu de cœurs, et pas d'attente active entre deux calculs, pour que le jeu
    garde ses images par seconde (retour d'un pilote, 20/12 : grosse chute d'images/s à chaque phrase)."""
    import onnxruntime as ort

    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.inter_op_num_threads = 1
    so.add_session_config_entry("session.intra_op.allow_spinning", "0")
    so.add_session_config_entry("session.inter_op.allow_spinning", "0")
    return so


# 28/12 (plusieurs joueurs, dont un Ryzen 7 5700X avec Paul : chutes d'images/s quand l'ingé parle). Les voix Pocket
# (Estelle, Paul, le pack) se calculent pendant que l'ingé parle. Mesuré : le même travail au total sur 1 ou 2 cœurs
# (≈ 0,4 s de calcul par seconde de voix), mais sur 1 seul cœur il est étalé au lieu de prendre deux cœurs d'un coup,
# et reste plus de 2 fois plus rapide que la parole, même sur un petit processeur. Le fil de la voix passe aussi en
# priorité la plus basse de Windows (Voice._worker) : le jeu passe avant.
POCKET_THREADS = 1


def lower_this_thread() -> bool:
    """Le fil qui calcule la voix passe en priorité « la plus basse » (Windows seulement, ce fil seulement)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        k = ctypes.windll.kernel32
        return bool(k.SetThreadPriority(k.GetCurrentThread(), -2))  # THREAD_PRIORITY_LOWEST
    except Exception:
        return False


def light_session(model):
    import onnxruntime as ort

    return ort.InferenceSession(str(model), light_options(), providers=["CPUExecutionProvider"])


class KokoroEngine:
    """Kokoro-82M (Apache 2.0) en ONNX, sans nouvelle dépendance : onnxruntime et numpy (déjà là pour Piper), et
    l'espeak-ng de Piper pour les phonèmes (comme kokoro-onnx). Anglais et italien (la voix française de Kokoro est la
    même personne que Siwis, en à peine mieux)."""

    def __init__(self, model: Path, voices: Path) -> None:
        import json as _json

        import numpy as np

        self.sess = light_session(model)
        self.inputs = {i.name: i.type for i in self.sess.get_inputs()}
        self.voices = np.load(str(voices))
        self.vocab = _json.loads((Path(__file__).parent / "kokoro_vocab.json").read_text(encoding="utf-8"))
        from piper.phonemize_espeak import EspeakPhonemizer

        self.phon = EspeakPhonemizer()
        try:
            from piper.phonemize_espeak import ESPEAK_LOCK as lock
        except ImportError:
            lock = threading.Lock()
        self.lock = lock

    def phonemes(self, text: str, lang: str) -> list[str]:
        """Une chaîne de phonèmes par phrase (comme kokoro-onnx : espeak-ng, accents, ponctuation gardée)."""
        import unicodedata

        with self.lock:
            sents = self.phon.phonemize(lang, text)
        out = []
        for s in sents:
            p = unicodedata.normalize("NFC", "".join(s)).replace("ʲ", "")
            p = "".join(c for c in p if c in self.vocab).strip()
            if p:
                out.append(p)
        return out

    def synth(self, text: str, voice: str, speed: float = 1.05) -> bytes:
        import numpy as np

        lang = KOKORO_LANG.get(voice[:1], "en-us")
        style_all = self.voices[voice]
        tok_name = "input_ids" if "input_ids" in self.inputs else "tokens"
        audio = []
        for ph in self.phonemes(text, lang):
            toks = [self.vocab[c] for c in ph if c in self.vocab][:510]
            if not toks:
                continue
            style = style_all[min(len(toks), len(style_all)) - 1]
            sp = np.array([speed], dtype=np.int32 if "int" in self.inputs.get("speed", "") else np.float32)
            out = self.sess.run(
                None, {tok_name: np.array([[0, *toks, 0]], dtype=np.int64), "style": np.asarray(style, np.float32), "speed": sp}
            )
            audio.append(np.asarray(out[0], np.float32).reshape(-1))
            audio.append(np.zeros(int(KOKORO_RATE * 0.12), np.float32))
        if not audio:
            return b""
        a = np.concatenate(audio)
        a = a / max(1e-6, float(np.max(np.abs(a)))) * 0.9
        return (a * 32767).astype(np.int16).tobytes()


def output_devices() -> list[dict]:
    """Sorties son disponibles (API MME de Windows, comme pour les micros : la plus compatible)."""
    try:
        import sounddevice as sd

        default_out = sd.default.device[1]
        out, seen = [], set()
        for i, d in enumerate(sd.query_devices()):
            if d["max_output_channels"] > 0 and d["hostapi"] == 0 and d["name"] not in seen:
                seen.add(d["name"])
                out.append({"name": d["name"], "default": i == default_out})
        return out
    except Exception:
        return []


def beep_pcm(side: str, sr: int = 44100, vol: float = 0.35):
    """Bips du spotter en stéréo (colonnes : gauche, droite)."""
    import numpy as np

    def tone(f, d):
        t = np.arange(int(sr * d)) / sr
        env = np.minimum(1, np.minimum(t, t[::-1]) / 0.006)  # attaque / fin douces : pas de clic
        return (vol * np.sin(2 * np.pi * f * t) * env).astype("float32")

    gap = np.zeros(int(sr * 0.05), dtype="float32")
    if side == "brake":  # bip au point de freinage (essais) : un seul bip aigu dans les deux oreilles
        mono = tone(1500, 0.07)
        return np.stack([mono, mono], axis=1)
    if side == "clear":
        mono = np.concatenate([tone(660, 0.09), np.zeros(int(sr * 0.02), dtype="float32"), tone(520, 0.12)]) * 0.6
        return np.stack([mono, mono], axis=1)
    base = side.rstrip("2")  # iRacing : « left2 » / « right2 » = deux voitures du même côté → 3 bips de ce côté
    n = 3 if base == "both" or side.endswith("2") else 2
    mono = np.concatenate([x for _ in range(n) for x in (tone(1000 if base != "both" else 1250, 0.07), gap)])
    zero = np.zeros_like(mono)
    left = mono if base in {"left", "both"} else zero
    right = mono if base in {"right", "both"} else zero
    return np.stack([left, right], axis=1)


# 23/12 : Apex se fermait d'un coup, sans message, quand le pilote appuyait sur le bouton radio pendant que l'ingé
# parlait : le bip du micro (sd.play) fermait le flux de la voix au moment où la voix l'arrêtait elle-même (sd.stop),
# deux fils sur le même flux PortAudio. Maintenant chaque son a son propre flux, et deux fils n'ouvrent, ne démarrent,
# n'arrêtent ou ne ferment jamais un flux en même temps.
PA_LOCK = threading.RLock()


def play_stream(x, rate: int, dev=None, stop=None, latency="high") -> bool:
    """Joue x (float32, mono ou stéréo) sur la sortie dev (None = sortie par défaut), dans un flux à lui.
    stop() renvoie True : on coupe tout de suite. Renvoie False si le son a été coupé."""
    import time as _t

    import numpy as np
    import sounddevice as sd

    x = np.ascontiguousarray(x, dtype="float32")
    if x.ndim == 1:
        x = x[:, None]
    pos, done = [0], threading.Event()

    def cb(outdata, frames, t, status):
        i = pos[0]
        chunk = x[i : i + frames]
        outdata[: len(chunk)] = chunk
        if len(chunk) < frames:
            outdata[len(chunk) :] = 0
            raise sd.CallbackStop
        pos[0] = i + frames

    with PA_LOCK:
        st = sd.OutputStream(
            samplerate=rate, channels=x.shape[1], dtype="float32", device=dev, latency=latency, callback=cb, finished_callback=done.set
        )
        st.start()
    cut = False
    try:
        end = _t.monotonic() + len(x) / float(rate) + 3.0  # sécurité : jamais bloqué si la sortie ne répond plus
        while not done.wait(0.02):
            if stop is not None and stop():
                cut = True
                break
            if _t.monotonic() > end:
                break
    finally:
        with PA_LOCK:
            try:
                if not done.is_set():
                    st.abort()
            finally:
                st.close()
    return not cut


def output_index(name: str | None):
    """Numéro sounddevice de la sortie choisie (par son nom, car les numéros changent quand on branche un casque).
    None = sortie par défaut de Windows, ou sortie débranchée."""
    if not name:
        return None
    try:
        import sounddevice as sd

        for i, d in enumerate(sd.query_devices()):
            if d["max_output_channels"] > 0 and d["hostapi"] == 0 and d["name"] == name:
                return i
    except Exception:
        pass
    return None


class Voice:
    def __init__(self) -> None:
        self.enabled = True
        self.quiet = False  # mode silence : seulement l'urgent (box, neutralisation, spotter, réponses)
        self.volume = 1.3
        self.out_name = None  # sortie son choisie dans les réglages (None = sortie par défaut de Windows)
        self.engine = "aucune"
        self._q: queue.PriorityQueue = queue.PriorityQueue()
        self._n = 0
        self._piper = None
        self.loaded = None  # (langue, id de voix) actuellement chargé
        self.downloading = None  # {"name": ..., "pct": ...} pendant un téléchargement
        self._hush = threading.Event()  # le pilote appuie sur le bouton radio : on se tait
        self._slot = 0
        self._cut = threading.Event()  # une annonce du spotter arrive : on coupe la phrase en cours
        self._busy = None  # None, "spot" ou "info" : ce qui est en train d'être dit
        self._spot_cache = {}  # phrases du spotter déjà prêtes (pas de calcul au moment de parler)
        self._now_lock = threading.Lock()  # phrases prêtes jouées tout de suite (spotter, drapeaux)
        self._cache: dict = {}  # (voix en ligne, texte) -> (pcm16, débit) : phrases déjà reçues
        self._offline_until = 0.0  # voix en ligne injoignable : Piper jusqu'à cette heure
        self._warm_urgent: set = set()  # drapeaux préparés à l'avance, dans la langue de la voix
        threading.Thread(target=self._worker, daemon=True).start()

    # ------------------------------------------------------------ chargement
    def _load(self) -> None:
        try:
            from piper import PiperVoice  # noqa

            MODELS.mkdir(parents=True, exist_ok=True)
            vid = current_id()
            _, name, folder, speaker, shown, _, _ = VOICES[vid]
            onnx, cfg = self._files(vid)[:2]
            if folder == POCKET and not self._pocket_ok(vid):
                # modèle Pocket introuvable ou illisible : Siwis (Piper) en attendant, sans changer le choix
                vid = "siwis" if VOICES[vid][0] == "fr" else DEFAULT["en"]
                _, name, folder, speaker, shown, _, _ = VOICES[vid]
                onnx, cfg = self._files(vid)[:2]
            if folder == POCKET:
                if not all(f.exists() for f in self._files(vid)):
                    if (self._piper is not None or getattr(self, "_pocket", None)) and self.loaded and self.loaded[0] == voice_lang():
                        if not self.downloading:
                            threading.Thread(target=self._fetch, args=(vid,), daemon=True).start()
                        return
                    self._fetch(vid)
                pk = getattr(self, "_pocket", None)
                if pk is None:
                    import pocket

                    self._pocket = pocket.PocketVoice(onnx.parent, speaker, sess_options=light_options(POCKET_THREADS))
                elif getattr(self, "speaker", None) != speaker:
                    self._pocket.set_voice(speaker)
                self._model, self.speaker = name, speaker
                self.loaded = (voice_lang(), vid)
                self.engine = f"Pocket · {shown}"
                print(f"  Voix : {self.engine}")
                return
            if folder == KOKORO:
                if not (cfg.exists() and onnx.exists()):
                    if self._piper is not None and self.loaded and self.loaded[0] == voice_lang():
                        if not self.downloading:
                            threading.Thread(target=self._fetch, args=(vid,), daemon=True).start()
                        return
                    self._fetch(vid)
                if getattr(self, "_kokoro", None) is None:
                    self._kokoro = KokoroEngine(onnx, cfg)
                self._model, self.speaker = name, speaker
                self.loaded = (voice_lang(), vid)
                self.engine = f"Kokoro · {shown.split(' (')[0]}"
                print(f"  Voix : {self.engine}")
                return
            if not (cfg.exists() and onnx.exists()):
                if self._piper is not None and self.loaded and self.loaded[0] == voice_lang():
                    # même langue : on garde la voix actuelle pendant le téléchargement de la nouvelle (en arrière-plan)
                    if not self.downloading:
                        threading.Thread(target=self._fetch, args=(vid,), daemon=True).start()
                    return
                self._fetch(vid)  # tout premier lancement : il faut bien une voix
            if self._piper is None or getattr(self, "_model", None) != name:
                self._piper = PiperVoice.load(onnx, config_path=cfg)
                try:  # Piper prend tous les cœurs du processeur : chute d'images/s dans le jeu à chaque phrase
                    self._piper.session = light_session(onnx)
                except Exception as e:
                    print(f"  Voix : réglage léger impossible ({e!r}), voix normale.")
                self._model = name
            self.speaker = speaker
            self.loaded = (voice_lang(), vid)
            self.engine = f"Microsoft · {shown}" if vid in ONLINE else f"Piper · {shown}"
        except Exception as e:
            import traceback

            traceback.print_exc()
            self.loaded = (voice_lang(), current_id())  # pas de nouvel essai à chaque annonce
            if self._piper is None:
                print(f"  Voix Piper indisponible ({e!r}). Utilisation de la voix Windows.")
                self.engine = "Windows" if sys.platform == "win32" else "aucune"
            else:
                print(f"  Nouvelle voix indisponible ({e!r}), on garde la voix actuelle.")
        print(f"  Voix : {self.engine}")

    def _pocket_ok(self, vid: str) -> bool:
        """La voix Pocket est-elle utilisable ? (téléchargée, ou téléchargeable ; un échec n'est retenté qu'une fois)"""
        if all(f.exists() for f in self._files(vid)):
            return True
        if getattr(self, "_pocket_failed", False):
            return False
        if self._piper is not None or getattr(self, "_pocket", None):
            return True  # une voix parle déjà : le téléchargement se fera en arrière-plan
        self._fetch(vid)
        ok = all(f.exists() for f in self._files(vid))
        self._pocket_failed = not ok
        return ok

    @staticmethod
    def _files(vid: str) -> tuple[Path, ...]:
        name = VOICES[vid][1]
        if VOICES[vid][2] == POCKET:  # le modèle (commun aux voix Pocket) + l'état de la voix
            d = MODELS / name
            return (d / POCKET_FILES[0], d / "voix" / f"{VOICES[vid][3]}.npz") + tuple(d / f for f in POCKET_FILES[1:])
        if VOICES[vid][2] == KOKORO:
            return MODELS / f"{name}.onnx", MODELS / "voices-v1.0.bin"
        d = BUNDLED if (BUNDLED / f"{name}.onnx").exists() and (BUNDLED / f"{name}.onnx.json").exists() else MODELS
        return d / f"{name}.onnx", d / f"{name}.onnx.json"

    def _fetch(self, vid: str) -> None:
        """Télécharge les fichiers d'une voix (une seule fois)."""
        _, name, folder, _, shown, _, _ = VOICES[vid]
        url = (KOKORO_URL + name) if folder == KOKORO else BASE_URL + folder + name
        onnx, cfg = self._files(vid)[:2]
        self.downloading = {"name": shown, "pct": 0}
        try:
            if folder == POCKET:
                need = [f for f in self._files(vid) if not f.exists()]
                for i, f in enumerate(need):
                    f.parent.mkdir(parents=True, exist_ok=True)
                    asset = f"{VOICES[vid][3]}.npz" if f.parent.name == "voix" else f.name
                    base = i * 100 // len(need)
                    _download(
                        POCKET_URL + asset,
                        f,
                        lambda pct, b=base: self.downloading and self.downloading.update(pct=b + pct // len(need)),
                    )
            elif not cfg.exists():
                _download((KOKORO_URL + cfg.name) if folder == KOKORO else url + ".onnx.json", cfg)
            if folder != POCKET and not onnx.exists():
                _download(url + ".onnx", onnx, lambda pct: self.downloading and self.downloading.update(pct=pct))
        except Exception as e:
            print(f"  Téléchargement de la voix {shown} impossible : {e!r}")
            self.downloading = None
            old = self.loaded
            if old and old[1] != vid and old[1] in VOICES and VOICES[old[1]][0] == VOICES[vid][0]:
                # 28/12 (un testeur : « Paul -> George, il prend la voix féminine ») : la voix demandée n'a pas pu être
                # téléchargée. Avant, Apex faisait comme si elle était chargée et parlait avec une autre voix. On garde
                # la voix actuelle, et on le dit.
                CHOICE[VOICES[vid][0]] = old[1]
                self.say(
                    i18n.L(
                        f"Je n'ai pas pu télécharger la voix {shown}. Je garde la voix actuelle.",
                        f"I couldn't download the {shown} voice. I'm keeping the current one.",
                    ),
                    urgent=True,
                )
            else:
                self.loaded = (voice_lang(), vid)  # tout premier lancement : on n'insiste pas
            return
        finally:
            self.downloading = None
        if threading.current_thread() is not threading.main_thread() and (self._piper or getattr(self, "_pocket", None)):
            self.say(L_ready(shown), urgent=True)  # elle se présente dès qu'elle est prête

    # ------------------------------------------------------------ API
    def choose(self, vid: str) -> bool:
        """Change de voix (pour sa langue). Elle est chargée (et téléchargée si besoin) avant la prochaine annonce."""
        if vid not in VOICES:
            return False
        CHOICE[VOICES[vid][0]] = vid
        return True

    def flush(self) -> None:
        """Vide la file d'attente (changement de langue)."""
        try:
            while True:
                self._q.get_nowait()
        except queue.Empty:
            pass

    hold = 0.0  # ≠ 0 : le pilote parle ou Apex analyse sa phrase (heure du début) — pas de nouvelle voix

    def set_hold(self, on: bool) -> None:
        import time as _t

        self.hold = _t.monotonic() if on else 0.0

    def hush(self) -> None:
        """Le pilote reprend la parole : on coupe la phrase en cours et on oublie celles en attente."""
        import time as _t

        if self._busy == "info" or not self._q.empty():
            self.cut_at = _t.monotonic()  # le pilote a appuyé pour la faire taire (pas forcément pour parler)
        self.flush()
        self._hush.set()

    def _play_now(self, wav: bytes) -> None:
        try:
            import numpy as np

            with wave.open(io.BytesIO(wav)) as w:
                rate = w.getframerate() or 22050
                x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype("float32") / 32768.0
            with self._now_lock:  # deux « à gauche » de suite : l'un après l'autre, pas l'un sur l'autre
                play_stream(x, rate, output_index(self.out_name), stop=self._hush.is_set, latency="low")
        except Exception as e:
            print(f"  [radio direct] {e!r}")

    def spot_beep(self, side: str) -> None:
        """Spotter en bips (17/12) : deux bips dans l'oreille gauche (voiture à gauche), droite, les deux (des deux
        côtés), un bip grave et doux dans les deux oreilles quand c'est libre. Joué à part, sans couper la voix."""
        if not self.enabled:
            return
        import threading

        threading.Thread(target=self._beep, args=(side,), daemon=True).start()

    def brake_beep(self) -> None:
        """Essais : bip au point de freinage de ton meilleur tour (reflap.RefLap._brake_cue)."""
        self.spot_beep("brake")

    def _beep(self, side: str) -> None:
        try:
            import numpy as np

            sr = 44100
            data = beep_pcm(side, sr, min(1.0, 0.35 * self.volume))
            play_stream(np.ascontiguousarray(data), sr, output_index(self.out_name), latency="low")
        except Exception as e:
            print(f"  [bip spotter] {e!r}")

    def say(self, text: str, urgent: bool = False, spot: bool = False) -> None:
        """spot=True : message du spotter (« à gauche »), passe devant tout et est jeté s'il arrive trop tard."""
        if not self.enabled or (self.quiet and not urgent and not spot):
            return
        self._n += 1
        if not spot:
            self.last_text = text  # pour « répète » (touche Stream Deck)
        import time as _t

        if spot and text.strip(" .!").lower() not in ("dégagé", "clear", "c'est libre", "temiz"):
            self.spot_calls = getattr(self, "spot_calls", 0) + 1  # mode découverte : le spotter a parlé
        libre = text.strip(" .!").lower() in ("dégagé", "clear", "c'est libre", "temiz")
        wav = self._ready(text, spot, urgent) if (spot or urgent) and not libre else None
        if wav is not None and self._has_engine():
            # 28/12 (joueurs : spotter et drapeaux en retard) : déjà prête, elle part tout de suite dans un flux à elle,
            # au lieu d'attendre que la voix finisse de calculer la phrase en cours (plus lent depuis le cœur unique)
            print(f"  [radio] {text}")
            evenements.noter("radio", texte=text, urgent=True if urgent and not spot else None, spot=True if spot else None)
            if self._busy == "info":
                self._cut.set()
            threading.Thread(target=self._play_now, args=(wav,), daemon=True).start()
            return
        self._q.put((-1 if spot else 0 if urgent else 1, self._n, text, _t.monotonic(), spot, False))
        if spot and self._busy == "info" and not libre:
            self._cut.set()  # (« Dégagé » ne coupe personne : il attend la fin de la phrase)      # « à gauche ! » ne doit pas attendre la fin d'une phrase d'info

    # ------------------------------------------------------------ rendu
    def _render_piper(self, text: str, piper=None, speaker=None, rate: float = 1.0) -> bytes:
        from piper import SynthesisConfig

        piper = piper or self._piper
        speaker = getattr(self, "speaker", SPEAKER) if speaker is None else speaker
        cfg = SynthesisConfig(speaker_id=speaker, length_scale=SPEED / rate)
        pcm = bytearray()
        rate = 22050
        text = re.sub(r"(?<=\w)#\s*|#(?=\s)", " ", text)  # pseudos du type « Yin# Long » : ne pas lire « dièse »
        if voice_lang() == "fr":
            text = speakable_fr(text)
        if voice_lang() == "tr":
            # moins d'aléa sur la durée des sons : sinon la voix turque étire des voyelles au hasard (« haaadi »)
            cfg = SynthesisConfig(speaker_id=cfg.speaker_id, length_scale=cfg.length_scale, noise_scale=0.5, noise_w_scale=0.35)
            tr_stress(piper)
        for chunk in piper.synthesize(text, syn_config=cfg):
            pcm += chunk.audio_int16_bytes
            rate = chunk.sample_rate
        data = _radio(bytes(pcm), rate, self.volume) if RADIO_EFFECT else _quieter(bytes(pcm), self.volume)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(data)
        return buf.getvalue()

    def _online_pcm(self, vid: str, text: str, timeout: float = 8.0) -> tuple[bytes, int]:
        """Texte -> PCM 16 bits mono avec la voix Microsoft de vid (mis en cache)."""
        key = (vid, text)
        if key in self._cache:
            return self._cache[key]
        import asyncio
        import edge_tts

        name, rate, pitch = ONLINE[vid]

        async def fetch() -> bytes:
            buf = bytearray()
            async for ch in edge_tts.Communicate(text, name, rate=rate, pitch=pitch).stream():
                if ch["type"] == "audio":
                    buf += ch["data"]
            return bytes(buf)

        mp3 = asyncio.run(asyncio.wait_for(fetch(), timeout))
        if not mp3:
            raise ConnectionError("pas d'audio")
        import av

        rs = av.AudioResampler(format="s16", layout="mono", rate=24000)
        with av.open(io.BytesIO(mp3)) as c:
            pcm = b"".join(bytes(f.planes[0])[: f.samples * 2] for fr in c.decode(audio=0) for f in rs.resample(fr))
        out = (pcm, 24000)
        if len(self._cache) > 300:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = out
        return out

    def _quiet_fetch(self, vid: str, text: str, timeout: float = 20.0) -> bool:
        try:
            self._online_pcm(vid, text, timeout)
            return True
        except Exception as e:
            print(f"  Voix en ligne : {text!r} pas reçu ({e!r})")
            return False

    def _prewarm(self, vid: str) -> None:
        import time as _t

        for msg in PREWARM_TR:
            for attempt in range(3):  # le 1er contact avec le service peut être lent
                if current_id() != vid or self._quiet_fetch(vid, spoken(msg, exclaim=True)):
                    break
                _t.sleep(5)

    def _render_online(self, vid: str, text: str, spot: bool) -> bytes | None:
        """None : pas de voix en ligne (hors connexion, trop lente, phrase du spotter pas encore prête,
        ou un « à gauche » qui doit passer d'abord : la phrase sera redite, prête cette fois)."""
        import time as _t

        t = spoken(text, exclaim=True)
        if (vid, t) not in self._cache:
            if spot or _t.monotonic() < self._offline_until:
                if spot:  # pas d'attente pour le spotter : Piper maintenant, la voix en ligne la prochaine fois
                    threading.Thread(target=self._quiet_fetch, args=(vid, t), daemon=True).start()
                return None
            res: dict = {}

            def fetch() -> None:
                try:
                    self._online_pcm(vid, t, 30.0)  # finit en arrière-plan : servira la prochaine fois
                except Exception as e:
                    res["err"] = e

            th = threading.Thread(target=fetch, daemon=True)
            th.start()
            start = _t.monotonic()
            # le service répond en ~2 à 4 s, parfois bien plus : on n'attend pas plus de 5 s
            while th.is_alive() and _t.monotonic() - start < 5.0 and not self._cut.is_set() and not self._hush.is_set():
                th.join(0.1)
            if "err" in res:
                self._offline_until = _t.monotonic() + 60
                print(f"  Voix en ligne injoignable ({res['err']!r}) : voix hors ligne pendant une minute.")
                return None
            if (vid, t) not in self._cache:
                if not self._cut.is_set() and not self._hush.is_set():
                    print("  Voix en ligne trop lente (> 5 s) : voix hors ligne pour ce message.")
                return None
        pcm, rate = self._cache[(vid, t)]
        data = _radio(pcm, rate, self.volume) if RADIO_EFFECT else pcm
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(data)
        return buf.getvalue()

    def _render_kokoro(self, text: str, rate: float = 1.0) -> bytes:
        text = re.sub(r"(?<=\w)#\s*|#(?=\s)", " ", text)
        pcm = self._kokoro.synth(text, self.speaker, speed=1.05 * rate)
        data = _radio(pcm, KOKORO_RATE, self.volume) if RADIO_EFFECT else _quieter(pcm, self.volume)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(KOKORO_RATE)
            w.writeframes(data)
        return buf.getvalue()

    def _render_pocket(self, text: str, rate: float = 1.0) -> bytes:
        text = re.sub(r"(?<=\w)#\s*|#(?=\s)", " ", text)
        if voice_lang() == "fr":
            import pocket

            text = pocket.words_fr(speakable_fr(text))
        pcm = self._pocket.synth(text, rate=rate).tobytes()
        data = _radio(pcm, POCKET_RATE, self.volume) if RADIO_EFFECT else _louder(pcm, self.volume)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(POCKET_RATE)
            w.writeframes(data)
        return buf.getvalue()

    def _wav(self, text: str, spot: bool, urgent: bool = False) -> bytes:
        rate = debit(text, spot, urgent)
        key = (self.loaded, self.volume, RADIO_EFFECT, rate, text)
        if (spot or urgent) and key in self._spot_cache:
            return self._spot_cache[key]
        kind = VOICES.get(self.loaded[1], ("",) * 3)[2] if self.loaded else ""
        vid = self.loaded[1] if self.loaded else None  # la voix chargée (en ligne : Ceren, Kaan)
        wav = self._render_online(vid, text, spot) if vid in ONLINE else None
        if wav:
            pass  # voix en ligne (Microsoft) : rien à calculer ici
        # 23/12 au soir (Laurent) : le spotter parle avec la voix choisie pour l'ingé (avant, Siwis à part avec Estelle / Paul)
        elif kind == POCKET and getattr(self, "_pocket", None):
            if voice_lang() == "fr":  # 23/12 : avant spoken(), qui change « ! » en « . » et « P8 » en « P 8 » (les phrases
                import pocket  # rallongées du 21/12 avec « ! » ou une position ne servaient donc jamais)

                text = pocket.smooth_fr(text)
            wav = self._render_pocket(spoken(text, exclaim=EXCLAIM), rate)
        elif kind == KOKORO and getattr(self, "_kokoro", None):
            wav = self._render_kokoro(spoken(text), rate)
        else:
            wav = self._render_piper(spoken(text), rate=rate)
        if spot or (urgent and (text in WARM_URGENT or text in self._warm_urgent)):
            wav = trim_wav(wav)
            self._spot_cache[key] = wav
        return wav

    def _ready(self, text: str, spot: bool, urgent: bool) -> bytes | None:
        """La phrase est déjà prête (spotter, drapeaux) : elle peut partir tout de suite, sans attendre la voix."""
        key = (self.loaded, self.volume, RADIO_EFFECT, debit(text, spot, urgent), text)
        return self._spot_cache.get(key)

    def _has_engine(self) -> bool:
        """Une voix est chargée : Piper, Kokoro ou Pocket. 22/12 : avec Estelle choisie au démarrage, Piper n'était
        jamais chargé et aucune phrase ne sortait, jusqu'à ce qu'on passe une fois par Siwis."""
        return any(getattr(self, a, None) is not None for a in ("_piper", "_kokoro", "_pocket"))

    def _warm(self) -> None:
        """Prépare à l'avance les phrases du spotter : elles partent sans délai de calcul."""
        if self._piper is None and getattr(self, "_kokoro", None) is None and getattr(self, "_pocket", None) is None:
            return
        L = i18n.L  # même texte que les annonces (alerts.py, strategy.py) : aussi traduit dans les autres langues
        spot = [
            L("À gauche !", "Car left!"),
            L("À droite !", "Car right!"),
            L("Des deux côtés !", "Three wide!"),
            L("C'est libre !", "Clear."),
            L("Deux à gauche !", "Two cars left!"),
            L("Deux à droite !", "Two cars right!"),
        ]
        flags = [L(f, e) for f, e in zip(WARM_URGENT[:5], WARM_URGENT[5:])]  # 28/12 : drapeaux prêts à l'avance
        self._warm_urgent = set(flags)
        vid = self.loaded[1] if self.loaded else None
        if vid in ONLINE:
            # voix en ligne : on les reçoit d'abord (sinon la version hors ligne resterait en cache) ; au 1er échec,
            # hors ligne pour ces phrases-là, puis le reste des phrases courantes arrive en arrière-plan
            import time as _t

            for t in spot + flags:
                if _t.monotonic() < self._offline_until:
                    break
                if not self._quiet_fetch(vid, spoken(t, exclaim=True), 8.0):
                    self._offline_until = _t.monotonic() + 60
            threading.Thread(target=self._prewarm, args=(vid,), daemon=True).start()
        for t in spot:
            try:
                self._wav(t, True)
            except Exception:
                pass
        for t in flags:
            try:
                self._wav(t, False, urgent=True)
            except Exception:
                pass

    def _play(self, wav: bytes) -> bool:
        """Renvoie False si la phrase a été coupée par une annonce du spotter."""
        self._hush.clear()
        dev = output_index(self.out_name)
        if dev is not None:
            r = self._play_device(wav, dev)
            if r is not None:
                return r
        if sys.platform == "win32":
            import time as _t
            import winsound

            # lecture asynchrone depuis un fichier pour pouvoir couper la phrase si le pilote appuie sur le bouton
            self._slot ^= 1
            f = LOCAL / f"_voix_{self._slot}.wav"
            try:
                f.write_bytes(wav)
                with wave.open(io.BytesIO(wav)) as w:
                    dur = w.getnframes() / float(w.getframerate() or 22050)
                winsound.PlaySound(str(f), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                winsound.PlaySound(wav, winsound.SND_MEMORY)  # repli : lecture bloquante comme avant
                return
            end = _t.monotonic() + dur + 0.05
            while _t.monotonic() < end:
                if self._hush.wait(0.02):
                    winsound.PlaySound(None, 0)
                    print("  [radio] coupée par le pilote")
                    break
                if self._cut.is_set():
                    winsound.PlaySound(None, 0)
                    return False
        else:  # tests hors Windows : on enregistre le fichier
            (LOCAL / "derniere_annonce.wav").write_bytes(wav)
        return True

    def _play_device(self, wav: bytes, dev: int):
        """Lecture sur une sortie précise (casque…). Renvoie None si ça échoue : on repasse par la sortie par défaut."""
        try:
            import numpy as np

            with wave.open(io.BytesIO(wav)) as w:
                rate = w.getframerate() or 22050
                x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype("float32") / 32768.0
            # 23/12 : « elle s'arrête, elle reprend » quand le PC est chargé (jeu + reconnaissance) : la voix a plus de
            # marge de lecture ; le spotter, lui, garde la lecture la plus rapide
            lat = "low" if getattr(self, "_busy", None) == "spot" else "high"
            play_stream(x, rate, dev, stop=lambda: self._hush.is_set() or self._cut.is_set(), latency=lat)
            if self._hush.is_set():
                print("  [radio] coupée par le pilote")
                return True
            if self._cut.is_set():
                return False
            return True
        except Exception as e:
            print(f"  [voix] sortie choisie impossible ({e!r}) : sortie par défaut de Windows")
            return None

    def _speak_windows(self, text: str) -> None:
        safe = text.replace("'", "''")
        ps = (
            "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$v=$s.GetInstalledVoices()|?{{$_.VoiceInfo.Culture.Name -like '{voice_lang()}*'}}|select -First 1; "
            "if($v){$s.SelectVoice($v.VoiceInfo.Name)}; $s.Rate=1; "
            f"$s.Speak('{safe}')"
        )
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode:
            print(f"  Erreur voix Windows : {r.stderr.strip()[:300]}")

    # Phrases liées à l'instant (« 4 secondes derrière », « voiture arrêtée »…) : sans intérêt si elles arrivent en retard.
    _INSTANT = re.compile(
        r"secondes? derri|seconds? behind|arrive derri|coming up behind|prendre un tour|to lap you|"
        r"voiture arrêtée|car stopped|drapeau jaune|yellow flag|plus lentes? devant|slower .* ahead|"
        r"collé|right behind|dans les roues|on your tail|attaque|défends|defend|"
        # turc (traductions/tr.json) : mêmes phrases, dites dans la langue de la radio
        r"saniye geride|turlamak|arkadan .{0,40}geliyor|duran araç|sarı bayrak|daha yavaş|yavaş .{0,30} var|dibinde|"
        r"hemen (önünde|arkanda)|burun buruna|saldır|savun",
        re.I,
    )

    def _max_age(self, text: str, prio: int, again: bool) -> float:
        """Combien de secondes une phrase peut attendre son tour avant de ne plus avoir de sens."""
        if self._INSTANT.search(text):
            return 8.0
        if again:
            return 15.0  # phrase coupée par le spotter : on la redit seulement si c'est encore frais
        return 45.0 if prio <= 0 else 25.0  # urgent / réponse à ta question : plus de patience

    def _worker(self) -> None:
        lower_this_thread()
        self._load()
        self._warm()
        while True:
            prio, _, text, t0, spot, again = self._q.get()
            import time as _t

            if self.hold and not spot and _t.monotonic() - self.hold < 40:
                # le pilote parle / Apex comprend sa phrase : on ne prépare pas de voix pendant ce temps (le processeur
                # va à la reconnaissance). Le spotter, lui, passe toujours. Les phrases trop vieilles seront jetées après.
                self._q.put((prio, _, text, t0, spot, again))
                _t.sleep(0.15)
                continue
            if self.loaded != (voice_lang(), current_id()):  # langue ou voix changée : on charge l'autre voix
                self._load()
                self._warm()
            if spot and _t.monotonic() - t0 > 1.2:
                continue  # info du spotter périmée : on ne la dit pas
            age = _t.monotonic() - t0
            if not spot and age > self._max_age(text, prio, again):
                print(f"  [radio] (trop tard, pas dite après {age:.0f} s) {text}")
                continue  # elle a trop attendu derrière d'autres phrases : elle ne veut plus rien dire
            if age > 4 and not spot:
                print(f"  [radio] (a attendu {age:.0f} s)")
            if not self.enabled and text != getattr(self, "farewell", None):
                continue  # radio coupée : seul « Radio coupée » passe encore
            self.farewell = None if text == getattr(self, "farewell", None) else getattr(self, "farewell", None)
            print(f"  [radio] {text}")
            if not again:
                evenements.noter("radio", texte=text, urgent=True if prio <= 0 and not spot else None, spot=True if spot else None)
            try:
                if self._has_engine():
                    self._cut.clear()
                    self._busy = "spot" if spot else "info"
                    wav = self._wav(text, spot, urgent=prio <= 0)
                    heard = 0.0  # part de la phrase déjà entendue quand le spotter coupe
                    if not spot and self._cut.is_set():
                        done = False  # un « à gauche » est arrivé pendant le calcul : il passe d'abord
                    else:
                        t_play = _t.monotonic()
                        done = self._play(wav)
                        if not done:
                            try:
                                with wave.open(io.BytesIO(wav)) as w:
                                    heard = (_t.monotonic() - t_play) / max(0.1, w.getnframes() / float(w.getframerate() or 22050))
                            except Exception:
                                heard = 0.0
                    self._busy = None
                    # coupée par le spotter : on la redit une fois (pas en boucle), seulement si elle venait à peine de commencer (moins de 15 %)
                    # (08/12 et 11/12 : « 3 places de plus, tu es P35 » redit en entier juste après : ça sonnait comme un doublon)
                    # (sinon on réentend toute la phrase qu'on venait d'écouter)
                    if not done and not again and heard < 0.15:
                        self._n += 1
                        self._q.put((min(prio, 0), self._n, text, t0, False, True))  # garde son heure d'origine
                elif self.engine == "Windows":
                    self._speak_windows(spoken(text))
            except Exception as e:
                import traceback

                traceback.print_exc()
                print(f"  Erreur voix : {e!r}")
