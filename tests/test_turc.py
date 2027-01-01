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
