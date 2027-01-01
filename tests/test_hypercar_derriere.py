"""20/12 (6 h en LMP2) : « Hypercar qui arrive derrière, 5 secondes » 66 fois : pas en boucle.
27/12 (joueur) : annoncée plus tôt (7 s) et toutes les 45 s au plus (avant : 3 minutes, trop peu)."""

from types import SimpleNamespace as NS

from alerts import Traffic


def _pass(t, cid, now, said):
    me = {"me": True, "c": "LMP2", "cls": "LMP2", "f": 0.5, "laps": 50}
    for f in (0.42, 0.435):  # 8 s puis 6,5 s derrière : elle franchit les 7 s
        hc = {"id": cid, "c": "HY", "cls": "Hypercar", "f": f, "laps": 52}
        s = NS(track_len=1000.0, cars=[me, hc])
        t._faster_behind(s, me, {"HY": 95.0, "LMP2": 100.0}, 100.0, 10.0, now, lambda _k, m, **kw: said.append(m))
        now += 1


def test_hypercar_pas_en_boucle():
    t = Traffic()
    said = []
    _pass(t, 1, 1000.0, said)
    _pass(t, 2, 1030.0, said)  # une autre Hypercar 30 s plus tard : rien
    assert len(said) == 1 and "Hypercar" in said[0]
    _pass(t, 3, 1060.0, said)  # une minute plus tard : de nouveau
    assert len(said) == 2


def test_groupe_compte_puis_dans_les_roues():
    """27/12 : « 3 LMP2 arrivent à 10 secondes », puis « les 3 LMP2 sont là » à 2 secondes."""
    import i18n

    i18n.set_lang("fr")
    t = Traffic()
    said = []
    me = {"me": True, "c": "GT3", "cls": "GT3", "f": 0.5, "laps": 50}
    pace = {"P2": 90.0, "GT3": 100.0}
    now = 1000.0
    # 3 LMP2 en paquet, la 1re franchit 10 s, puis tout le groupe arrive à 2 s
    for d in (0.11, 0.098, 0.09, 0.03, 0.019, 0.012):
        cars = [me] + [{"id": k, "c": "P2", "cls": "LMP2", "f": 0.5 - d - 0.004 * k, "laps": 51} for k in range(3)]
        t._faster_behind(NS(track_len=1000.0, cars=cars), me, pace, 100.0, 10.0, now, lambda _k, m, **kw: said.append(m))
        now += 3
    assert said[0].startswith("3 LMP2 arrivent derrière")
    assert any(m.startswith("Les 3 LMP2 sont là") or "LMP2 sont là" in m for m in said[1:]), said
