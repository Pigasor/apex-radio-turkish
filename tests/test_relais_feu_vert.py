"""Relais : l'heure entrée est le début de l'épreuve ; essais + qualif + attente donnent le feu vert."""

import relais


def test_feu_vert_et_heures_des_relais():
    c = relais.clean(
        {
            "drivers": ["A", "B"],
            "race_min": 360,
            "mode": "temps",
            "stint_min": 60,
            "start": "13:00",
            "essais": 15,
            "qualif": 10,
            "attente": 5,
        }
    )
    assert c["green"] == "13:30"
    assert relais.clock(c, 0) == "13:30" and relais.clock(c, 60) == "14:30"


def test_ancienne_fiche_inchangee():
    c = relais.clean({"drivers": ["A", "B"], "start": "13:00", "mode": "temps"})
    assert c["green"] == "13:00" and relais.clock(c, 60) == "14:00"


def test_depart_reel_prime():
    c = relais.clean({"drivers": ["A", "B"], "start": "13:00", "qualif": 20, "mode": "temps"})
    c["green_real"] = "13:31"
    assert relais.clock(c, 0) == "13:31"
