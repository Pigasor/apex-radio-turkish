"""
Bouton radio + micro + reconnaissance vocale (étape 3).

- Bouton : n'importe quel bouton du volant / de la box (Raw Input partagé, `joyin.py` : le jeu garde
  le retour de force ; SDL/pygame seulement hors Windows), ou une touche du clavier. Fonctionne même quand le jeu est au premier plan.
- Micro : micro par défaut de Windows, enregistré tant que le bouton est appuyé.
- Reconnaissance : Whisper (faster-whisper, modèle "small", français, sur le processeur).
  Le modèle (~480 Mo) est téléchargé une seule fois au premier lancement.
"""

from __future__ import annotations

import re
import json
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).parent
from paths import DATA, LOCAL  # noqa: E402

CONFIG = DATA / "config.json"
WHISPER_MODEL = "small"
WHISPER_FILES = ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")  # model.bin en dernier : sa présence = modèle complet
RATE = 16000
import i18n
from i18n import L


class GameFirst:
    """Pendant la grande reconnaissance (Whisper : plusieurs secondes sur 4 cœurs), Apex passe en priorité
    « inférieure à la normale » : le jeu garde le processeur et ses images par seconde (23/12, Laurent : grosses
    chutes d'images/s dès qu'il parlait). La priorité normale revient juste après. Windows seulement."""

    BELOW_NORMAL, NORMAL = 0x00004000, 0x00000020
    # 29/12 (journal d'un joueur LMU : 50 s, puis 125 s pour comprendre une phrase) : avec le jeu à fond, la
    # priorité basse affamait la reconnaissance. Au-delà de quelques secondes, la priorité normale revient.
    PATIENCE = 4.0

    def __enter__(self):
        self.h = self.old = None
        self._done = threading.Event()
        if sys.platform == "win32":
            try:
                import ctypes

                k = ctypes.windll.kernel32
                self.h = k.GetCurrentProcess()
                self.old = k.GetPriorityClass(self.h)
                k.SetPriorityClass(self.h, self.BELOW_NORMAL)
                threading.Thread(target=self._watch, daemon=True).start()
            except Exception:
                self.h = None
        return self

    def _watch(self) -> None:
        if not self._done.wait(self.PATIENCE) and self.h is not None:
            try:
                import ctypes

                ctypes.windll.kernel32.SetPriorityClass(self.h, self.old or self.NORMAL)
                print("  (reconnaissance lente : priorité normale rendue pour finir la phrase)")
            except Exception:
                pass

    def __exit__(self, *exc) -> bool:
        self._done.set()
        if self.h is not None:
            try:
                import ctypes

                ctypes.windll.kernel32.SetPriorityClass(self.h, self.old or self.NORMAL)
            except Exception:
                pass
        return False


PROMPT_EN = (
    "Race car radio. Fuel, consumption, energy, tyres, wear, pit, box, stop, "
    "gap ahead, behind, position, weather, rain, laps left, lap time."
)
PROMPT = (
    "Radio d'ingénieur de course, Le Mans Ultimate. Questions du pilote : combien il me reste d'essence ? "
    "C'est quoi la météo ? Il va pleuvoir ? Est-ce qu'il remonte derrière ? P6 revient ? Je reprends du temps devant ? "
    "Dans quel secteur je perds du temps ? L'état de mes pneus ? Quand est-ce que je rentre au stand ? Prépare l'arrêt. "
    "Répare la carrosserie. Prépare le carburant. Écart avec P11. Pourcentage de dégâts. Temps restant en qualif. "
    "Dégâts, écart, position, classement, tours restants, chrono, meilleur tour, pénalité, setup, "
    "sous-virage, survirage, répète, silence. ELMS, WEC, LMP2, Hypercar, GT3."
)

