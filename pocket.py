"""
Voix Pocket TTS (Kyutai) pour Apex Radio, sans PyTorch : onnxruntime + numpy.

Modèle français 6 couches de Kyutai (CC BY 4.0, https://huggingface.co/kyutai/pocket-tts), converti en ONNX pour
Apex Radio (outils/pocket_export.py). Voix : Estelle (enregistrement CC0) et Paul (VCTK, CC BY 4.0), états de voix
préparés par Kyutai (kyutai/pocket-tts-without-voice-cloning).

Dossier du modèle (téléchargé une fois) :
  flow_main.onnx, flow_net.onnx, mimi_decoder.onnx  le transformeur, le réseau de flot, le décodeur audio
  text_embed.npy, tokenizer.json                     les mots -> nombres
  voix/<nom>.npz                                     l'état de chaque voix (cache K/V après l'écoute de sa voix)

Fonctionnement (comme pocket_tts) : le texte est découpé en phrases, chaque phrase est « lue » par le transformeur
après la voix, puis il produit 12,5 trames de son par seconde jusqu'à la fin de phrase ; le décodeur Mimi en fait du
son à 24 kHz.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

SAMPLE_RATE = 24000
FRAME_RATE = 12.5
LATENT = 32
TEMP = 0.3
EOS_LOGIT = -4.0
MIN_FRAMES_BEFORE_EOS = 6
MAX_TOKENS = 50
# 24/12 (intonation, idée de Laurent du 17/12 : débit selon l'urgence, pauses) : un petit silence entre deux phrases
# (avant, elles s'enchaînaient sans respirer) et un débit un peu plus rapide pour le spotter et les messages urgents.
PAUSE = 0.2  # secondes entre deux phrases
REPLACE = {
    '"': "",
    "“": "",
    "”": "",
    "„": "",
    "«": "",
    "»": "",
    "’": "'",
    "‘": "'",
    ":": ",",
    "(": "",
    ")": "",
    "[": "",
    "]": "",
    "–": ",",
}
_TERMINAL = ".!?…"
_WEAK = ",;:-–—"
_CLOSERS = "\"'”’)]»"


def prepare(text: str) -> tuple[str, int]:
    """Texte prêt pour le modèle (comme pocket_tts.prepare_text_prompt) et trames à garder après la fin."""
    text = " ".join(text.strip().translate(str.maketrans(REPLACE)).split())
    text = re.sub(r"([.!?…])\s*[,;:]", r"\1", text)
    if not text:
        raise ValueError("texte vide")
    text = text.replace(";", ",")
    after = 3 if len(text.split()) <= 4 else 1
    if not text[0].isupper():
        text = text[0].upper() + text[1:]
    core = text.rstrip(_CLOSERS + " ")
    closers = text[len(core) :].strip()
    if core and core[-1] not in _TERMINAL:
        text = (core.rstrip(_WEAK + " ") + "." + closers) if core[-1] in _WEAK else text + "."
    return text, after


# ------------------------------------------------------------ chiffres et sigles en toutes lettres
# 21/12 (Laurent, 1er essai en jeu : « des moments on ne comprend pas ») : le modèle 6 couches lit mal les chiffres
# (« 39 % » -> « par le 300 », « 94 % » -> « Annette Boudourg ») et les sigles (« WEC » -> « Mudd »). On les écrit
# en lettres avant de les lui donner.
_UNITS = "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split()
_TENS = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _under100(n: int) -> str:
    if n <= 16:
        return _UNITS[n]
    if n < 20:
        return "dix-" + _UNITS[n - 10]
    t, u = divmod(n, 10)
    if t in (7, 9):  # soixante-dix, quatre-vingt-dix
        base = "soixante" if t == 7 else "quatre-vingt"
        rest = n - (60 if t == 7 else 80)
        return base + ("-et-" if rest == 11 and t == 7 else "-") + _under100(rest)
    if t == 8:
        return "quatre-vingts" if u == 0 else "quatre-vingt-" + _UNITS[u]
    if u == 0:
        return _TENS[t]
    return _TENS[t] + ("-et-" if u == 1 else "-") + _UNITS[u]


def number_fr(n: int) -> str:
    """Entier en toutes lettres (jusqu'au million), orthographe de 1990 (avec des traits d'union)."""
    if n < 0:
        return "moins " + number_fr(-n)
    if n < 100:
        return _under100(n)
    if n < 1000:
        c, r = divmod(n, 100)
        head = "cent" if c == 1 else _UNITS[c] + "-cent" + ("s" if r == 0 else "")
        return head + ("-" + _under100(r) if r else "")
    if n < 1_000_000:
        k, r = divmod(n, 1000)
        head = "mille" if k == 1 else number_fr(k).removesuffix("s") + "-mille"
        return head + ("-" + number_fr(r) if r else "")
    return str(n)


_LETTERS = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "a bé cé dé eu èf gé ache i ji ka èl èm èn o pé ku èr èss té u vé double-vé ixe i-grec zède".split(),
    )
)
_SIGLES = {"WEC": "ouèc", "LMP": "èl èm pé", "IMSA": "imsa", "FIA": "èf i a", "GT": "gé té", "TC": "té cé", "ABS": "a bé èss"}


# 21/12 : les phrases très courtes, en style télégraphique, sont souvent mâchées par le modèle (« Radio active » compris
# « Rage au acteur », « Contact, dégâts légers » -> « Contact Big Elegy »). Un peu plus longues et naturelles, elles
# passent (mesuré avec une reconnaissance vocale et l'effet radio : 67-100 % d'erreurs -> 0-22 %). Pour Pocket seulement.
_SMOOTH = [
    [r"radio active\.", "la radio est active."],
    [r"radio coupée\.", "je coupe la radio."],
    [r"reçu fort et clair\.", "je te reçois fort et clair."],
    [r"sortie des stands dégagée\.", "la sortie des stands est dégagée."],
    [r"contact, dégâts légers\.", "petit contact, quelques dégâts légers."],
    [r"contact, pas de dégâts\.", "petit contact, mais pas de dégâts."],
    [r"pas compris, répète \?", "je n'ai pas compris, tu peux répéter ?"],
    [r"box, box !", "box, box, tu rentres !"],
    [r"tu es en ([^.,!?]{1,12})\.", r"tu roules en \1 aujourd'hui."],
    # 23/12 : les phrases en style télégraphique deviennent des phrases complètes (Estelle et Paul : 30-45 % de mots
    # mal compris -> 0-20 %, mesuré sans effet radio)
    [r"attention, pneus froids et freins froids\.", "attention, les pneus et les freins sont froids."],
    [r"attention, pneus froids\.", "attention, les pneus sont froids."],
    [r"attention, freins froids\.", "attention, les freins sont froids."],
    [r"freine plus tôt les premiers virages\.", "freine plus tôt dans les premiers virages."],
    [r"tour invalidé(?=[ ,.])", "ton tour est invalidé"],
    [r"stand réglé :", "le stand est réglé :"],
    [r"setup (\w+) mis à jour", r"le setup \1 est mis à jour"],
    [r"stands ouverts\.", "les stands sont ouverts."],
    [r"stands fermés pour l'instant\.", "les stands sont fermés pour l'instant."],
    [r"limiteur !", "mets le limiteur !"],
    [r"limiteur, tu vas prendre", "mets le limiteur, tu vas prendre"],
    [r"reste dehors\.", "tu restes en piste."],
    # spotter (sa voix est celle de l'ingé depuis le 23/12) : « À droite » était compris « À d'où ? » 5 fois sur 6 avec
    # Paul ; « À ta droite » 6 fois sur 6 (Estelle : 5/6 les deux). « C'est libre ! » seul passe mieux que rallongé.
    [r"à gauche !", "à ta gauche !"],
    [r"à droite !", "à ta droite !"],
    [r"deux à gauche !", "deux sur ta gauche !"],
    [r"deux à droite !", "deux sur ta droite !"],
]
_ANYWHERE = [(re.compile(r", je réévalue\."), ", je regarde ce que ça donne.")]
_PLACE = re.compile(r"\b(gagne|perd) une place, P(\d+)\.")
# « P8 » se lit « pé huit », souvent mal prononcé : « tu es huitième », « en tête » pour P1 (premier ou première ?)
_POS = re.compile(r"\b([Tt]u es|est maintenant|[Ii]l est) P(\d+)( dans [ts]a catégorie)?\b")
_POS_CLASS = re.compile(r", P(\d+) dans sa catégorie")
_LAPPER = re.compile(r"(?:(?<=^)|(?<=[.!?] ))P(\d+) (?:([^,.!?]+?) )?arrive pour te prendre un tour")
_PODIUM = re.compile(r"(?:(?<=^)|(?<=[.!?] ))P([23]), tu es sur le podium")


def ordinal_fr(n: int) -> str:
    """3 -> « troisième », 1 -> « premier »."""
    if n == 1:
        return "premier"
    w = number_fr(n)
    w = w[:-1] if w.endswith("e") else w
    w = w.removesuffix("cinq") + "cinqu" if w.endswith("cinq") else w
    w = w.removesuffix("neuf") + "neuv" if w.endswith("neuf") else w
    return w + "ième"


def smooth_fr(text: str) -> str:
    """Phrases courtes réécrites pour la voix Pocket, au début du texte ou après « Laurent, », « Pour info. »…"""
    for pat, rep in _SMOOTH:

        def sub(m: re.Match, rep=rep) -> str:
            out = rep(m) if callable(rep) else m.expand(rep)
            return out[0].upper() + out[1:] if m.group(0)[0].isupper() else out

        text = re.sub(r"(?:(?<=^)|(?<=[.!?,] ))" + "(?i:" + pat[0] + ")" + pat[1:], sub, text)
    text = _PLACE.sub(lambda m: f"{m.group(1)} une place, il est {_rank(int(m.group(2)))}.", text)

    def pos(m: re.Match) -> str:
        n, cls = int(m.group(2)), m.group(3) or ""
        if n == 1:
            return f"{m.group(1)} en tête" + (cls.replace(" dans", " de") if cls else "")
        return f"{m.group(1)} {ordinal_fr(n)}{cls}"

    for pat, rep in _ANYWHERE:
        text = pat.sub(rep, text)
    text = _POS.sub(pos, text)
    text = _PODIUM.sub(lambda m: ordinal_fr(int(m.group(1))).capitalize() + ", tu es sur le podium", text)
    text = _POS_CLASS.sub(
        lambda m: ", en tête de sa catégorie" if m.group(1) == "1" else f", {ordinal_fr(int(m.group(1)))} dans sa catégorie", text
    )
    return _LAPPER.sub(
        lambda m: f"Le {ordinal_fr(int(m.group(1)))}" + (f", {m.group(2)}," if m.group(2) else "") + " arrive pour te prendre un tour", text
    )


def _rank(n: int) -> str:
    return "en tête" if n == 1 else ordinal_fr(n)


def words_fr(text: str) -> str:
    """Chiffres et sigles en lettres, pour la voix Pocket (« à 39 % » -> « à trente-neuf pour cent »)."""
    # 24/12 (tuto, Laurent) : « setup » et « débrief » mal dits. Mesuré avec whisper, 3 essais par voix : « sétup » était
    # compris « CETUP » avec Estelle (0/3), « sètteupe » 3/3 avec Estelle et Paul ; « débrife » se dit comme « débrif ».
    text = re.sub(r"\bs[eé]tup(s?)\b", r"sètteupe\1", text, flags=re.I)
    text = re.sub(r"\bd[eé]brief(s?)\b", r"débrife\1", text, flags=re.I)

    def dec(m: re.Match) -> str:
        a, b = m.group(1), m.group(2)
        return number_fr(int(a)) + " virgule " + (" ".join(number_fr(int(c)) for c in b) if b.startswith("0") else number_fr(int(b)))

    text = re.sub(r"(\d+)[,.](\d+)", dec, text)
    text = re.sub(r"\b1(?= (?:tour|seconde|minute|place|position|fois|voiture|pénalité)s?\b)", "un", text)
    text = re.sub(r"\d+", lambda m: number_fr(int(m.group(0))), text)

    def sigle(m: re.Match) -> str:
        w = m.group(0)
        if w in _SIGLES:
            return _SIGLES[w]
        if len(w) >= 4 and sum(c in "AEIOUY" for c in w) >= 2:
            return w.capitalize()  # un pseudo en capitales (« PAUL ») se lit, il ne s'épelle pas
        return " ".join(_LETTERS[c] for c in w)

    text = re.sub(r"\b(?:[A-Z]{2,5}|[A-Z](?= [A-Z]\b))\b", sigle, text)  # sigles en capitales, lettres seules épelées
    text = re.sub(r"\b([A-Z])\b(?!['’])", lambda m: _LETTERS[m.group(1)], text)  # « P 3 », pas « L'arrière »
    return text


def _bounds(tokens: list[int], marks: set[int]) -> list[int]:
    out, prev = [0], False
    for i, t in enumerate(tokens):
        if t in marks:
            prev = True
        else:
            if prev:
                out.append(i)
            prev = False
    out.append(len(tokens))
    return out


class PocketVoice:
    """Une voix Pocket chargée : `pcm = PocketVoice(dossier, "estelle").synth("Box box !")` -> int16 mono 24 kHz."""

    def __init__(self, folder: str | Path, voice: str, threads: int = 2, sess_options=None) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        folder = Path(folder)
        if sess_options is None:
            sess_options = ort.SessionOptions()
            sess_options.intra_op_num_threads = threads
            sess_options.inter_op_num_threads = 1
        prov = ["CPUExecutionProvider"]

        def load(name: str):
            q = folder / name.replace(".onnx", "_int8.onnx")
            return ort.InferenceSession(str(q if q.exists() else folder / name), sess_options=sess_options, providers=prov)

        self.main = load("flow_main.onnx")
        self.flow = load("flow_net.onnx")
        self.mimi = load("mimi_decoder.onnx")
        self.embed = np.load(folder / "text_embed.npy").astype(np.float32)
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.folder = folder
        self.set_voice(voice)
        self.ends = set(self.tok.encode(".!...?").ids[1:])
        self.commas = set(self.tok.encode(",;:").ids[1:])
        self.rng = np.random.default_rng()

    def set_voice(self, voice: str) -> None:
        """Change de voix (même modèle) : seul l'état de la voix est rechargé."""
        st = np.load(self.folder / "voix" / f"{voice}.npz")
        self.layers = len([k for k in st.files if k.startswith("k")])
        self.voice_kv = [st[f"{kk}{i}"].astype(np.float32) for i in range(self.layers) for kk in ("k", "v")]

    # ------------------------------------------------------------ texte
    def chunks(self, text: str) -> list[str]:
        """Découpe en morceaux de 50 jetons au plus, sur les fins de phrase (comme pocket_tts)."""
        text, _ = prepare(text)
        ids = self.tok.encode(text.strip()).ids
        segs = []
        b = _bounds(ids, self.ends)
        for i in range(len(b) - 1):
            n, s = b[i + 1] - b[i], self.tok.decode(ids[b[i] : b[i + 1]])
            if n > MAX_TOKENS:
                sub = self.tok.encode(s.strip()).ids
                sb = _bounds(sub, self.commas)
                if len(sb) > 2:
                    segs += [(sb[j + 1] - sb[j], self.tok.decode(sub[sb[j] : sb[j + 1]])) for j in range(len(sb) - 1)]
                    continue
            segs.append((n, s))
        out, cur, cn = [], "", 0
        for n, s in segs:
            if not cur:
                cur, cn = s, n
            elif cn + n > MAX_TOKENS:
                out.append(cur.strip())
                cur, cn = s, n
            else:
                cur, cn = cur + " " + s, cn + n
        if cur:
            out.append(cur.strip())
        return out

    # ------------------------------------------------------------ génération
    def _run_main(self, seq: np.ndarray, text_emb: np.ndarray, kv: list[np.ndarray]):
        feed = {"sequence": seq, "text_embeddings": text_emb}
        for i in range(self.layers):
            feed[f"k{i}"], feed[f"v{i}"] = kv[2 * i], kv[2 * i + 1]
        out = self.main.run(None, feed)
        return out[0], out[1], out[2:]

    def latents(self, chunk: str, after: int) -> np.ndarray:
        ids = np.array(self.tok.encode(chunk).ids, dtype=np.int64)
        kv = list(self.voice_kv)
        empty_seq = np.zeros((1, 0, LATENT), np.float32)
        _, _, kv = self._run_main(empty_seq, self.embed[ids][None], kv)  # le modèle « lit » la phrase
        empty_text = np.zeros((1, 0, self.embed.shape[1]), np.float32)
        seq = np.full((1, 1, LATENT), np.nan, np.float32)  # NaN = début de la parole
        max_len = int(np.ceil((len(ids) / 3.0 + 2.0) * FRAME_RATE))
        s0, t1 = np.zeros((1, 1), np.float32), np.ones((1, 1), np.float32)
        out, eos_at = [], None
        for step in range(max_len):
            hidden, eos, kv = self._run_main(seq, empty_text, kv)
            if eos[0, 0] > EOS_LOGIT and eos_at is None and step >= MIN_FRAMES_BEFORE_EOS:
                eos_at = step
            if eos_at is not None and step >= eos_at + after:
                break
            noise = self.rng.normal(0.0, TEMP**0.5, (1, LATENT)).astype(np.float32)
            x = noise + self.flow.run(None, {"c": hidden, "s": s0, "t": t1, "x": noise})[0]
            seq = x.reshape(1, 1, LATENT)
            out.append(seq)
        return np.concatenate(out, axis=1) if out else np.zeros((1, 0, LATENT), np.float32)

    def synth(self, text: str, rate: float = 1.0, pause: float = PAUSE) -> np.ndarray:
        """Texte -> son int16 mono à 24 kHz. rate > 1 : débit plus rapide (même hauteur de voix) ; pause : silence
        entre deux phrases, en secondes."""
        parts = []
        for chunk in self.chunks(text):
            chunk, guess = prepare(chunk)
            lat = self.latents(chunk, guess + 2)
            if lat.shape[1] == 0:
                continue
            audio = self.mimi.run(None, {"latents": lat})[0].reshape(-1)
            n = min(len(audio), SAMPLE_RATE // 200)
            audio[:n] *= np.linspace(0, 1, n, dtype=np.float32)  # pas de clic au début (comme pocket_tts)
            if parts and pause > 0:
                parts.append(np.zeros(int(SAMPLE_RATE * pause), np.float32))
            parts.append(audio)
        if not parts:
            return np.zeros(0, np.int16)
        a = tempo(np.concatenate(parts), rate)
        return (np.clip(a, -1, 1) * 32767).astype(np.int16)


def tempo(x: np.ndarray, rate: float, win_ms: float = 30.0, tol_ms: float = 8.0) -> np.ndarray:
    """Change le débit sans changer la hauteur de la voix (WSOLA) : rate 1.1 = 10 % plus rapide.
    Trames de 30 ms recollées là où le son se ressemble le plus (± 8 ms), pour ne pas faire de « vibrato »."""
    if abs(rate - 1.0) < 1e-3:
        return x
    x = np.asarray(x, np.float32)
    n = int(SAMPLE_RATE * win_ms / 1000) // 2 * 2
    hs, tol = n // 2, int(SAMPLE_RATE * tol_ms / 1000)
    ha = hs * rate
    frames = int((len(x) - n) / ha)
    if frames < 2:
        return x
    w = np.hanning(n).astype(np.float32)
    pad = np.concatenate([np.zeros(tol, np.float32), x, np.zeros(n + 2 * tol, np.float32)])
    y = np.zeros(frames * hs + n, np.float32)
    ws = np.zeros_like(y)
    prev = tol
    y[:n] += pad[prev : prev + n] * w
    ws[:n] += w
    for k in range(1, frames):
        ref = pad[prev + hs : prev + hs + n]  # la suite naturelle de la trame précédente
        c = tol + int(round(k * ha))
        pos = c - tol + int(np.argmax(np.correlate(pad[c - tol : c + tol + n], ref, mode="valid")))
        y[k * hs : k * hs + n] += pad[pos : pos + n] * w
        ws[k * hs : k * hs + n] += w
        prev = pos
    return y / np.maximum(ws, 1e-3)


def voice_from_safetensors(path: str | Path, out: str | Path) -> None:
    """État de voix de Kyutai (.safetensors, cache [2, 1, T, H, D] + offset par couche) -> voix/<nom>.npz (outil)."""
    import json as _j
    import struct

    raw = Path(path).read_bytes()
    n = struct.unpack("<Q", raw[:8])[0]
    head = _j.loads(raw[8 : 8 + n])
    base = 8 + n
    tens = {}
    for k, meta in head.items():
        if k == "__metadata__":
            continue
        dt = {"F32": np.float32, "I64": np.int64}[meta["dtype"]]
        a, b = meta["data_offsets"]
        tens[k] = np.frombuffer(raw[base + a : base + b], dtype=dt).reshape(meta["shape"])
    layers = sorted({int(re.search(r"layers\.(\d+)\.", k).group(1)) for k in tens})
    arrs = {}
    for i in layers:
        pre = f"transformer.layers.{i}.self_attn/"
        off = int(tens[pre + "offset"].reshape(-1)[0])
        c = tens[pre + "cache"]
        arrs[f"k{i}"] = c[0, :, :off].astype(np.float16)
        arrs[f"v{i}"] = c[1, :, :off].astype(np.float16)
    np.savez_compressed(out, **arrs)


if __name__ == "__main__":  # outil : python pocket.py <dossier> <voix> "texte" sortie.wav
    import sys
    import wave

    v = PocketVoice(sys.argv[1], sys.argv[2])
    pcm = v.synth(sys.argv[3])
    with wave.open(sys.argv[4], "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())
    print(json.dumps({"secondes": round(len(pcm) / SAMPLE_RATE, 2)}))
