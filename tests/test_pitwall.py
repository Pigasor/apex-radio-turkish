"""Mode pitwall : classement détaillé, suivi tour après tour."""

from telemetry import Snapshot

import pitwall


def _snap(laps, my_tbl=10.0, rival_tbl=5.0, rival_stops=0, rival_pits=False, rival_last=100.0, rival_laps=None):
    s = Snapshot()
    s.on_track, s.track, s.session_code, s.last_lap = True, "Monza", 10, 100.0
    s.cars = [
        {
            "id": 1,
            "me": True,
            "cls": "LMP2",
            "c": 0,
            "p": 2,
            "laps": laps + 0.5,
            "tbl": my_tbl,
            "lbl": 0,
            "stops": 0,
            "last": 100.0,
            "best": 99.0,
            "name": "Laurent",
            "car": "Oreca",
        },
        {
            "id": 2,
            "me": False,
            "cls": "LMP2",
            "c": 0,
            "p": 1,
            "laps": (rival_laps or laps) + 0.6,
            "tbl": rival_tbl,
            "lbl": 0,
            "stops": rival_stops,
            "pits": rival_pits,
            "last": rival_last,
            "best": 98.5,
            "name": "Jean Dupont",
            "car": "Oreca #22",
        },
        {
            "id": 3,
            "me": False,
            "cls": "LMGT3",
            "c": 1,
            "p": 3,
            "laps": laps + 0.2,
            "tbl": 60.0,
            "lbl": 0,
            "stops": 0,
            "last": 110.0,
            "best": 109.0,
            "name": "Max",
            "car": "Porsche",
        },
    ]
    return s


def test_classement_par_categorie_et_ecart_avec_toi():
    pw = pitwall.Pitwall()
    s = _snap(5)
    pw.feed(s)
    ui = pw.ui(s)
    assert ui["classes"][0]["mine"] and ui["classes"][0]["cls"] == "LMP2"
    rows = ui["classes"][0]["rows"]
    assert rows[0]["name"] == "Jean Dupont" and rows[0]["cp"] == 1 and rows[0]["gap_me"] == 5.0
    assert rows[1]["me"] and rows[1]["leader"] == {"s": 5.0}
    assert rows[0]["fastest"] and not rows[1]["fastest"]
    assert ui["classes"][1]["rows"][0]["gap_me"] is None  # autre catégorie : pas d'écart avec toi


def test_tendance_rythme_et_relais():
    pw = pitwall.Pitwall()
    for lap, tbl in zip(range(5, 10), (5.0, 4.6, 4.2, 3.8, 3.4)):  # il est devant, l'écart fond de 0,4 s par tour
        pw.feed(_snap(lap, rival_tbl=10.0 - tbl, my_tbl=10.0))
    r = pw.ui(_snap(9, rival_tbl=6.6, my_tbl=10.0))["classes"][0]["rows"][0]
    assert r["trend"] == -0.4 and r["pace"] == 100.0 and r["stint"] == 4


def test_arret_remet_le_relais_a_zero_et_tour_lent():
    pw = pitwall.Pitwall()
    for lap in range(5, 9):
        pw.feed(_snap(lap))
    pw.feed(_snap(9, rival_stops=1, rival_pits=True))
    r = pw.ui(_snap(9, rival_stops=1, rival_pits=True))["classes"][0]["rows"][0]
    assert r["stint"] == 0 and r["pits"] and r["stops"] == 1
    pw.feed(_snap(10, rival_stops=1))
    pw.feed(_snap(11, rival_stops=1))
    pw.feed(_snap(12, rival_stops=1, rival_last=115.0))
    r = pw.ui(_snap(12, rival_stops=1, rival_last=115.0))["classes"][0]["rows"][0]
    assert r["slow"]


def test_tours_de_retard():
    assert pitwall._gap({"tbl": 3.0, "lbl": 2}, {"tbl": 0.0, "lbl": 0}, 100.0) == {"laps": 2}
    assert pitwall._gap({"tbl": 12.0, "lbl": 0}, {"tbl": 2.0, "lbl": 0}, 100.0) == {"s": 10.0}
