"""28/12 (joueur) : en essais et en qualif, Apex ne disait ni les voitures qui arrivent, ni le spotter, ni les
voitures arrêtées devant (coupés depuis la 1.0.0 : « en qualif tu es seul en piste », faux sur LMU)."""

from types import SimpleNamespace as NS

import i18n
from alerts import Spotter, Traffic


def _snap(session, me, other):
    return NS(on_track=True, in_pits=False, track_len=1000.0, session=session, cars=[me, other], last_lap=100.0, best_lap=100.0)


def _passe(session, same_class=False):
    i18n.set_lang("fr")
    t = Traffic()
    said = []
    me = {"me": True, "id": 0, "c": "GT3", "cls": "GT3", "f": 0.5, "laps": 5}
    for k, f in enumerate((0.42, 0.435) if same_class else (0.39, 0.41)):  # 11 s puis 9 s derrière : elle franchit les 10 s (proto sur GT)
        o = {"id": 1, "c": "GT3" if same_class else "HY", "cls": "GT3" if same_class else "Hypercar", "f": f, "laps": 7}
        s = _snap(session, me, o)
        t._faster_behind(s, me, {"HY": 85.0, "GT3": 100.0}, 100.0, 10.0, 1000.0 + k, lambda _k, m, **kw: said.append(m))
    return said


def test_trafic_suivi_en_essais_et_en_qualif(monkeypatch):
    for session in ("essais", "qualif"):
        vu = []
        t = Traffic()
        monkeypatch.setattr(t, "_faster_behind", lambda *a: vu.append("derriere"))
        monkeypatch.setattr(t, "_slower_ahead", lambda *a: vu.append("devant"))
        monkeypatch.setattr(t, "_learn_speed", lambda *a: None)
        me = {"me": True, "id": 0, "c": "GT3", "cls": "GT3", "f": 0.5, "laps": 5}
        t.update(_snap(session, me, {"id": 1, "c": "HY", "cls": "Hypercar", "f": 0.4}), NS(avg_lap=100.0), print)
        assert vu == ["derriere", "devant"], session


def test_hypercar_annoncee_hors_course():
    for session in ("essais", "qualif", "course"):
        assert any("Hypercar" in m for m in _passe(session)), session


def test_pas_de_tour_pris_hors_course():
    assert _passe("qualif", same_class=True) == []
    assert _passe("course", same_class=True) != []


def test_spotter_actif_en_qualif():
    sp = Spotter(None)
    sp.session = "qualif"
    vu = []
    sp._sides = lambda left, right, now: vu.append((left, right))
    sp.feed({"lr": 2, "speed": 50})  # voiture à gauche
    assert vu == [(True, False)]
