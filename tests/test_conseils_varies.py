"""Conseils de pilotage : plusieurs formulations, jamais la même deux fois de suite (retour de Laurent, 17/12)."""

import behavior
import reflap
import sobriete

CAS = [
    {"early": 20, "dv": 0, "late": 0},  # freine trop tôt
    {"early": -20, "dv": -5, "late": 0},  # freine trop tard
    {"early": 0, "dv": -8, "late": 0},  # vitesse de passage
    {"early": 0, "dv": 0, "late": 25},  # gaz trop tard
    {"early": 0, "dv": -3, "late": 0, "line": "corde"},
    {"early": 0, "dv": -3, "late": 0, "line": "vibreur"},
    {"early": 0, "dv": -3, "late": 0, "line": "largeur"},
    {"early": 0, "dv": 0, "late": 0, "line": "large"},
]


def test_jamais_deux_fois_de_suite_et_plusieurs_versions():
    for d in CAS:
        dits = [reflap.RefLap._advice("5", d) for _ in range(40)]
        assert all(a != b for a, b in zip(dits, dits[1:]))
        assert len(set(dits)) >= 3


def test_conseils_toujours_gardes_pour_les_essais():
    # en course, sobriete coupe les cours de pilotage : chaque version doit être reconnue
    for d in CAS:
        for _ in range(30):
            msg = reflap.RefLap._advice("5", d)
            assert sobriete._TECH.search(msg), msg


def test_conseil_behavior_varie():
    dits = [behavior._var("t", [("a", "a"), ("b", "b"), ("c", "c")]) for _ in range(20)]
    assert all(a != b for a, b in zip(dits, dits[1:]))
