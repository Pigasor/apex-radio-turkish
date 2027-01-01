"""
Mode commandes instantané : un petit moteur de reconnaissance (Vosk) qui ne cherche QUE les questions habituelles
(« essence », « état des pneus », « prépare l'arrêt au stand »…). Il répond en ~0,1 s même quand le jeu occupe le
processeur, là où la grande reconnaissance (Whisper) peut mettre plusieurs secondes.

Si la phrase entendue est exactement une des commandes connues, avec une bonne confiance, on la prend.
Sinon (phrase libre, chiffres, doute) : on laisse Whisper faire, comme avant. Rien n'est envoyé sur internet :
le modèle (~40 Mo) est téléchargé une fois, puis tout tourne sur le PC.
"""

from __future__ import annotations

import json
import threading
import zipfile

from pathlib import Path

from paths import LOCAL

HERE = Path(__file__).resolve().parent

MODELS = {
    "fr": ("vosk-model-small-fr-0.22", "https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip"),
    "en": ("vosk-model-small-en-us-0.15", "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"),
    # version turque : modèle Apache 2.0
    "tr": ("vosk-model-small-tr-0.3", "https://alphacephei.com/vosk/models/vosk-model-small-tr-0.3.zip"),
}

# Les questions qu'on pose le plus souvent, telles que questions.answer les comprend.
PHRASES = {
    "fr": [
        "essence",
        "combien d'essence",
        "il me reste combien d'essence",
        "est-ce que j'ai assez d'essence pour finir",
        "est-ce que j'ai assez d'essence",
        "assez d'essence",
        "état des pneus",
        "comment sont mes pneus",
        "les pneus",
        "pneus",
        "usure des pneus",
        "les écarts",
        "écart",
        "écart devant",
        "écart derrière",
        "position",
        "ma position",
        "est-ce que j'ai des dégâts",
        "dégâts",
        "les dégâts",
        "à quel tour je m'arrête au stand",
        "quand est-ce que je rentre",
        "quand est-ce que je rentre au stand",
        "prépare l'arrêt au stand",
        "prépare l'essence",
        "prépare le plein",
        "on ne répare pas",
        "on répare pas",
        "pas de réparation",
        "donne-moi la vmax",
        "la vmax",
        "ma vitesse max",
        "est-ce que j'ai perdu de la vitesse",
        "on répare tout",
        "on garde les pneus",
        "on change pas les pneus",
        "on ne change pas les pneus",
        "change pas les pneus",
        "la météo",
        "météo",
        "il va pleuvoir",
        "tu m'entends",
        "répète",
        "le point",
        "fais-moi le point",
        "les secteurs",
        "dans quel secteur je perds du temps",
        "mes freins",
        "les freins",
        "mon meilleur tour",
        "mes temps",
        "combien de tours",
        "il reste combien de tours",
        "qui est devant",
        "qui est derrière",
        # 23/12 : les phrases du tuto (Laurent : grosses chutes d'images/s dès qu'il parlait). Comprises ici en ~0,1 s,
        # elles ne passent plus par la grande reconnaissance (Whisper), qui occupe le processeur plusieurs secondes.
        "radio check",
        "quelle météo",
        "silence",
        "reparle",
        "quelle position",
        "mon dernier tour",
        "où je perds du temps",
        "température des freins",
        "je perds l'avant",
        "je perds l'arrière",
        "l'écart devant",
        "l'écart derrière",
        "est-ce qu'il va pleuvoir",
        "état de la voiture",
        "prépare-moi l'arrêt",
        "change seulement les deux avant",
        "change seulement les deux arrière",
        "change les deux pneus avant",
        "change les quatre pneus",
        "garde les pneus",
        "mets les pneus pluie",
        "répare la carrosserie",
        "pas d'essence au prochain arrêt",
        "qu'est-ce que tu changerais au setup",
        "la voiture est stable",
        "quand s'arrête la voiture devant",
        "quand s'arrête la voiture derrière",
        "la stratégie des rivaux",
        "où je ressors si je rentre maintenant",
        "garde ce moment",
        "note ce pilote dangereux",
        "note ce pilote propre",
        "pilote dangereux",
        "pilote propre",
        "note le pilote devant dangereux",
        "note le pilote derrière dangereux",
        "oublie ce pilote",
        # 28/12 : « enregistre le setup » (au garage, comme le bouton Créer de l'atelier)
        "enregistre le setup",
        "enregistre mon setup",
        "sauvegarde le setup",
        "crée le setup",
        # 29/12 (joueur : -100 images/s sur ces deux questions, faites par la grande reconnaissance)
        "température des pneus",
        "températures des pneus",
        "la température des pneus",
        "quelle température pour les pneus",
        # 29/12 (même joueur : encore 70 images/s sur « température des pneus », pas sur « pneus ») : plus de tournures
        "température pneus",
        "températures pneus",
        "température de mes pneus",
        "les températures des pneus",
        "quelle est la température des pneus",
        "c'est quoi la température des pneus",
        "température des gommes",
        "meilleur tour",
        "mon meilleur chrono",
        "meilleur chrono",
        "mon record",
        # 29/12 (Laurent) : l'heure, sans réveiller la grande reconnaissance
        "quelle heure est il",
        "il est quelle heure",
        "quelle heure",
    ],
    "en": [
        "fuel",
        "how much fuel",
        "how much fuel do i have",
        "do i have enough fuel to finish",
        "tyres",
        "tires",
        "how are my tyres",
        "how are my tires",
        "tyre wear",
        "tire wear",
        "gaps",
        "gap",
        "gap ahead",
        "gap behind",
        "position",
        "my position",
        "any damage",
        "damage",
        "do i have damage",
        "when do i pit",
        "which lap do i pit",
        "prepare the pit stop",
        "box this lap",
        "no repairs",
        "top speed",
        "what's my top speed",
        "am i losing speed",
        "when will the car ahead pit",
        "when will the car behind pit",
        "where do i rejoin if i pit now",
        "clip that",
        "mark this driver as dangerous",
        "mark this driver as clean",
        "dangerous driver",
        "clean driver",
        "forget this driver",
        "repair everything",
        "keep the tyres",
        "keep the tires",
        "no tyre change",
        "no tire change",
        "weather",
        "is it going to rain",
        "radio check",
        "can you hear me",
        "repeat",
        "say again",
        "update",
        "sectors",
        "where am i losing time",
        "brakes",
        "my brakes",
        "best lap",
        "lap times",
        "who is ahead",
        "who is behind",
        # 23/12 : les phrases du tuto (voir plus haut)
        "what's the weather",
        "quiet",
        "talk again",
        "what position",
        "my last lap",
        "brake temperature",
        "i'm losing the front",
        "i'm losing the rear",
        "give me an update",
        "car damage",
        "change only the two fronts",
        "fit the wet tyres",
        "fit the wet tires",
        "fix the bodywork",
        "no fuel at the next stop",
        "what would you change on the setup",
        "save the setup",
        "save my setup",
        "tyre temperatures",
        "tire temperatures",
        "my best lap",
        "what's my best lap",
        "what time is it",
    ],
    # version turque : phrases courtes, comprises ensuite par i18n.understand (traductions/tr.json) ; seulement des mots
    # du modèle vosk turc (pas « pite », « turum », « lastiklerim »… : ils n'y sont pas)
    "tr": [
        "yakıt",
        "ne kadar yakıt",
        "ne kadar yakıt kaldı",
        "yakıt yeter mi",
        "bitirmeye yakıt yeter mi",
        "lastikler",
        "lastikler nasıl",
        "lastik durumu",
        "lastik aşınması",
        "lastik sıcaklığı",
        "farklar",
        "öndeki fark",
        "arkadaki fark",
        "sıram kaç",
        "pozisyon",
        "hasar var mı",
        "aracın durumu",
        "ne zaman box",
        "onarım yok",
        "her şeyi onar",
        "son hız",
        "lastikleri koruyoruz",
        "hava durumu",
        "hava nasıl",
        "yağmur yağacak mı",
        "beni duyuyor musun",
        "telsiz kontrolü",
        "tekrarla",
        "durumu özetle",
        "nerede zaman kaybediyorum",
        "sektörler",
        "frenler nasıl",
        "fren sıcaklığı",
        "en iyi tur",
        "son tur",
        "kaç tur kaldı",
        "önde kim var",
        "arkada kim var",
        "sessiz ol",
        "tekrar konuş",
        "önü kaybediyorum",
        "arka kaçıyor",
        "sadece iki önü değiştir",
        "dört lastiği değiştir",
        "yağmur lastiği tak",
        "yakıt yok",
        "rakiplerin stratejisi",
        "bu anı sakla",
        "bu pilotu unut",
        "saat kaç",
        "trafik var mı",
        "sırada kim var",
    ],
}

