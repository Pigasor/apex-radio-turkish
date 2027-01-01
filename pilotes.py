"""
Mémoire des pilotes (24/12/2026) : « note ce pilote dangereux » (ou « propre ») à la radio, ou dans
⚙️ Réglages → Pilotes notés. En course, l'ingé te prévient quand tu le recroises : une fois quand il arrive près de
toi, encore une fois s'il revient après s'être éloigné. Il le dit aussi quand tu demandes qui est devant ou derrière,
et au briefing d'avant-course.

Le pilote noté : « le pilote devant » / « derrière » / « P5 », sinon celui qui vient de te toucher (contact il y a
moins de 45 s), sinon la voiture la plus proche (à moins de 3 s, toutes catégories).
Fichier : Documents\\Apex Radio\\pilotes.json. Rien n'est envoyé nulle part.
"""

from __future__ import annotations

import json
import math
import re
import threading
import time
import unicodedata
from datetime import date
from pathlib import Path

from i18n import L

try:
    from paths import DATA
except Exception:  # tests hors appli
    DATA = Path(".")

NOTES = {"dangereux", "propre"}  # (un ensemble : deux textes entre parenthèses passeraient pour une paire français / anglais)
MAX = 500  # pilotes gardés : au-delà, les plus anciens partent


def cle(nom) -> str:
    """Nom comparable : minuscules, sans accents, espaces simples (« Jean  DUPONT » = « jean dupont »)."""
    t = unicodedata.normalize("NFD", str(nom or "")).lower()
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(t.split())


def _dit(nom) -> str:
    """Le nom tel que l'ingé le dit : le nom de famille, comme partout dans Apex (vide si illisible)."""
    try:
        from alerts import _driver

        return _driver(nom)
    except Exception:
        return ""


def _wrap(x: float) -> float:
    """Écart sur la piste en fraction de tour, ramené entre -0,5 et 0,5 (devant / derrière)."""
    return (x + 0.5) % 1.0 - 0.5


# phrases (déjà en minuscules, sans accents ni ponctuation : questions._norm)
_DANGER = (
    r"dangereu\w*|agressi\w*|kamikaze\w*|bourrin\w*|fou|folle|dingue|cingle\w*|sale|crade|pas propre|pas net|pas fiable"
    r"|a eviter|dangerous|reckless|aggressive|dirty|crazy|divebomb\w*|dive bomb\w*|wrecker"
)
_PROPRE = r"propre|reglo|fair|fair play|respectueu\w*|clean|respectful"
_QUI = r"pilote|gars|mec|type|lui|il|elle|celui|driver|guy|dude|him|he|she"
_OU = r"devant|derriere|ahead|behind|in front"
_NOTER = r"note|notes|noter|notez|retiens|retenir|marque|marquer|memorise|memoriser|enregistre|mark|remember|flag|tag"
NOTE_RX = rf"\b({_NOTER})\b.{{0,40}}\b({_DANGER}|{_PROPRE})\b"
EST_RX = rf"\b({_QUI}|(voiture|car) ({_OU}))\b.{{0,30}}\b(est|c est|is|s)\b.{{0,20}}\b({_DANGER}|{_PROPRE})\b"
COURT_RX = rf"^\s*(pilote|driver)\s+({_DANGER}|{_PROPRE})\s*$|^\s*({_DANGER}|{_PROPRE})\s+(pilote|driver)\s*$"
QUESTION_RX = (
    r"\b(est ce que|est ce qu|est il|est elle|tu crois|tu penses|j ai note|tu as note|is he|is she|is this|is that|do you think"
    r"|did i mark|have i marked|did i note|have i noted)\b"
)
AUTRE_RX = r"^\s*(non\s+)?(pas lui|pas celui la|pas celui ci|pas le bon|l autre|c est l autre|l autre pilote|not him|wrong (driver|guy)|the other (one|driver|guy))\b"
# mots des phrases de notes, jamais pris pour un nom de pilote
_PAS_UN_NOM = set(
    "note notes noter notez retiens marque marquer memorise enregistre pilote pilotes dangereux dangereuse propre "
    "agressif kamikaze bourrin voiture devant derriere celui gars type driver dangerous clean reckless aggressive mark "
    "remember this that ahead behind comme est oublie efface retire supprime enleve forget remove delete".split()
)
NEGATION_RX = rf"\b(pas|plus|jamais|not|never)\s+(\w+\s+)?({_DANGER})\b"
OUBLIE_RX = (
    r"\b(oublie|oublier|efface|effacer|retire|retirer|supprime|supprimer|enleve|enlever|annule)\b.{0,30}"
    r"\b(ce pilote|le pilote|la note|sa note|ce gars|ce mec|ce type|pilote devant|pilote derriere)\b"
    r"|\b(forget|remove|delete|clear|unmark)\b.{0,30}\b(this|that|the|his)\b.{0,12}\b(driver|guy|note|mark)\b"
)
INFO_RX = (
    r"\b(qu est ce que|que|quoi)\b.{0,15}\b(je sais|tu sais|on sait)\b.{0,25}\b(pilote|gars|mec|type|lui|devant|derriere)\b"
    r"|\b(je connais|on connait|tu connais)\b.{0,15}\b(ce pilote|le pilote|ce gars|ce mec|ce type|lui|devant|derriere)\b"
    r"|\bje l ai (deja )?note\b|\bil est note\b"
    r"|what do (i|we|you) know about (this|that|the) (driver|guy)|do (i|we|you) know (this|that|the) (driver|guy)"
    r"|(have|did) (i|we) (mark|note)\w* (him|this driver|that driver|this guy|the driver)"
)
LISTE_RX = (
    r"\b(quels?|quelles?|liste|combien de)\b.{0,15}\bpilotes?\b.{0,25}\bnote\w*|\bpilotes notes\b"
    r"|\b(which|what|list) (drivers|guys)\b.{0,20}\b(marked|noted)\b|\b(marked|noted) drivers\b"
)


