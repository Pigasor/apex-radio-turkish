"""Mémoire des pilotes (pilotes.py) : « note ce pilote dangereux / propre », qui est visé (devant, derrière, celui qui
vient de te toucher, le plus proche), le rappel quand on le recroise en course, et ce qui est gardé dans le fichier."""

import json
import time

import pytest

import i18n
import pilotes
import questions
from strategy import Plan
from telemetry import Snapshot

L_M, LAP = 7000.0, 140.0  # circuit de 7 km, tour en 140 s : 50 m/s, 1 s = 50 m


@pytest.fixture(autouse=True)
def _fr():
    i18n.set_lang("fr")
    yield
    i18n.set_lang("fr")


@pytest.fixture
def mem(tmp_path, monkeypatch):
    m = pilotes.Memoire(tmp_path / "pilotes.json")
    monkeypatch.setattr(pilotes, "PILOTES", m)
    return m


def _car(name, gap_s, me_f=0.5, **kw):
    """Une voiture à gap_s secondes de toi sur la piste (> 0 : devant)."""
    f = (me_f + gap_s * (L_M / LAP) / L_M) % 1
    return {"name": name, "f": f, "x": gap_s * 50.0, "z": 0.0, "cls": "Hypercar", "id": hash(name) % 1000, **kw}


def _snap(*cars, session="course"):
    s = Snapshot()
    s.connected = s.on_track = True
    s.session, s.game_phase, s.track, s.session_code = session, 5, "Spa", 10
    s.track_len, s.last_lap = L_M, LAP
    s.cars = [{"name": "Moi", "me": True, "f": 0.5, "x": 0.0, "z": 0.0, "cls": "Hypercar", "id": 1}] + list(cars)
    return s


def test_note_le_pilote_le_plus_proche(mem, tmp_path):
    s = _snap(_car("Jean Dupont", -1.0), _car("Marc Rossi", 2.5))
    r = mem.reponse("note ce pilote dangereux", s)
    assert r.startswith("C'est noté : Dupont, pilote dangereux.")
    assert mem.note_of("jean  DUPONT") == "dangereux"  # majuscules et espaces ne comptent pas
    saved = json.loads((tmp_path / "pilotes.json").read_text(encoding="utf-8"))
    assert saved["pilotes"]["jean dupont"]["note"] == "dangereux"
    assert saved["pilotes"]["jean dupont"]["circuit"] == "Spa"
    # gardé pour les prochaines courses
    assert pilotes.Memoire(tmp_path / "pilotes.json").note_of("Jean Dupont") == "dangereux"


def test_devant_derriere_et_position(mem):
    s = _snap(_car("Jean Dupont", -1.0), _car("Marc Rossi", 2.5))
    assert "Rossi, pilote propre" in mem.reponse("note le pilote devant propre", s)
    assert mem.note_of("Marc Rossi") == "propre"
    assert "Dupont" in mem.reponse("le mec derriere est un kamikaze", s)
    assert mem.note_of("Jean Dupont") == "dangereux"
    s.rivals = [{"name": "Ana Silva", "cpos": 5, "place": 9}]
    s.cars.append(_car("Ana Silva", 30.0))
    assert "Silva" in mem.reponse("note p5 dangereux", s, place=5)
    assert mem.note_of("Ana Silva") == "dangereux"


def test_celui_qui_vient_de_te_toucher(mem):
    s = _snap(_car("Jean Dupont", 0.1), _car("Marc Rossi", 8.0))
    mem.update(s, lambda *a: None)  # Dupont collé à toi…
    mem.on_event("contact", {}, 0.0)  # … au moment du contact
    s.cars[1] = _car("Jean Dupont", 6.0)  # il est reparti devant
    s.cars[2] = _car("Marc Rossi", -1.0)  # et Rossi est maintenant le plus proche
    mem.update(s, lambda *a: None)
    assert "Dupont" in mem.reponse("note ce pilote dangereux", s)
    assert mem.note_of("Marc Rossi") is None
    mem.contact = (time.monotonic() - 60, "Jean Dupont")  # contact trop ancien : le plus proche
    mem.hist = [(t - 60, cars) for t, cars in mem.hist]  # (et les voisins d'il y a une minute ne comptent plus)
    assert "Rossi" in mem.reponse("note ce pilote propre", s)