# commandes du tuto (decouverte.py), comprises aussi en un instant
TUTO = {
    "fr": [
        "étape suivante",
        "lance le tuto",
        "arrête le tuto",
        "reprends le tuto",
        "recommence le tuto",
        "qu'est-ce que tu sais faire",
        # phrases proposées par le tuto (23/12 au soir)
        "fais-moi le briefing",
        "annule le changement de pneus",
    ],
    "en": [
        "next step",
        "start the tutorial",
        "stop the tutorial",
        "resume the tutorial",
        "restart the tutorial",
        "what can you do",
        "give me the briefing",
        "cancel the tyre change",
    ],
    "tr": [
        "sonraki adım",
        "eğitimi başlat",
        "eğitimi durdur",
        "eğitimi baştan başlat",
        "neler yapabilirsin",
        "lastik değişimini iptal et",
    ],
}

MIN_CONF = 0.92  # confiance mini de chaque mot
# 29/12 : sur une phrase de 3 mots ou plus, un seul mot un peu moins sûr (« des ») renvoyait tout à la grande
# reconnaissance (perte d'images/s). La grammaire ne connaît que nos phrases : on accepte si la phrase entière est sûre
# en moyenne, sans mot vraiment douteux.
MIN_CONF_LONG = (0.88, 0.6)  # (moyenne, mini d'un mot) pour 3 mots et plus