class Memoire:
    NEAR_DANGER = 2.0  # s : « attention, X juste derrière : tu l'as noté dangereux »
    NEAR_CLEAN = 1.2  # s : « X juste devant : tu l'as noté propre » (seulement en bagarre)
    FAR = 20.0  # s : reparti loin : on pourra le redire s'il revient
    PER_SESSION = 2  # pas plus de deux rappels pour le même pilote dans une course
    CONTACT_KEEP = 45.0  # s : « note ce pilote » juste après un contact = celui qui t'a touché
    TOUCH = 12.0  # m : une voiture aussi près au moment d'un contact, c'est elle
    HIST_KEEP = 20.0  # s de voisins gardés
    HIST_LOOK = 15.0  # s regardées en arrière pour « note ce pilote » (la phrase est comprise 3-4 s après)

    def __init__(self, file: Path | None = DATA / "pilotes.json") -> None:
        self.file = file
        self.lock = threading.Lock()
        self.data: dict[str, dict] = self._load()
        self.rev = 0  # change à chaque note : la page des réglages recharge la liste
        self.session = None
        self.seen: dict[str, dict] = {}  # clé -> {"n": rappels dits, "far": parti loin depuis, "vu": compté}
        self.near = None  # nom de la voiture collée à toi (pour savoir qui t'a touché)
        self.contact = None  # (time.monotonic(), nom)
        # 30/12 (streamer entendu par Laurent : « l'appli ne sélectionne pas le bon pilote ») : le temps de parler et
        # d'être compris (3-4 s), la voiture fautive est souvent déjà partie. On garde les voisins des 20 dernières s.
        self.hist: list[tuple[float, list[tuple[float, str]]]] = []
        self.last = None  # (time.monotonic(), nom noté, note, autres candidats) : pour « pas lui, l'autre »

    # --------------------------------------------------------------- fichier
    def _load(self) -> dict:
        if self.file is None:
            return {}
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
        except Exception:
            return {}
        p = d.get("pilotes") if isinstance(d, dict) else None
        out = {}
        for e in (p or {}).values() if isinstance(p, dict) else []:
            if isinstance(e, dict) and e.get("note") in NOTES and str(e.get("nom") or "").strip():
                out[cle(e["nom"])] = e
        return out

    def _save(self) -> None:
        if self.file is None:
            return
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps({"version": 1, "pilotes": self.data}, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(self.file)
        except Exception as e:
            print(f"  Pilotes notés : écriture impossible ({e.__class__.__name__})")

    def demo(self, notes: dict) -> None:
        """Course de démo : des pilotes déjà notés ({note: [noms]}), en mémoire seulement : rien n'est écrit chez le
        joueur, et ses vrais pilotes notés ne sont pas touchés."""
        self.file = None
        jour = date.today().isoformat()
        self.data = {
            cle(nom): {"nom": nom, "note": note, "jour": jour, "circuit": "Circuit de démo", "vu": 0}
            for note, noms in notes.items()
            if note in NOTES
            for nom in noms
        }
        self.rev += 1

    # --------------------------------------------------------------- notes
    def note_of(self, nom) -> str | None:
        e = self.data.get(cle(nom)) if nom else None
        return e["note"] if e else None

    def set(self, nom, note: str | None, s=None) -> bool:
        """Note un pilote (« dangereux » / « propre ») ; note vide : on l'oublie. Renvoie False si rien n'a changé."""
        nom = " ".join(str(nom or "").split())[:60]
        k = cle(nom)
        if not k:
            return False
        if not note:
            return self.forget(nom)
        if note not in NOTES:
            return False
        with self.lock:
            old = self.data.get(k) or {}
            self.data[k] = {
                "nom": nom,
                "note": note,
                "jour": date.today().isoformat(),
                "circuit": str(getattr(s, "track", "") or old.get("circuit") or ""),
                "vu": int(old.get("vu") or 0),
            }
            if len(self.data) > MAX:  # les plus anciens partent
                for old_k in sorted(self.data, key=lambda x: self.data[x].get("jour") or "")[: len(self.data) - MAX]:
                    del self.data[old_k]
            self.rev += 1
            self._save()
        return True

    def forget(self, nom) -> bool:
        with self.lock:
            if self.data.pop(cle(nom), None) is None:
                return False
            self.rev += 1
            self._save()
        return True

    def liste(self) -> list[dict]:
        """Pour la page des réglages : les plus récents d'abord."""
        with self.lock:
            out = [dict(e) for e in self.data.values()]
        return sorted(out, key=lambda e: (e.get("jour") or "", cle(e.get("nom"))), reverse=True)

    # --------------------------------------------------------------- en piste
    @staticmethod
    def _me(s):
        return next((c for c in getattr(s, "cars", None) or [] if c.get("me")), None)

    def _autour(self, s) -> list[tuple[float, dict]]:
        """Les voitures en piste autour de toi : [(écart en secondes, + devant / - derrière, voiture)], la plus proche d'abord."""
        me = self._me(s)
        L_m = getattr(s, "track_len", 0) or 0
        if not me or me.get("f") is None or not L_m:
            return []
        lap = getattr(s, "last_lap", None) or getattr(s, "best_lap", None)
        v = L_m / lap if lap and lap > 20 else max(float(getattr(s, "speed", 0) or 0), 40.0)
        out = []
        for c in s.cars:
            if c.get("me") or c.get("pits") or c.get("dnf") or c.get("f") is None:
                continue
            out.append((_wrap(float(c["f"]) - float(me["f"])) * L_m / v, c))
        out.sort(key=lambda x: abs(x[0]))
        return out

    def _collee(self, s, autour) -> str | None:
        """La voiture collée à la tienne (moins de TOUCH mètres), pour savoir qui t'a touché."""
        me = self._me(s)
        if not me:
            return None
        best = None
        L_m = getattr(s, "track_len", 0) or 0
        for _gap, c in autour[:4]:
            if me.get("x") is not None and c.get("x") is not None and me.get("z") is not None and c.get("z") is not None:
                d = math.hypot(float(c["x"]) - float(me["x"]), float(c["z"]) - float(me["z"]))
            elif L_m:
                d = abs(_wrap(float(c["f"]) - float(me["f"]))) * L_m
            else:
                continue
            if d <= self.TOUCH and c.get("name") and (best is None or d < best[0]):
                best = (d, c["name"])
        return best[1] if best else None

    def on_event(self, kind, infos=None, decalage=0.0) -> None:
        """Écouteur du journal des événements : au contact, on retient la voiture collée à toi."""
        if kind == "contact" and self.near:
            self.contact = (time.monotonic(), self.near)

    def update(self, s, say) -> None:
        try:
            self._update(s, say)
        except Exception:
            pass

    def _sync(self, s) -> None:
        """Nouvelle séance : les rappels repartent de zéro."""
        key = (getattr(s, "game", ""), getattr(s, "track", ""), getattr(s, "session_code", None), getattr(s, "session", ""))
        if key != self.session:
            self.session, self.seen, self.contact = key, {}, None

    def _update(self, s, say) -> None:
        self._sync(s)
        if not getattr(s, "on_track", False) or getattr(s, "in_pits", False) or not getattr(s, "cars", None):
            self.near = None
            return
        autour = self._autour(s)
        self.near = self._collee(s, autour)
        now = time.monotonic()
        self.hist.append((now, [(g, c["name"]) for g, c in autour if c.get("name") and abs(g) <= 6]))
        while self.hist and now - self.hist[0][0] > self.HIST_KEEP:
            self.hist.pop(0)
        if not self.data:
            return
        counted = False
        for c in s.cars:  # croisé une fois de plus (une fois par séance)
            k = cle(c.get("name")) if not c.get("me") else ""
            if k in self.data and not self.seen.setdefault(k, {"n": 0, "far": True, "vu": False})["vu"]:
                self.seen[k]["vu"] = True
                with self.lock:
                    self.data[k]["vu"] = int(self.data[k].get("vu") or 0) + 1
                counted = True
        if counted:
            with self.lock:
                self._save()
        if getattr(s, "session", "") != "course" or getattr(s, "done", False) or getattr(s, "game_phase", 5) in (7, 8):
            return
        for gap, c in autour:
            k = cle(c.get("name"))
            e = self.data.get(k)
            if not e:
                continue
            st = self.seen.setdefault(k, {"n": 0, "far": True, "vu": True})
            a = abs(gap)
            if a > self.FAR:
                st["far"] = True
                continue
            lim = self.NEAR_DANGER if e["note"] == "dangereux" else self.NEAR_CLEAN
            if a <= lim and st["far"] and st["n"] < self.PER_SESSION:
                st["far"], st["n"] = False, st["n"] + 1
                msg = self._alerte(e["note"], c.get("name"), gap > 0)
                if msg:
                    say(None, msg)

    @staticmethod
    def _alerte(note: str, name, devant: bool) -> str | None:
        nom = _dit(name)
        if note == "dangereux":
            if nom and devant:
                return L(
                    f"Attention, {nom} juste devant : tu l'as noté dangereux.", f"Careful, {nom} just ahead: you marked him as dangerous."
                )
            if nom:
                return L(
                    f"Attention, {nom} juste derrière : tu l'as noté dangereux.",
                    f"Careful, {nom} right behind: you marked him as dangerous.",
                )
            if devant:
                return L(
                    "Attention, la voiture juste devant : tu as noté son pilote dangereux.",
                    "Careful, the car just ahead: you marked its driver as dangerous.",
                )
            return L(
                "Attention, la voiture juste derrière : tu as noté son pilote dangereux.",
                "Careful, the car right behind: you marked its driver as dangerous.",
            )
        if not nom:
            return None
        if devant:
            return L(
                f"{nom} juste devant : tu l'as noté propre, tu peux te battre.",
                f"{nom} just ahead: you marked him as clean, you can race him.",
            )
        return L(
            f"{nom} juste derrière : tu l'as noté propre, tu peux te battre.",
            f"{nom} right behind: you marked him as clean, you can race him.",
        )

    # --------------------------------------------------------------- questions
    def suffixe(self, car) -> str:
        """« C'est qui devant ? » : ce que tu as noté sur lui, à ajouter à la réponse."""
        n = self.note_of((car or {}).get("name"))
        if n == "dangereux":
            return L(" Tu l'as noté dangereux.", " You marked him as dangerous.")
        if n == "propre":
            return L(" Tu l'as noté propre.", " You marked him as clean.")
        return ""

    def briefing(self, s) -> str:
        """Briefing d'avant-course : les pilotes notés dangereux qui sont dans le plateau."""
        noms = []
        for c in getattr(s, "cars", None) or []:
            if c.get("me") or self.note_of(c.get("name")) != "dangereux":
                continue
            nom = _dit(c.get("name")) or str(c.get("name"))
            if nom not in noms:
                noms.append(nom)
        if not noms:
            return ""
        if len(noms) == 1:
            nom = noms[0]
            return L(f"Dans le plateau, tu as noté {nom} dangereux.", f"In the field, you marked {nom} as dangerous.")
        n, liste = len(noms), ", ".join(noms[:5])
        return L(
            f"Dans le plateau, {n} pilotes que tu as notés dangereux : {liste}.",
            f"In the field, {n} drivers you marked as dangerous: {liste}.",
        )

    def _par_nom(self, cars, car):
        name = (car or {}).get("name")
        if not name:
            return None
        return next((c for c in cars if c.get("name") == name), car)

    def _par_nom_dit(self, t: str, others: list):
        """30/12 : « note Dupont dangereux » : un nom de pilote de la séance dans la phrase (même un peu mal entendu)."""
        import difflib

        mots = [m for m in re.findall(r"[a-z]+", t) if len(m) >= 4 and m not in _PAS_UN_NOM]
        best = None
        for c in others:
            for part in cle(c.get("name")).replace("-", " ").split():
                if len(part) < 3:
                    continue
                for m in mots:
                    r = difflib.SequenceMatcher(None, m, part).ratio()
                    if r >= 0.8 and (best is None or r > best[0]):
                        best = (r, c)
        return best[1] if best else None

    def _cible(self, t: str, s, place: int | None):
        """La voiture visée par « note ce pilote… » (None : personne à côté de toi)."""
        others = [c for c in s.cars if not c.get("me") and c.get("name")]
        nomme = self._par_nom_dit(t, others)
        if nomme:
            return nomme
        if place is not None:
            r = next((r for r in getattr(s, "rivals", None) or [] if r.get("cpos") == place and r.get("name")), None)
            r = r or next((r for r in getattr(s, "rivals", None) or [] if r.get("place") == place and r.get("name")), None)
            if r:
                return self._par_nom(others, r)
            c = next((c for c in others if c.get("p") == place), None)
            if c:
                return c
        return (self._candidats(t, s) or [None])[0]

    def _candidats(self, t: str, s) -> list:
        """Les voitures visées, la plus probable d'abord : celui qui t'a touché, puis la plus proche de toi pendant
        les 15 dernières secondes (pas seulement maintenant : il a pu partir le temps de le dire)."""
        others = [c for c in s.cars if not c.get("me") and c.get("name")]
        by_name = {c["name"]: c for c in others}
        devant = re.search(r"\b(devant|ahead|in front)\b", t)
        derriere = re.search(r"\b(derriere|behind)\b", t)
        side = 1 if devant and not derriere else -1 if derriere and not devant else 0
        lim = 6 if side else 3
        best: dict[str, float] = {}
        now = time.monotonic()
        snaps = [x for x in self.hist if now - x[0] <= self.HIST_LOOK]
        snaps.append((now, [(g, c["name"]) for g, c in self._autour(s) if c.get("name")]))
        for _t, cars in snaps:
            for g, name in cars:
                if (side > 0 and not 0 < g <= lim) or (side < 0 and not -lim <= g < 0) or (not side and abs(g) > lim):
                    continue
                best[name] = min(best.get(name, 99.0), abs(g))
        out = [by_name.get(n, {"name": n}) for n in sorted(best, key=best.get)]
        if not side and self.contact and now - self.contact[0] < self.CONTACT_KEEP:
            name = self.contact[1]
            out = [by_name.get(name, {"name": name})] + [c for c in out if c.get("name") != name]
        if not out and side:
            car = self._par_nom(others, getattr(s, "ahead" if side > 0 else "behind", None))
            out = [car] if car else []
        return out

    def reponse(self, t: str, s, place: int | None = None) -> str | None:
        """Une phrase sur la mémoire des pilotes (texte normalisé) -> la réponse ; sinon None (pas pour nous)."""
        if self.last and time.monotonic() - self.last[0] < 40 and re.search(AUTRE_RX, t):
            return self._autre(s)
        if re.search(LISTE_RX, t):
            return self._liste(s)
        if re.search(OUBLIE_RX, t):
            return self._oublie(t, s, place)
        question = bool(re.search(QUESTION_RX, t))
        noter = re.search(NOTE_RX, t) or re.search(COURT_RX, t) or re.search(EST_RX, t)
        if noter and not question:
            danger = re.search(rf"\b({_DANGER})\b", t) and not re.search(NEGATION_RX, t)
            return self._noter(t, s, "dangereux" if danger else "propre", place)
        if re.search(INFO_RX, t) or (question and noter):
            return self._info(t, s, place)
        return None

    def _autre(self, s) -> str:
        """« Pas lui, l'autre » : la note passe au pilote suivant de la liste."""
        _t, nom, note, autres = self.last
        self.forget(nom)
        if not autres:
            self.last = None
            return L(
                "C'est retiré. Je ne vois pas d'autre pilote près de toi : dis devant ou derrière.",
                "Removed. I can't see another driver near you: say ahead or behind.",
            )
        suivant = autres.pop(0)
        self.last = (time.monotonic(), suivant, note, autres)
        self.set(suivant, note, s)
        dit = _dit(suivant) or L("ce pilote", "that driver")
        if note == "dangereux":
            return L(f"Corrigé : {dit}, pilote dangereux.", f"Fixed: {dit}, dangerous driver.")
        return L(f"Corrigé : {dit}, pilote propre.", f"Fixed: {dit}, clean driver.")

    def _pas_en_piste(self, s) -> str | None:
        if not getattr(s, "on_track", False) or not getattr(s, "cars", None):
            return L(
                "Je note les pilotes en piste. Après la course, ajoute-les dans les réglages, Pilotes notés.",
                "I mark drivers on track. After the race, add them in the settings, Marked drivers.",
            )
        if not any(c.get("name") for c in s.cars if not c.get("me")):
            return L("Dans ce jeu, je ne vois pas le nom des autres pilotes.", "In this game I can't see the other drivers' names.")
        return None

    def _noter(self, t: str, s, note: str, place) -> str:
        why = self._pas_en_piste(s)
        if why:
            return why
        cands = self._candidats(t, s) if place is None else []
        c = self._cible(t, s, place)
        if not c or not c.get("name"):
            return L("Je ne vois personne près de toi. Précise devant ou derrière.", "I can't see anyone near you. Say ahead or behind.")
        self.last = (time.monotonic(), c["name"], note, [x["name"] for x in cands if x.get("name") and x["name"] != c["name"]])
        self.set(c["name"], note, s)
        self._sync(s)
        self.seen[cle(c["name"])] = {"n": 1, "far": False, "vu": True}  # il est à côté : pas de rappel tout de suite
        nom = _dit(c["name"])
        if note == "dangereux" and nom:
            return L(
                f"C'est noté : {nom}, pilote dangereux. Je te préviendrai quand tu le recroiseras.",
                f"Noted: {nom}, dangerous driver. I'll warn you when you meet him again.",
            )
        if note == "dangereux":
            return L(
                "C'est noté, pilote dangereux. Je te préviendrai quand tu le recroiseras.",
                "Noted, dangerous driver. I'll warn you when you meet him again.",
            )
        if nom:
            return L(f"C'est noté : {nom}, pilote propre.", f"Noted: {nom}, clean driver.")
        return L("C'est noté, pilote propre.", "Noted, clean driver.")

    def _oublie(self, t: str, s, place) -> str:
        why = self._pas_en_piste(s)
        if why:
            return why
        c = self._cible(t, s, place)
        if not c or not c.get("name"):
            return L("Je ne vois personne près de toi. Précise devant ou derrière.", "I can't see anyone near you. Say ahead or behind.")
        nom = _dit(c["name"]) or str(c["name"])
        if self.forget(c["name"]):
            return L(f"C'est oublié : plus de note pour {nom}.", f"Forgotten: no more note for {nom}.")
        return L(f"Je n'avais rien noté sur {nom}.", f"I had nothing noted on {nom}.")

    def _info(self, t: str, s, place) -> str:
        why = self._pas_en_piste(s)
        if why:
            return why
        c = self._cible(t, s, place)
        if not c or not c.get("name"):
            return L("Je ne vois personne près de toi. Précise devant ou derrière.", "I can't see anyone near you. Say ahead or behind.")
        nom = _dit(c["name"]) or str(c["name"])
        n = self.note_of(c["name"])
        if n == "dangereux":
            return L(f"{nom} : tu l'as noté dangereux.", f"{nom}: you marked him as dangerous.")
        if n == "propre":
            return L(f"{nom} : tu l'as noté propre.", f"{nom}: you marked him as clean.")
        return L(f"Rien de noté sur {nom}.", f"Nothing noted on {nom}.")

    def _liste(self, s) -> str:
        n = len(self.data)
        if not n:
            return L("Tu n'as noté aucun pilote.", "You haven't marked any driver.")
        out = [
            L("Tu as noté un pilote.", "You've marked one driver.")
            if n == 1
            else L(f"Tu as noté {n} pilotes.", f"You've marked {n} drivers.")
        ]
        here = {"dangereux": [], "propre": []}
        for c in getattr(s, "cars", None) or []:
            note = None if c.get("me") else self.note_of(c.get("name"))
            nom = (_dit(c.get("name")) or str(c.get("name"))) if note else ""
            if note and nom not in here[note]:
                here[note].append(nom)
        if here["dangereux"]:
            liste = ", ".join(here["dangereux"][:5])
            out.append(L(f"Dans cette séance, notés dangereux : {liste}.", f"In this session, marked as dangerous: {liste}."))
        if here["propre"]:
            liste = ", ".join(here["propre"][:5])
            out.append(L(f"Dans cette séance, notés propres : {liste}.", f"In this session, marked as clean: {liste}."))
        return " ".join(out)


PILOTES = Memoire()
