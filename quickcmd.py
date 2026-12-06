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

from paths import LOCAL

MODELS = {
    "fr": ("vosk-model-small-fr-0.22", "https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip"),
    "en": ("vosk-model-small-en-us-0.15", "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"),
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
        "qui est devant",
        "qui est derrière",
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
    ],
}

MIN_CONF = 0.92  # confiance mini de chaque mot


class Quick:
    def __init__(self) -> None:
        self.model = None
        self.lang = None
        self.grammar = ""
        self._loading = False

    def load(self, lang: str) -> None:
        """Charge (et télécharge la 1re fois) le petit modèle de la langue, en arrière-plan."""
        if lang not in MODELS or self._loading or (self.model is not None and self.lang == lang):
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
            if not (d / "am").is_dir():
                root.mkdir(parents=True, exist_ok=True)
                print(f"  Commandes rapides : téléchargement du petit modèle ({name}, ~40 Mo, une seule fois)…")
                import urllib.request

                tmp = root / (name + ".zip.part")
                req = urllib.request.Request(url, headers={"User-Agent": "ApexRadio"})
                with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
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
            phrases = [p for p in PHRASES[lang] if words is None or all(w in words for w in p.split())]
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
        if self.model is None or self.lang != lang:
            return None
        try:
            import numpy as np
            from vosk import KaldiRecognizer

            pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
            r = KaldiRecognizer(self.model, 16000, self.grammar)
            r.SetWords(True)
            r.AcceptWaveform(pcm)
            res = json.loads(r.FinalResult())
            text = (res.get("text") or "").strip()
            words = res.get("result") or []
            if not text or "[unk]" in text or text not in self.phrases or not words:
                return None
            if min(w.get("conf", 0) for w in words) < MIN_CONF:
                return None
            return text
        except Exception:
            return None


QUICK = Quick()
