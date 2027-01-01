"""« Annule le changement des pneus » : on garde les pneus (vu en stream : Apex ne le faisait pas)."""

import questions as q


def test_annuler_les_pneus_garde_les_pneus():
    for p in [
        "annule le changement des pneus",
        "annule les pneus",
        "on annule le changement de pneus",
        "annuler le changement de pneu",
        "tu peux annuler les pneus",
        "enleve les pneus",
        "cancel the tyre change",
        "no tyre change",
    ]:
        assert q.parse_wheels(q._norm(p)) == (), p


def test_commande_pneus_annulee_regle_le_menu():
    vu = []
    old = q.TYRES_SET
    q.TYRES_SET = lambda w: vu.append(w) or True
    try:
        r = q.tyre_command(q._norm("annule le changement des pneus"))
    finally:
        q.TYRES_SET = old
    assert vu == [()] and "garde les pneus" in r


def test_annule_tout_court_reste_l_annulation_generale():
    assert q.parse_wheels(q._norm("annule")) is None
    assert q.parse_wheels(q._norm("annule les reparations")) is None
