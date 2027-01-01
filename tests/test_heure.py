"""29/12 (Laurent) : « quelle heure est-il ? » : l'ingé donne l'heure, en commande rapide."""

import i18n
import questions
from quickcmd import PHRASES
from questions import Plan, Snapshot


def test_heure():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected = s.on_track = True
    for t in ("Quelle heure est-il ?", "Il est quelle heure ?", "Donne-moi l'heure.", "L'heure ?"):
        assert questions.answer(t, s, Plan()).startswith("Il est "), t
    assert "quelle heure est il" in PHRASES["fr"] and "what time is it" in PHRASES["en"]
