"""29/12 : « température des pneus » repartait vers la grande reconnaissance (perte d'images/s) pour un mot un peu moins
sûr ; une phrase de 3 mots et plus est acceptée si elle est sûre en moyenne."""

import i18n
import questions
from quickcmd import PHRASES, sure_enough
from questions import Plan, Snapshot


def test_confiance():
    assert sure_enough([0.99])
    assert not sure_enough([0.9])  # un mot seul : il doit être très sûr
    assert sure_enough([0.99, 0.75, 0.98])  # « température des pneus » avec « des » moins sûr
    assert not sure_enough([0.99, 0.5, 0.99])  # un mot vraiment douteux
    assert not sure_enough([0.8, 0.8, 0.8])
    assert not sure_enough([])


def test_nouvelles_tournures_comprises():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected = s.on_track = True
    for p in ("température pneus", "température de mes pneus", "les températures des pneus", "température des gommes"):
        assert p in PHRASES["fr"]
        r = questions.answer(p, s, Plan())
        assert "pas compris" not in r.lower(), (p, r)


def test_je_perds_du_arriere():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected = s.on_track = True
    assert "pas compris" not in questions.answer("Je perds du arrière.", s, Plan()).lower()