def sure_enough(confs: list) -> bool:
    """La phrase reconnue est-elle assez sûre pour répondre tout de suite ?"""
    if not confs:
        return False
    if len(confs) >= 3:
        return sum(confs) / len(confs) >= MIN_CONF_LONG[0] and min(confs) >= MIN_CONF_LONG[1]
    return min(confs) >= MIN_CONF


# 26/12 (journal d'un joueur, 1.5.8 Store) : « Windows fatal exception: access violation » dans vosk AcceptWaveform,
# Apex fermé net en pleine séance. Un plantage du moteur natif ne se rattrape pas en Python : on pose un témoin avant
# chaque reconnaissance et on l'enlève après. S'il est encore là au lancement suivant, Apex a planté dedans :
# commandes rapides coupées pour cette version (la reconnaissance normale, Whisper, répond à tout).
CRASH_FILE = LOCAL / "commandes_rapides_plantage.txt"


def _version() -> str:
    try:
        import updates

        return updates.current()
    except Exception:
        return "?"


def crashed_before() -> bool:
    """Vrai si les commandes rapides ont fait planter Apex avec cette version."""
    try:
        return CRASH_FILE.read_text(encoding="utf-8").split()[0] == _version()
    except (OSError, IndexError):
        return False


def _model_here(d) -> bool:
    """Modèle vosk déjà décompressé : dossier am/ (fr, en) ou final.mdl à la racine (modèle turc)."""
    return (d / "am").is_dir() or (d / "final.mdl").is_file()


