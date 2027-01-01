"""Relevé suspension (fiche 7, étape 0) : une ligne par tour propre dans le journal, rien sinon."""

from suspension import SuspLog


def _m(lap, f, ride=(0.03, 0.05), vacc=0.0, curb=0, speed=60.0, pits=False, defl=0.02):
    return {
        "lap": lap,
        "f": f,
        "pits": pits,
        "speed": speed,
        "ride": list(ride),
        "curb": curb,
        "defl": [defl] * 4,
        "vacc": vacc,
        "dfa": [4000.0, 6000.0],
    }


def _tour(log, lap, **kw):
    for i in range(300):
        extra = {}
        if i == 150:
            extra = {"ride": (0.004, 0.05)}
        if i == 200:
            extra = {"vacc": 40.0, "curb": 2}
        log.feed(_m(lap, i / 300, **{**kw, **extra}))


def test_une_ligne_par_tour():
    out = []
    log = SuspLog(out=out.append)
    _tour(log, 1)
    log.feed(_m(2, 0.0))
    assert len(out) == 1
    line = out[0]
    assert "AV 4 mm" in line and "AR 50 mm" in line
    assert "chocs 1 (dont vibreurs 1)" in line
    assert "appui avant" in line and "40 %" in line


def test_tour_aux_stands_ignore():
    out = []
    log = SuspLog(out=out.append)
    _tour(log, 1)
    log.feed(_m(1, 0.99, pits=True))
    log.feed(_m(2, 0.0))
    assert out == []


def test_autre_jeu_muet():
    out = []
    log = SuspLog(out=out.append)
    for i in range(300):
        log.feed({"lap": 1, "f": i / 300, "pits": False, "speed": 60.0, "ride": [0.03, 0.05]})
    log.feed({"lap": 2, "f": 0.0, "pits": False, "speed": 60.0})
    assert out == []


def test_avant_bloque_a_zero_et_par_roue():
    """Fiche 7 : l'avant reste à 0 mm dans LMU. Le relevé dit quelle part du tour est à 0 et donne la garde au sol de
    chaque roue, pour savoir si le jeu bloque la valeur ou si le fond touche vraiment."""
    out = []
    log = SuspLog(out=out.append)
    for i in range(300):
        m = _m(1, i / 300, ride=(0.0 if i < 150 else 0.02, 0.05))
        m["wride"] = [0.012, 0.013, 0.05, 0.051]
        log.feed(m)
    log.feed(_m(2, 0.0))
    line = out[0]
    assert "à 0 : 50 % du tour" in line
    assert "moyenne 10 mm" in line
    assert "sol mini par roue mm AVG 12 AVD 13 ARG 50 ARD 51" in line