def test_personne_ou_pas_de_noms(mem):
    s = _snap(_car("Jean Dupont", 15.0))
    assert mem.reponse("note ce pilote dangereux", s) == "Je ne vois personne près de toi. Précise devant ou derrière."
    s = _snap(_car("", 0.5))  # AC EVO : pas de noms
    assert mem.reponse("note ce pilote dangereux", s) == "Dans ce jeu, je ne vois pas le nom des autres pilotes."
    s.on_track = False
    assert "réglages" in mem.reponse("note ce pilote dangereux", s)


def test_rappel_quand_on_le_recroise(mem):
    mem.set("Jean Dupont", "dangereux")
    said = []
    say = lambda key, text, **kw: said.append(text)
    s = _snap(_car("Jean Dupont", -10.0))
    mem.update(s, say)
    assert said == []  # trop loin
    s.cars[1] = _car("Jean Dupont", -1.5)
    mem.update(s, say)
    assert said == ["Attention, Dupont juste derrière : tu l'as noté dangereux."]
    mem.update(s, say)  # toujours là : pas répété
    assert len(said) == 1
    s.cars[1] = _car("Jean Dupont", 25.0)  # reparti loin…
    mem.update(s, say)
    s.cars[1] = _car("Jean Dupont", 1.0)  # … et revenu devant toi
    mem.update(s, say)
    assert said[-1] == "Attention, Dupont juste devant : tu l'as noté dangereux."
    s.cars[1] = _car("Jean Dupont", 25.0)
    mem.update(s, say)
    s.cars[1] = _car("Jean Dupont", 1.0)
    mem.update(s, say)
    assert len(said) == 2  # pas plus de deux fois par course
    assert mem.data["jean dupont"]["vu"] == 1  # croisé dans une course de plus


def test_propre_seulement_en_bagarre_et_pas_en_essais(mem):
    mem.set("Marc Rossi", "propre")
    said = []
    say = lambda key, text, **kw: said.append(text)
    s = _snap(_car("Marc Rossi", 1.8))
    mem.update(s, say)
    assert said == []  # noté propre : seulement s'il est vraiment à côté
    s.cars[1] = _car("Marc Rossi", 0.9)
    mem.update(s, say)
    assert said == ["Rossi juste devant : tu l'as noté propre, tu peux te battre."]
    mem.set("Jean Dupont", "dangereux")
    p = _snap(_car("Jean Dupont", -0.5), session="essais")
    mem.update(p, say)
    assert len(said) == 1  # en essais : rien


def test_pas_de_rappel_juste_apres_l_avoir_note(mem):
    said = []
    s = _snap(_car("Jean Dupont", -0.5))
    mem.reponse("note ce pilote dangereux", s)
    mem.update(s, lambda key, text, **kw: said.append(text))
    assert said == []


def test_question_oubli_et_negation(mem):
    s = _snap(_car("Jean Dupont", -1.0))
    assert mem.reponse("est ce que ce pilote est dangereux", s) == "Rien de noté sur Dupont."
    assert mem.note_of("Jean Dupont") is None  # une question ne note rien
    assert "propre" in mem.reponse("il est pas dangereux celui la retiens le", s)
    assert mem.note_of("Jean Dupont") == "propre"
    assert mem.reponse("qu est ce que je sais de ce pilote", s) == "Dupont : tu l'as noté propre."
    assert mem.reponse("oublie ce pilote", s) == "C'est oublié : plus de note pour Dupont."
    assert mem.note_of("Jean Dupont") is None
    assert mem.reponse("oublie ce pilote", s) == "Je n'avais rien noté sur Dupont."
    assert mem.reponse("combien d essence", s) is None  # pas pour nous


def test_liste_et_briefing(mem):
    assert mem.reponse("quels pilotes j ai notes", _snap()) == "Tu n'as noté aucun pilote."
    mem.set("Jean Dupont", "dangereux")
    mem.set("Marc Rossi", "propre")
    mem.set("Ana Silva", "dangereux")
    s = _snap(_car("Jean Dupont", -40.0), _car("Marc Rossi", 30.0), _car("Ana Silva", 80.0))
    assert mem.reponse("quels pilotes j ai notes", s) == (
        "Tu as noté 3 pilotes. Dans cette séance, notés dangereux : Dupont, Silva. Dans cette séance, notés propres : Rossi."
    )
    assert mem.briefing(s) == "Dans le plateau, 2 pilotes que tu as notés dangereux : Dupont, Silva."
    mem.forget("Ana Silva")
    assert mem.briefing(s) == "Dans le plateau, tu as noté Dupont dangereux."