class Quick:
    def __init__(self) -> None:
        self.model = None
        self.lang = None
        self.grammar = ""
        self._loading = False
        self._lock = threading.Lock()  # une reconnaissance à la fois
        self.off = None  # None = pas encore vérifié ; True = coupées après un plantage

    def load(self, lang: str) -> None:
        """Charge (et télécharge la 1re fois) le petit modèle de la langue, en arrière-plan."""
        if self.off is None:
            self.off = crashed_before()
            if self.off:
                print("  Commandes rapides coupées : elles ont fait planter Apex la dernière fois (la reconnaissance normale reste active)")
        if self.off or lang not in MODELS or self._loading or (self.model is not None and self.lang == lang):
            return
        self._loading = True
        threading.Thread(target=self._load, args=(lang,), daemon=True).start()

    def _load(self, lang: str) -> None:
        try:
            try:
                from vosk import Model, SetLogLevel
            except Exception:
                return  # module absent (ancienne installation) : Whisper seul
            SetLogLevel(-1)
            name, url = MODELS[lang]
            root = LOCAL / "models" / "vosk"
            d = root / name
            if _model_here(HERE / "bundled" / "vosk" / name):  # version turque : fourni avec l'installateur
                d = HERE / "bundled" / "vosk" / name
            if not _model_here(d):
                root.mkdir(parents=True, exist_ok=True)
                print(f"  Commandes rapides : téléchargement du petit modèle ({name}, ~40 Mo, une seule fois)…")
                import urllib.request

                tmp = root / (name + ".zip.part")
                req = urllib.request.Request(url, headers={"User-Agent": "ApexRadio"})
                import net

                with net.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                    while True:
                        b = r.read(1 << 16)
                        if not b:
                            break
                        f.write(b)
                with zipfile.ZipFile(tmp) as z:
                    z.extractall(root)
                tmp.unlink(missing_ok=True)
            self.model = Model(str(d))
            words = set(open(d / "graph" / "words.txt", encoding="utf-8").read().split()) if (d / "graph" / "words.txt").exists() else None
            phrases = [p for p in PHRASES[lang] + TUTO.get(lang, []) if words is None or all(w in words for w in p.split())]
            self.grammar = json.dumps(phrases + ["[unk]"], ensure_ascii=False)
            self.phrases = set(phrases)
            self.lang = lang
            print(f"  Commandes rapides : prêtes ({len(phrases)} questions connues)")
        except Exception as e:
            print(f"  Commandes rapides indisponibles ({e!r}) : la reconnaissance normale reste active")
            self.model = None
        finally:
            self._loading = False

    def recognize(self, audio, lang: str) -> str | None:
        """La commande reconnue, ou None si ce n'est pas clairement une des questions connues."""
        if self.off or self.model is None or self.lang != lang:
            return None
        try:
            import numpy as np
            from vosk import KaldiRecognizer

            a = np.nan_to_num(np.asarray(audio, dtype="float32").ravel())
            if not 1600 <= a.size <= 16000 * 30:
                return None  # moins de 0,1 s ou plus de 30 s : pas une commande rapide
            pcm = (np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()
            with self._lock:
                try:
                    CRASH_FILE.write_text(_version() + "\n", encoding="utf-8")
                except OSError:
                    pass
                try:
                    r = KaldiRecognizer(self.model, 16000, self.grammar)
                    r.SetWords(True)
                    r.AcceptWaveform(pcm)
                    res = json.loads(r.FinalResult())
                finally:  # une erreur Python passe ici ; un plantage natif, non : le témoin reste
                    CRASH_FILE.unlink(missing_ok=True)
            text = (res.get("text") or "").strip()
            words = res.get("result") or []
            if not text or "[unk]" in text or text not in self.phrases or not words:
                return None
            if not sure_enough([w.get("conf", 0) for w in words]):
                return None
            return text
        except Exception:
            return None


QUICK = Quick()
