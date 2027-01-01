"""« Mets-moi le plein en EV » (Hypercar, vu en stream le 13/12) : Apex doit comprendre."""

from types import SimpleNamespace as N

import questions as q


def _ask(p):
    vu = []
    old = q.AMOUNT_SET
    q.AMOUNT_SET = lambda litres, energy: vu.append((litres, energy)) or True
    try:
        r = q.amount_command(q._norm(p), N(fuel=20.0, fuel_capacity=90.0, energy=0.3, flat=None))
    finally:
        q.AMOUNT_SET = old
    return r, vu


def test_plein_dit_de_plein_de_facons():
    for p in [
        "mets le plein",
        "mets-moi le plein",
        "tu peux me mettre le plein",
        "mets le plein en EV",
        "fais-moi le plein d'EV",
        "le plein d'énergie s'il te plaît",
        "plein d'énergie virtuelle",
        "le plein",
        "EV à 100",
        "mets 100 % d'énergie",
    ]:
        r, vu = _ask(p)
        assert len(vu) == 1 and vu[0][1] == 1.0, p
        assert "plein" in r


def test_pourcentage_d_ev():
    r, vu = _ask("mets 80 % d'EV")
    assert vu == [(None, 0.8)] and "80 %" in r


def test_pas_le_plein_ni_les_questions():
    for p in [
        "pas besoin de faire le plein",
        "on ne fait pas le plein",
        "est-ce que je dois faire le plein",
        "combien pour faire le plein",
    ]:
        assert _ask(p) == (None, []), p