def test_dans_les_questions_de_la_radio(mem):
    s = _snap(_car("Jean Dupont", -1.0))
    s.behind = {"name": "Jean Dupont", "cpos": 5}
    s.gap_class_behind = 1.0
    r = questions.answer("Note ce pilote dangereux !", s, Plan())
    assert r.startswith("C'est noté : Dupont, pilote dangereux.")
    assert questions.answer("C'est qui derrière ?", s, Plan()).endswith("Tu l'as noté dangereux.")


def test_en_anglais(mem):
    i18n.set_lang("en")
    s = _snap(_car("Jean Dupont", 1.0))
    assert mem.reponse("mark this driver as dangerous", s).startswith("Noted: Dupont, dangerous driver.")
    said = []
    mem.seen.clear()
    mem.update(_snap(_car("Jean Dupont", 1.0)), lambda key, text, **kw: said.append(text))
    assert said == ["Careful, Dupont just ahead: you marked him as dangerous."]
    assert mem.reponse("forget this driver", s) == "Forgotten: no more note for Dupont."


def test_liste_des_reglages(mem):
    mem.set("Jean Dupont", "dangereux")
    mem.set("Marc Rossi", "propre")
    assert {e["nom"] for e in mem.liste()} == {"Jean Dupont", "Marc Rossi"}
    assert mem.set("Marc Rossi", "") is True  # note vide : oublié
    assert [e["nom"] for e in mem.liste()] == ["Jean Dupont"]
    assert mem.set("", "dangereux") is False
    assert mem.set("X", "rapide") is False  # seulement dangereux / propre


def test_dans_les_autres_langues(mem):
    s = _snap(_car("Jean Dupont", -1.0))
    i18n.set_lang("de")
    assert questions.answer("Markiere diesen Fahrer als gefährlich", s, Plan()).startswith("Notiert: Dupont, gefährlicher Fahrer.")
    assert mem.note_of("Jean Dupont") == "dangereux"
    i18n.set_lang("pt")
    # « esquece » seul veut dire « annule » : ici, c'est le pilote qu'on oublie, pas les ordres pour l'arrêt
    assert questions.answer("esquece esse piloto", s, Plan()) == "Esquecido: não há mais nota para Dupont."
    assert mem.note_of("Jean Dupont") is None


def test_celui_qui_etait_a_cote_il_y_a_quelques_secondes(mem):
    """30/12 : le temps de dire « note ce pilote dangereux », il est déjà parti."""
    s = _snap(_car("Jean Dupont", 0.5), _car("Marc Rossi", 5.0))
    mem.update(s, lambda *a: None)  # Dupont collé à toi
    s.cars[1] = _car("Jean Dupont", 4.0)  # 4 s plus tard il est parti
    s.cars[2] = _car("Marc Rossi", 2.0)  # Rossi est maintenant le plus proche
    assert "Dupont" in mem.reponse("note ce pilote dangereux", s)
    assert mem.note_of("Marc Rossi") is None


def test_pas_lui_l_autre(mem):
    s = _snap(_car("Jean Dupont", 0.5), _car("Marc Rossi", 1.5))
    mem.update(s, lambda *a: None)
    assert "Dupont" in mem.reponse("note ce pilote dangereux", s)
    out = mem.reponse("non pas lui", s)
    assert "Rossi" in out and mem.note_of("Marc Rossi") == "dangereux"
    assert mem.note_of("Jean Dupont") is None


def test_par_son_nom(mem):
    """30/12 : « note Rossi dangereux », même un peu mal entendu (« Rosi »), même loin de toi."""
    s = _snap(_car("Jean Dupont", 0.5), _car("Marc Rossi", 40.0))
    assert "Rossi" in mem.reponse("note rossi dangereux", s)
    assert mem.note_of("Marc Rossi") == "dangereux" and mem.note_of("Jean Dupont") is None
    assert "Rossi" in mem.reponse("note rosi propre", s)
