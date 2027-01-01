"""Version turque : questions comprises, traductions cohérentes, voix."""

import json
import re
from pathlib import Path

import pytest

import i18n

TR = Path(__file__).resolve().parent.parent / "traductions" / "tr.json"


@pytest.fixture
def turc():
    i18n.set_lang("tr")
    yield
    i18n.set_lang("fr")


@pytest.mark.parametrize(
    "phrase, attendu",
    [
        ("ne kadar yakıt kaldı", "combien d'essence"),
        ("ne zaman pite giriyorum", "quand est-ce que je rentre au stand"),
        # une tournure contenue dans une plus longue est écartée (avant : 3 questions d'un coup)
        ("öndeki araç ne zaman pite girecek", "quand s'arrête la voiture devant"),
        ("arkadaki araç ne zaman pit stop yapacak", "quand s'arrête la voiture derrière"),
        ("pitten çıkınca kaçıncı olurum", "où je ressors si je rentre maintenant"),
        # deux questions qui se croisent sans s'inclure : les deux restent
        ("öndeki ile arkadaki fark", "l'écart devant et l'écart derrière"),
        ("arkadaki araç ne kadar geride", "l'écart derrière"),
        ("bu pilotu tehlikeli olarak işaretle", "note ce pilote dangereux"),
        ("bu anı sakla", "garde ce moment"),
        ("arka lastikleri değiştir", "change les deux arrière"),
        # commandes ajoutées à traductions/intentions.json (avant : pas comprises en turc)
        ("yağmur lastiklerini tak", "mets les pneus pluie"),
        ("40 litre koy", "mets 40 litres"),
        ("oranı 0,96 yap", "mets le ratio à 0 96"),
        ("frenajda önü kaybediyorum", "je perds l'avant au freinage"),
        ("yakıt oranım ne", "quel est mon ratio"),
        ("saat kaç", "quelle heure est-il"),
        ("eğitimi baştan başlat", "recommence le tuto"),
    ],
)
def test_questions_turques(turc, phrase, attendu):
    assert i18n.understand(phrase) == attendu


def test_toutes_les_questions_ont_des_tournures():
    data = json.loads(TR.read_text(encoding="utf-8"))
    assert all(q.get("tournures") for q in data["questions"])


def test_traductions_sans_case_inventee():
    """Une traduction n'utilise que les cases ({0}, {1}…) du texte français."""
    data = json.loads(TR.read_text(encoding="utf-8"))
    for e in data["textes"]:
        if e.get("texte"):
            assert set(re.findall(r"\{\d+\}", e["texte"])) <= set(re.findall(r"\{\d+\}", e["fr"])), e["fr"]


def test_voix_turque(turc):
    import voice

    assert voice.current_id() == "kaan"
    assert voice.ordinal_tr(5) == "beşinci" and voice.ordinal_tr(12) == "on ikinci"
    assert "yüzde 50" in voice.spoken("Enerji %50.")
    noms = {v["id"]: v for v in voice.catalog("tr")}
    assert noms["ceren"]["online"] and noms["ceren"]["ready"]
    assert noms["kaan_cd"]["label"] == "Kaan · çevrimdışı"


def test_commandes_rapides_turques_comprises(turc):
    """Chaque phrase des commandes rapides turques (vosk) devient une question française."""
    import quickcmd

    for p in quickcmd.PHRASES["tr"] + quickcmd.TUTO["tr"]:
        assert i18n.understand(p) != p, p


def test_tuto_en_turc(turc, tmp_path):
    import decouverte

    d = decouverte.Decouverte(tmp_path / "decouverte.json")
    assert d.info()["available"]
    d.on, d.cur = True, None
    reply, _ = d.heard("sonraki adım")
    assert reply  # « étape suivante » reconnue


def test_commandes_rapides_chargees_apres_la_langue():
    """Les commandes rapides se chargent après i18n.set_lang (avant : modèle français même en turc)."""
    import inspect

    import app
    import radio

    src = inspect.getsource(app.State.__init__)
    assert src.index("i18n.set_lang(") < src.index("QUICK.load(i18n.LANG)")
    assert "QUICK.load" not in inspect.getsource(radio.Radio._load_whisper)


@pytest.mark.parametrize(
    "phrase",
    [
        "Dikkat, önde daha yavaş bir GT3 var.",
        "Önde daha yavaş bir GT3 var, 20 saniye sonra dibindesin, 2. virajdan önce.",
        "Dikkat, bir sonraki virajda duran araç var!",
        "Tüm pistte sarı bayrak! Yavaşla.",
        "Arkadan Weber geliyor, 3 saniye.",
        "P4 hemen arkanda, savun!",
    ],
)
def test_phrases_instantanees_turques(phrase):
    """Une info d'instant dite en turc ne part plus 25 s trop tard (8 s maximum, comme en français)."""
    import voice

    assert voice.Voice._max_age(voice.Voice.__new__(voice.Voice), phrase, 1, False) == 8.0


def test_phrase_normale_turque_attend():
    import voice

    assert voice.Voice._max_age(voice.Voice.__new__(voice.Voice), "Yakıt tarafında 74 litren var.", 1, False) == 25.0


def test_heure_du_plantage_en_turc(monkeypatch):
    """L'heure du bandeau se met en forme à l'envoi, dans la langue réglée (avant : « 20h35 » même en turc)."""
    import time

    import app

    monkeypatch.setattr(i18n, "LANG", "tr")
    t = time.mktime((2027, 1, 1, 20, 35, 0, 0, 0, -1))
    assert app._hhmm(t) == "20:35"
    monkeypatch.setattr(i18n, "LANG", "fr")
    assert app._hhmm(t) == "20h35"


def test_textes_trouve_les_phrases_conditionnelles():
    """tools/textes.py voit L(A if x else B, …), L(f"…" + (…), …), .strip() et les tableaux (fr, en, fr, en)."""
    import ast
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import textes

    call = ast.parse('L(f"{a} devant" + (f" sur {n}" if n else ""), f"{a} ahead" + (f" to {n}" if n else ""))').body[0].value
    slots: dict = {}
    assert textes._variants(call.args[0], slots) == ["{0} devant sur {1}", "{0} devant"]
    assert textes._variants(call.args[1], slots) == ["{0} ahead to {1}", "{0} ahead"]
    found = {e["fr"] for e in textes.extract()}
    assert "tu remets les gaz trop fort trop tôt : accélère plus progressivement, volant redressé" in found  # FEEL_TIPS
    assert "Il est {0} {1} {2}." in found


@pytest.mark.parametrize(
    "fr",
    [
        "tu perds l'avant au freinage",
        "11,5 secondes devant sur P1 Rossi",
        "un cran de contrôle de traction en plus",
        " Au garage, je proposerai : daha yumuşak ön viraj demiri.",
    ],
)
def test_phrases_trouvees_au_test_du_programme(turc, fr):
    """Phrases restées en français ou en anglais lors du test du 02/01 (démo en turc)."""
    assert i18n._translate(fr), fr
