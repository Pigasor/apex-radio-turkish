"""30/12 (journal de Kinou, essais en ligne à Monza)."""

import questions
from telemetry import Snapshot


def test_repete_avec_un_sujet():
    assert questions._repeat_topic(questions._norm("Répète la température des pneus."))
    assert not questions._repeat_topic(questions._norm("répète"))
    assert not questions._repeat_topic(questions._norm("tu peux répéter s'il te plaît"))


def test_pneus_mal_entendus():
    for t in ("Températurepeneur.", "Température pénale.", "Oui, température peneuse."):
        assert "temperature des pneus" in questions.fix_mishearing(questions._norm(t))


def test_ecart_en_essais_au_meilleur_tour():
    s = Snapshot()
    s.session = "essais"
    s.best_lap = 112.5
    s.ahead = {"name": "Tom Chapman", "cpos": 3}
    s.rivals = [{"name": "Tom Chapman", "cpos": 3, "best": 111.3}]
    s.gap_class_ahead = 1108.3
    questions.LAST_TEXT = "infos devant"
    out = questions.gaps(s, None)
    assert "1108" not in out and "1,2 seconde" in out and "plus rapide" in out


def test_repete_saute_pas_compris():
    assert questions._asks_repeat("Pas compris, répète ?")
    assert questions._asks_repeat("Bien reçu. Pas sûr d'avoir compris. Les pneus ? Répète-moi.")
    assert not questions._asks_repeat("Sec. Air 17 degrés, piste 31.")
    assert "temperature" in questions.fix_mishearing(questions._norm("Tampérature des pneus"))