PROMPTS = {  # autres langues : vocabulaire de course pour aider la reconnaissance
    "tr": (
        "Yarış mühendisi telsizi, Le Mans Ultimate. Pilotun soruları: Ne kadar yakıtım kaldı? Hava durumu nasıl? "
        "Yağmur yağacak mı? Arkadaki yaklaşıyor mu? P6 nerede? Nerede zaman kaybediyorum? Lastikler ne durumda? "
        "Ne zaman pite gireceğim? Pit stopu hazırla. Kaportayı tamir et. Farklar, pozisyon, kaç tur kaldı, son tur, "
        "en iyi tur, ceza, setup, önden kayma, arkadan kayma, frenler, tekrarla, sessiz ol. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
    "de": (
        "Renningenieur-Funk, Le Mans Ultimate. Fragen des Fahrers: Wie viel Sprit habe ich noch? Wie ist das Wetter? "
        "Wird es regnen? Kommt er näher? Wo ist P6? Wo verliere ich Zeit? Wie sind die Reifen? Wann komme ich in die Box? "
        "Bereite den Stopp vor. Karosserie reparieren. Abstand, Position, Runden übrig, Rundenzeit, beste Runde, Strafe, "
        "Setup, Untersteuern, Übersteuern, Bremsen, wiederhol, Ruhe. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
    "es": (
        "Radio del ingeniero de carrera, Le Mans Ultimate. Preguntas del piloto: ¿Cuánta gasolina me queda? ¿Qué tiempo hace? "
        "¿Va a llover? ¿Se acerca? ¿Dónde está P6? ¿Dónde pierdo tiempo? ¿Cómo están los neumáticos? ¿Cuándo paro en boxes? "
        "Prepara la parada. Repara la carrocería. Diferencias, posición, vueltas restantes, última vuelta, mejor vuelta, sanción, "
        "setup, subviraje, sobreviraje, frenos, repite, silencio. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
    "it": (
        "Radio dell'ingegnere di pista, Le Mans Ultimate. Domande del pilota: Quanto carburante ho? Che tempo fa? "
        "Pioverà? Si avvicina? Dove sta P6? Dove perdo tempo? Come sono le gomme? Quando rientro ai box? "
        "Prepara la sosta. Ripara la carrozzeria. Distacchi, posizione, giri rimanenti, ultimo giro, giro migliore, penalità, "
        "setup, sottosterzo, sovrasterzo, freni, ripeti, silenzio. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
    "pt": (
        "Rádio do engenheiro de corrida, Le Mans Ultimate. Perguntas do piloto: Quanto combustível eu tenho? Como está o clima? "
        "Vai chover? Ele está chegando? Onde está o P6? Onde estou perdendo tempo? Como estão os pneus? Quando eu paro nos boxes? "
        "Prepara o pit stop. Repara a carroceria. Diferenças, posição, voltas restantes, última volta, melhor volta, punição, "
        "setup, subesterço, sobre-esterço, freios, repete, silêncio. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
    "nl": (
        "Radio van de race-engineer, Le Mans Ultimate. Vragen van de rijder: Hoeveel brandstof heb ik nog? Hoe is het weer? "
        "Gaat het regenen? Komt hij dichterbij? Waar zit P6? Waar verlies ik tijd? Hoe zijn de banden? Wanneer kom ik binnen? "
        "Bereid de stop voor. Carrosserie repareren. Gaten, positie, ronden te gaan, rondetijd, beste ronde, straf, "
        "setup, onderstuur, overstuur, remmen, herhaal, stil. ELMS, WEC, LMP2, Hypercar, GT3."
    ),
}


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg: dict) -> None:
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- clavier
def _keys_down() -> set[int]:
    if sys.platform != "win32":
        return set()
    import ctypes

    gk = ctypes.windll.user32.GetAsyncKeyState
    # on ignore la souris (1-6), Windows (91, 92), Maj/Ctrl/Alt (16-18, 160-165), Échap (27)
    ignore = {0x10, 0x11, 0x12, 0x1B, 0x5B, 0x5C, 0x5D} | set(range(0xA0, 0xA6))
    return {vk for vk in range(8, 255) if vk not in ignore and gk(vk) & 0x8000}


KEY_NAMES = {0x20: "Espace", 0x0D: "Entrée", 0x10: "Maj", 0x11: "Ctrl", 0x12: "Alt", 0x14: "Verr. Maj"}


def key_name(vk: int) -> str:
    if vk in KEY_NAMES:
        return KEY_NAMES[vk]
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if 0x30 <= vk <= 0x5A:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return f"Pavé {vk - 0x60}"
    return f"Touche {vk}"


SHORTCUTS = ("spotter", "radio", "quiet", "overlays")  # raccourcis : spotter, radio, mode silence, cacher les overlays


# Phrases que Whisper « entend » dans un silence ou un bruit (apprises sur des sous-titres de vidéos) :
# « Sous-titres réalisés par la communauté d'Amara.org » arrivait en question au lieu d'un « je n'ai rien entendu ».
HALLU = re.compile(
    r"amara\.org|sous-titr|sous titr|merci d'avoir regard|abonnez-vous|subtitles by|thanks for watching|"
    r"untertitel|sottotitoli|ondertitel|legendas pela",
    re.I,
)


class Radio:
    """Gère le bouton, l'écoute et la transcription. Appelle on_question(texte),
    et on_shortcut(nom) quand un raccourci (spotter, radio, silence) est pressé."""

    def __init__(self, on_question, on_shortcut=None) -> None:
        self.on_question = on_question
        self.on_shortcut = on_shortcut
        self.learn_target = "ptt"  # ce qu'on est en train d'apprendre : le bouton radio ou un raccourci
        self._short_down: dict = {}
        self.cfg = load_config()
        if "coach_race" not in self.cfg:  # nouvel install : coach seulement en essais / qualif ; anciens joueurs : inchangé
            self.cfg["coach_race"] = bool(self.cfg.get("last_car"))  # a déjà roulé avec Apex = ancien joueur
        self.state = "démarrage"  # démarrage / prêt / écoute / réflexion / erreur / apprentissage
        self.detail = ""
        self.last_heard = ""
        self.learning = False
        self._pg = None
        self._joys = {}
        self._whisper = None
        self._rec = None
        self._frames: list = []
        self._learn_reset = False
        self.level = 0.0
        threading.Thread(target=self._run, daemon=True).start()
        threading.Thread(target=self._load_whisper, daemon=True).start()

    # ------------------------------------------------------------- infos UI
    @staticmethod
    def label(b) -> str:
        if not b:
            return L("aucun", "none")
        if b["type"] == "key":
            return L(f"clavier · {key_name(b['vk'])}", f"keyboard · {key_name(b['vk'])}")
        return L(f"{b['name']} · bouton {b['button'] + 1}", f"{b['name']} · button {b['button'] + 1}")

    def info(self) -> dict:
        b = self.cfg.get("ptt")
        if b and b.get("type") == "key" and b.get("vk") in (0x5B, 0x5C):
            self.cfg.pop("ptt")
            save_config(self.cfg)
            b = None
        label = self.label(b)
        sc = self.cfg.get("shortcuts") or {}
        return {
            "state": self.state,
            "detail": self.detail,
            "button": label,
            "level": self.level,
            "shortcuts": {k: (self.label(sc.get(k)) if sc.get(k) else None) for k in SHORTCUTS},
            "learn_target": self.learn_target if self.learning else None,
            "mic": self.cfg.get("mic"),
            "heard": self.last_heard,
            "learning": self.learning,
            "whisper": self._whisper is not None,
        }

    def mics(self) -> list[dict]:
        """Micros disponibles (API MME de Windows : la plus compatible)."""
        try:
            import sounddevice as sd

            default_in = sd.default.device[0]
            out = []
            for i, d in enumerate(sd.query_devices()):
                if d["max_input_channels"] > 0 and d["hostapi"] == 0:
                    out.append({"index": i, "name": d["name"], "default": i == default_in})
            return out
        except Exception as e:
            return [{"index": None, "name": f"Erreur : {e!r}", "default": True}]

    def set_mic(self, index) -> None:
        self.cfg["mic"] = index
        try:
            import sounddevice as sd

            self.cfg["mic_name"] = sd.query_devices(index)["name"] if index is not None else None
        except Exception:
            self.cfg["mic_name"] = None
        save_config(self.cfg)
        print(f"  Micro choisi : {index}")

    def start_learning(self, target: str = "ptt") -> None:
        self.learn_target = target if target in SHORTCUTS else "ptt"
        self._learn_reset = True
        self.learning = True
        self.state = "apprentissage"

    def clear_shortcut(self, target: str) -> None:
        sc = self.cfg.setdefault("shortcuts", {})
        if target in sc:
            sc.pop(target)
            save_config(self.cfg)

    # ------------------------------------------------------------- whisper
    def _load_whisper(self) -> None:
        try:
            from quickcmd import QUICK

            QUICK.load(i18n.LANG)  # le petit moteur des commandes rapides se prépare en même temps
        except Exception:
            pass
        try:
            # 23/12 : pas d'attente active des cœurs entre deux calculs (ils restaient à 100 % pour rien, le jeu perdait
            # des images par seconde) ; à poser avant que la reconnaissance ne charge sa bibliothèque de calcul
            os.environ.setdefault("KMP_BLOCKTIME", "0")
            os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")
            from faster_whisper import WhisperModel

            # 23/12 : un seul réglage (Laurent : « moins de complications »). Le mode « précis » (medium) mettait
            # 2 à 3 fois plus de temps et de processeur : en course, des phrases comprises en 15 à 20 s.
            model = WHISPER_MODEL
            self.asr_loading = True
            print("  Reconnaissance vocale : chargement (la 1re fois télécharge ~480 Mo)…")
            root = LOCAL / "models" / "whisper"
            try:
                # modèle fourni par l'installateur, déjà téléchargé, ou téléchargé ici avec la progression visible
                w = WhisperModel(
                    str(self._whisper_files(model)), device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 4)
                )
                self.detail = ""
            except Exception as first:
                # téléchargement coupé ou fichier abîmé (souvent : connexion coupée, antivirus, disque plein) :
                # on efface le dossier du modèle et on retélécharge une fois, au lieu de rester sans micro
                print(f"  Reconnaissance vocale : modèle abîmé ({first!r}), je le retélécharge…")
                import shutil

                for d in root.glob(f"models--Systran--faster-whisper-{model}*"):
                    shutil.rmtree(d, ignore_errors=True)
                # 2e essai : fichiers « normaux » dans un dossier simple (pas le cache Hugging Face avec ses liens,
                # qui casse sur certains PC Windows), puis on vérifie que model.bin est bien là
                from faster_whisper.utils import download_model

                plain = root / f"faster-whisper-{model}"
                mb = plain / "model.bin"
                if not (mb.exists() and mb.stat().st_size > 50_000_000):
                    shutil.rmtree(plain, ignore_errors=True)
                    download_model(model, output_dir=str(plain))
                if not (mb.exists() and mb.stat().st_size > 50_000_000):
                    raise RuntimeError(
                        L(
                            f"le fichier model.bin n'arrive pas dans {plain}. Souvent l'antivirus le bloque ou le met en "
                            "quarantaine : autorise ce dossier dans l'antivirus, vérifie la place sur le disque, puis relance Apex.",
                            f"model.bin never arrives in {plain}. Often the antivirus blocks or quarantines it: allow this "
                            "folder in your antivirus, check disk space, then restart Apex.",
                        )
                    )
                w = WhisperModel(str(plain), device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 4))
            self._whisper = w
            self.asr_model = model
            print("  Reconnaissance vocale : prête")
        except Exception as e:
            import traceback

            traceback.print_exc()
            self.detail = L(f"Reconnaissance vocale indisponible : {e!r}", f"Speech recognition unavailable: {e!r}")
            print("  " + self.detail)
        finally:
            self.asr_loading = False

    def _whisper_files(self, model: str) -> Path:
        """Dossier du modèle Whisper. Téléchargé une seule fois, fichier par fichier, avec la progression
        affichée (console + tableau de bord) : sinon le téléchargement a l'air bloqué. Reprise si le serveur se fige."""
        root = LOCAL / "models" / "whisper"
        plain = root / f"faster-whisper-{model}"
        # déjà là : fourni avec l'installateur, dossier simple, version turque 1.2.9, ou cache Hugging Face
        for d in [
            HERE / "bundled" / "whisper" / model,
            plain,
            root / model,
            *root.glob(f"models--Systran--faster-whisper-{model}/snapshots/*"),
        ]:
            if all((d / f).exists() for f in WHISPER_FILES) and (d / "model.bin").stat().st_size > 50_000_000:
                return d
        import urllib.request

        plain.mkdir(parents=True, exist_ok=True)
        base = f"https://huggingface.co/Systran/faster-whisper-{model}/resolve/main/"
        size = "1,5 Go" if model == "medium" else "480 Mo"
        for f in WHISPER_FILES:
            out = plain / f
            if out.exists():
                continue
            part = out.with_name(f + ".part")
            for attempt in range(30):
                done = part.stat().st_size if part.exists() else 0
                req = urllib.request.Request(base + f, headers={"Range": f"bytes={done}-"} if done else {})
                try:
                    with urllib.request.urlopen(req, timeout=30) as r, open(part, "ab" if r.status == 206 else "wb") as fh:
                        if r.status != 206:
                            done = 0
                        total, shown = done + int(r.headers.get("Content-Length") or 0), -1
                        while chunk := r.read(1 << 16):
                            fh.write(chunk)
                            done += len(chunk)
                            pct = done * 100 // total if total > 1_000_000 else -1
                            if pct >= 0 and pct != shown:
                                shown = pct
                                self.detail = L(
                                    f"Téléchargement de la reconnaissance vocale : {pct} % (~{size}, une seule fois)",
                                    f"Downloading speech recognition: {pct} % (~{size}, only once)",
                                )
                                print("\r  " + self.detail, end="", flush=True)
                    if total and done < total:
                        raise ConnectionError(f"{done}/{total}")
                    break
                except Exception as e:
                    if attempt == 29:
                        raise
                    print(f"\n  {f} : {e!r}, nouvel essai…")
                    time.sleep(min(30, 2 + attempt * 2))
            part.replace(out)
        print()
        return plain

    def _check_clip(self, audio) -> None:
        """Micro qui sature (son écrêté à 100 %) : la reconnaissance se trompe beaucoup plus. On prévient, une fois."""
        try:
            import numpy as np

            sat = float((np.abs(audio) > 0.985).mean()) if len(audio) else 0.0
        except Exception:
            return
        if sat > 0.003:
            self.clips_sat = getattr(self, "clips_sat", 0) + 1
            print(f"  Micro saturé : {sat * 100:.1f} % du son écrêté")
            if self.clips_sat == 2 and getattr(self, "on_warn", None):  # 2 fois : ce n'est pas un hasard
                self.on_warn(
                    L(
                        "Ton micro sature, je te comprends moins bien. Baisse son volume dans Windows, Paramètres, Son, Entrée.",
                        "Your mic is clipping, I understand you less well. Lower its volume in Windows, Settings, Sound, Input.",
                    )
                )

    def transcribe(self, audio) -> str:
        try:
            from quickcmd import QUICK

            QUICK.load(i18n.LANG)  # 1re fois : charge le petit modèle en arrière-plan
            q = QUICK.recognize(audio, i18n.LANG)
            if q:
                print("  (commande rapide reconnue)")
                self._keep_clip(audio, q)
                return q  # une question connue, comprise en ~0,1 s
        except Exception:
            pass
        try:
            import numpy as np

            self._check_clip(audio)
            # (essayé le 30/11 sur 30 vraies questions : couper les silences et beam 1 ne gagnent que 3 à 5 % de temps
            #  mais font plus d'erreurs — « P1 » compris « PA ». Le temps perdu en course vient du processeur partagé.)
            peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
            if 0.005 < peak < 0.5:
                audio = (audio * (0.7 / peak)).astype(audio.dtype)  # micro trop bas : on remonte le volume
        except Exception:
            pass
        with GameFirst():  # le jeu passe avant la reconnaissance (23/12 : chutes d'images/s dès qu'on parlait)
            segs, _ = self._whisper.transcribe(
                audio,
                language=i18n.LANG,
                beam_size=3,
                initial_prompt=PROMPTS.get(i18n.LANG) or (PROMPT_EN if i18n.en() else PROMPT),
                condition_on_previous_text=False,
                vad_filter=False,
            )
            text = " ".join(s.text.strip() for s in segs).strip()
        self._keep_clip(audio, text)
        if HALLU.search(text):
            print(f"  (phrase inventée par la reconnaissance sur un bruit, ignorée : {text})")
            return ""
        return text

    def _keep_clip(self, audio, text: str) -> None:
        """Garde les 30 dernières questions (son + texte compris) sur le PC, dans %LOCALAPPDATA%\\Apex Radio\\questions,
        pour améliorer la compréhension. Rien n'est envoyé nulle part."""
        try:
            import numpy as np, wave

            d = LOCAL / "questions"
            d.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
            with wave.open(str(d / f"{stamp}.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(pcm)
            (d / f"{stamp}.txt").write_text(text, encoding="utf-8")
            files = sorted(d.glob("*.wav"))
            for f in files[:-30]:
                f.unlink(missing_ok=True)
                f.with_suffix(".txt").unlink(missing_ok=True)
        except Exception:
            pass

    # ------------------------------------------------------------- micro
    def _start_rec(self) -> None:
        import sounddevice as sd

        self._frames = []

        self._noise, self._voice_t, self._speech = None, 0.0, False

        def cb(indata, frames, t, status):
            self._frames.append(indata.copy())
            self.level = max(self.level * 0.8, float(abs(indata).max()))
            # détection de la voix (mode « appuyer une fois » : arrêt tout seul quand tu as fini de parler)
            rms = float((indata**2).mean()) ** 0.5
            if self._noise is None or rms < self._noise:
                self._noise = rms  # le bruit de fond, c'est le niveau le plus bas entendu
            elif rms < self._noise * 1.5:
                self._noise = self._noise * 0.95 + rms * 0.05
            if rms > max(0.015, (self._noise or 0) * 3):
                self._voice_t = time.time()
                self._speech = True

        dev = self.cfg.get("mic")
        self.level = 0.0
        if dev is None and (sd.default.device[0] is None or sd.default.device[0] < 0):
            # Windows n'a pas de micro « par défaut » (ex. casque Xbox) : on prend le premier micro trouvé
            mics = [m for m in self.mics() if m["index"] is not None]
            if not mics:
                raise RuntimeError(
                    L(
                        "Aucun micro trouvé. Branche ton micro ou ton casque, puis choisis-le dans la liste.",
                        "No microphone found. Plug in your mic or headset, then pick it in the list.",
                    )
                )
            dev = mics[0]["index"]
            print(f"  Pas de micro par défaut dans Windows : j'utilise « {mics[0]['name']} »")
        # le micro est retenu par son NOM : son numéro change quand on branche / débranche un appareil
        want = self.cfg.get("mic_name")
        if want and dev is not None:
            try:
                cur = sd.query_devices(dev)["name"] if dev < len(sd.query_devices()) else ""
            except Exception:
                cur = ""
            if cur != want:
                again = next((m["index"] for m in self.mics() if m["name"] == want), None)
                if again is not None:
                    print(f"  Micro « {want} » retrouvé (numéro {dev} -> {again})")
                    dev = again
        info = sd.query_devices(dev if dev is not None else sd.default.device[0])
        name = info["name"]
        # 2 voies si le micro en a : certains casques / micros USB mettent la voix sur la 2e (on gardait la 1re = silence)
        ch = 2 if info.get("max_input_channels", 1) >= 2 else 1
        print(f"  Écoute sur le micro : {name} ({ch} voie{'s' if ch > 1 else ''})")
        from voice import PA_LOCK

        with PA_LOCK:  # jamais en même temps qu'un son qui démarre ou s'arrête (23/12 : plantage)
            self._rec = sd.InputStream(samplerate=RATE, channels=ch, dtype="float32", callback=cb, device=dev)
            self._rec.start()

    def _stop_rec(self):
        import numpy as np

        if self._rec is None:
            return None
        from voice import PA_LOCK

        with PA_LOCK:
            try:
                self._rec.stop()
            finally:
                self._rec.close()
        self._rec = None
        if not self._frames:
            return None
        a = np.concatenate(self._frames)
        if a.shape[1] > 1:
            # on garde la voie où l'on entend quelque chose (la plus forte)
            k = int(np.argmax(np.abs(a).max(axis=0)))
            return a[:, k]
        return a[:, 0]

    def _process(self, audio) -> None:
        try:
            if audio is None or len(audio) < RATE * 0.3:
                self.state = "prêt"
                return
            peak = float(abs(audio).max())
            print(f"  Niveau micro max : {peak * 100:.1f} %  ({len(audio) / RATE:.1f} s)")
            if peak < 0.01:
                self.state = "prêt"
                self.detail = L(
                    "Le micro n'enregistre que du silence. Vérifie : 1) le bon micro dans la liste ci-dessous "
                    "(essaie les autres si besoin), 2) le bouton « mute » de ton casque, 3) Paramètres Windows > "
                    "Son > Entrée : parle, la barre doit bouger et le volume ne pas être à 0, 4) Confidentialité > "
                    "Microphone : « Autoriser les applications de bureau ».",
                    "The mic is only recording silence. Check: 1) the right mic in the list below (try the others "
                    "if needed), 2) your headset's mute button, 3) Windows Settings > Sound > Input: speak, the bar "
                    "should move and the volume mustn't be 0, 4) Privacy > Microphone: \"Let desktop apps access\".",
                )
                self.on_question("")
                return
            self.detail = ""
            if self._whisper is None:
                self.state = "prêt"
                self.detail = L("La reconnaissance vocale se charge encore…", "Speech recognition is still loading…")
                return
            self.state = "réflexion"
            t = time.time()
            text = self.transcribe(audio)
            print(f"  [toi] {text}   ({time.time() - t:.1f}s)")
            self.last_heard = text
            self.state = "prêt"
            self.on_question(text)
        except Exception as e:
            import traceback

            traceback.print_exc()
            self.state = "erreur"
            self.detail = repr(e)
        finally:
            hold = getattr(self, "on_hold", None)
            if hold:
                hold(False)  # l'ingé peut reparler (sa réponse passe en premier)

    # ------------------------------------------------------------- bouton
    def _init_pygame(self) -> bool:
        if sys.platform == "win32":
            # Surtout pas SDL sous Windows : il prend les volants en accès exclusif et le jeu perd le retour de force.
            import joyin

            ji = joyin.Reader()
            ji.ready.wait(3)
            if ji.ok:
                for _ in range(20):  # les volants déjà branchés s'annoncent juste après
                    if ji.devices:
                        break
                    time.sleep(0.1)
                n = len(ji.devices)
                print(f"  Boutons du volant : lecture partagée, {n} périphérique(s) (le jeu garde le retour de force).")
                self._ji = ji
                return True
            print("  Boutons du volant : lecture partagée impossible, ancienne méthode (SDL).")
        try:
            os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
            os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
            import pygame

            pygame.init()
            pygame.joystick.init()
            self._pg = pygame
            return True
        except Exception as e:
            print(f"  Volants non disponibles ({e!r}), clavier seulement.")
            return False

    def _refresh_joys(self) -> None:
        b = self.cfg.get("ptt") or {}
        ji = getattr(self, "_ji", None)
        if ji is not None:
            import joyin

            for guid, btn in ji.pop_edges():
                # appui même très bref sur le bouton radio (le mode « appuyer une fois » ne doit rien rater)
                if b.get("type") == "joy" and btn == b.get("button") and joyin.same_device(b.get("guid"), guid):
                    self._ptt_edge = True
            return
        pg = self._pg
        if pg is None:
            return
        for ev in pg.event.get():
            if ev.type == pg.JOYBUTTONDOWN and b.get("type") != "key":
                j = self._joys.get(getattr(ev, "instance_id", None))
                try:
                    if j is not None and j.get_guid() == b.get("guid") and ev.button == b.get("button"):
                        self._ptt_edge = True
                except Exception:
                    pass
            if ev.type == pg.JOYDEVICEADDED:
                j = pg.joystick.Joystick(ev.device_index)
                self._joys[j.get_instance_id()] = j
                print(f"  Manette détectée : {j.get_name()} ({j.get_numbuttons()} boutons)")
            elif ev.type == pg.JOYDEVICEREMOVED:
                self._joys.pop(ev.instance_id, None)

    def _joy_buttons(self) -> list[tuple]:
        ji = getattr(self, "_ji", None)
        if ji is not None:
            return ji.pressed()
        out = []
        for j in self._joys.values():
            try:
                for b in range(j.get_numbuttons()):
                    if j.get_button(b):
                        out.append((j.get_guid(), j.get_name(), b))
            except Exception:
                pass
        return out

    def _key_tapped(self) -> bool:
        """Touche clavier appuyée depuis le dernier passage (même relâchée entre-temps)."""
        b = self.cfg.get("ptt") or {}
        if b.get("type") != "key" or sys.platform != "win32" or self.cfg.get("ptt_mode") != "toggle":
            return False
        import ctypes

        return bool(ctypes.windll.user32.GetAsyncKeyState(b["vk"]) & 0x0001)

    def _ptt_pressed(self) -> bool:
        return self._pressed(self.cfg.get("ptt")) or self._ext_held()

    def _bip(self) -> None:
        """Petit bip radio quand le micro s'ouvre : le pilote sait que l'ingé l'écoute (réglable)."""
        try:
            import annonces

            if not annonces.get("bip"):
                return
            import numpy as np

            sr = 22050
            t = np.arange(int(sr * 0.07)) / sr
            tone = lambda f: 0.22 * np.sin(2 * np.pi * f * t) * np.minimum(1, np.minimum(t, t[::-1]) / 0.008)
            beep = np.concatenate([tone(1250), np.zeros(int(sr * 0.025)), tone(1650)]).astype("float32")
            from voice import output_index, play_stream

            # 23/12 : dans son propre flux et son propre fil (sd.play coupait le flux de la voix : Apex se fermait)
            dev = output_index(self.cfg.get("out_name"))  # même sortie que la voix
            threading.Thread(target=self._bip_play, args=(play_stream, beep, sr, dev), daemon=True).start()
        except Exception as e:
            print(f"  [bip] {e!r}")

    @staticmethod
    def _bip_play(play, beep, sr, dev) -> None:
        try:
            play(beep, sr, dev, latency="low")
        except Exception as e:
            print(f"  [bip] {e!r}")

    def ext_ptt(self, down: bool) -> None:
        """Bouton radio externe (touche Stream Deck) : appui / relâchement envoyés par l'API."""
        if down:
            self._ext_t = time.time()
            self._ptt_edge = True
        self._ext_down = down

    def _ext_held(self) -> bool:
        # sécurité : si le relâchement n'arrive jamais (plugin fermé), on relâche au bout de 30 s
        if getattr(self, "_ext_down", False) and time.time() - getattr(self, "_ext_t", 0) > 30:
            self._ext_down = False
        return getattr(self, "_ext_down", False)

    def _pressed(self, b) -> bool:
        if not b:
            return False
        if b["type"] == "key":
            if sys.platform != "win32":
                return False
            import ctypes

            return bool(ctypes.windll.user32.GetAsyncKeyState(b["vk"]) & 0x8000)
        # Certains volants (ex. Fanatec) apparaissent deux fois dans Windows avec le même identifiant,
        # et un seul des deux envoie les boutons : on regarde donc tous les périphériques qui correspondent.
        ji = getattr(self, "_ji", None)
        if ji is not None:
            return ji.is_pressed(b.get("guid"), b["button"])
        for j in self._joys.values():
            try:
                if j.get_guid() == b["guid"] and b["button"] < j.get_numbuttons() and j.get_button(b["button"]):
                    return True
            except Exception:
                pass
        return False

    def _learn(self, held_keys: set[int], held_btns: set[tuple]) -> tuple[set, set]:
        keys = _keys_down()
        btns = set(self._joy_buttons())
        new_btn = btns - held_btns
        new_key = keys - held_keys
        if new_btn:
            guid, name, b = sorted(new_btn)[0]
            binding = {"type": "joy", "guid": guid, "name": name, "button": b}
        elif new_key:
            binding = {"type": "key", "vk": sorted(new_key)[0]}
        else:
            return keys, btns
        if self.learn_target in SHORTCUTS:
            if binding == self.cfg.get("ptt"):
                self.detail = L(
                    "Ce bouton sert déjà à la radio : choisis-en un autre.", "That button is already your radio button: pick another one."
                )
            else:
                sc = self.cfg.setdefault("shortcuts", {})
                for k in SHORTCUTS:  # un bouton = une seule action
                    if sc.get(k) == binding:
                        sc.pop(k)
                sc[self.learn_target] = binding
                self._short_down[self.learn_target] = True  # ne pas déclencher l'action au moment où on l'apprend
                print(f"  Raccourci {self.learn_target} enregistré : {self.label(binding)}")
        else:
            self.cfg["ptt"] = binding
            for k, v in list((self.cfg.get("shortcuts") or {}).items()):
                if v == binding:
                    self.cfg["shortcuts"].pop(k)
            print(f"  Bouton radio enregistré : {self.label(binding)}")
        save_config(self.cfg)
        self.learning = False
        self.learn_target = "ptt"
        self.state = "prêt"
        return keys, btns

    def _check_shortcuts(self) -> None:
        sc = self.cfg.get("shortcuts") or {}
        for name in SHORTCUTS:
            now = self._pressed(sc.get(name)) if sc.get(name) else False
            if now and not self._short_down.get(name) and self.on_shortcut:
                try:
                    self.on_shortcut(name)
                except Exception:
                    import traceback

                    traceback.print_exc()
            self._short_down[name] = now

    def _run(self) -> None:
        self._init_pygame()
        self.state = "prêt"
        pressed = False
        held_keys, held_btns = _keys_down(), set()
        while True:
            try:
                self._refresh_joys()
                if self.learning and self._learn_reset:
                    held_keys, held_btns = _keys_down(), set(self._joy_buttons())
                    self._learn_reset = False
                elif self.learning:
                    held_keys, held_btns = self._learn(held_keys, held_btns)
                    time.sleep(0.02)
                    continue
                self._check_shortcuts()
                now = self._ptt_pressed()
                toggle = self.cfg.get("ptt_mode") == "toggle"
                ev_edge = getattr(self, "_ptt_edge", False)
                if toggle and (now != pressed or ev_edge):
                    # journal de diagnostic : chaque changement du bouton radio
                    print(f"  [bouton radio] {'appuyé' if now else 'relâché'}{' (événement)' if ev_edge else ''} · état {self.state}")
                edge = (now and not pressed) or ev_edge or self._key_tapped()
                self._ptt_edge = False
                if toggle:
                    # appuyer une fois = parler, réappuyer = couper (et coupure de sécurité au bout de 20 s).
                    # Les 0,4 premières secondes sont ignorées : un rebond du bouton ne coupe pas tout de suite.
                    age = time.time() - getattr(self, "_rec_t0", 0)
                    quiet = time.time() - getattr(self, "_voice_t", 0)
                    done_talking = getattr(self, "_speech", False) and age > 1.0 and quiet > 1.3  # tu as fini ta phrase
                    nothing = not getattr(self, "_speech", False) and age > 8  # rien dit en 8 s
                    if self.state == "écoute" and ((edge and age > 0.4) or age > 20 or done_talking or nothing):
                        why = (
                            " (fin de ta phrase)"
                            if done_talking and not edge
                            else " (rien entendu)"
                            if nothing and not edge
                            else " (20 s, coupure de sécurité)"
                            if not edge
                            else ""
                        )
                        print("  Bouton radio : fin d'écoute" + why)
                        audio = self._stop_rec()
                        threading.Thread(target=self._process, args=(audio,), daemon=True).start()
                        pressed = now
                        time.sleep(0.02)
                        continue
                    if self.state == "écoute":
                        pressed = now
                        time.sleep(0.02)
                        continue
                if (edge if toggle else (now and not pressed)) and self.state in ("prêt", "erreur"):
                    try:
                        hush = getattr(self, "on_press", None)
                        if hush:
                            hush()  # l'ingé se tait quand le pilote prend la parole
                        hold = getattr(self, "on_hold", None)
                        if hold:
                            hold(True)  # et ne prépare plus de phrase tant qu'il écoute / comprend
                        self._start_rec()
                        self._rec_t0 = time.time()
                        self._bip()
                        if toggle:
                            print("  Bouton radio : début d'écoute (parle, j'arrête toute seule à la fin de ta phrase)")
                        self.state = "écoute"
                        self.detail = ""
                    except Exception as e:
                        self.state = "erreur"
                        if isinstance(e, RuntimeError):
                            self.detail = str(e)
                        else:
                            self.detail = L(
                                f"Micro indisponible : {e!r}. Choisis ton micro dans la liste ci-dessous, et vérifie "
                                "Paramètres Windows > Son > Entrée (micro par défaut) et Confidentialité > Microphone.",
                                f"Microphone unavailable: {e!r}. Pick your mic in the list below, and check "
                                "Windows Settings > Sound > Input (default mic) and Privacy > Microphone.",
                            )
                        print("  " + self.detail)
                elif not toggle and not now and pressed and self.state == "écoute":
                    audio = self._stop_rec()
                    threading.Thread(target=self._process, args=(audio,), daemon=True).start()
                pressed = now
            except Exception as e:
                import traceback

                traceback.print_exc()
                self.detail = repr(e)
            time.sleep(0.02)
