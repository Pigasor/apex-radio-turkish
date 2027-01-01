"""Petits correctifs d'avant 1.5.4 (journal Indianapolis 08/12)."""

import time

import alerts
import evenements
from i18n import set_lang


def setup_function():
    set_lang("fr")
    alerts.RACE.update(start=None, t0=None)


def test_finish_line_follows_the_race():
    alerts.RACE.update(start=13, t0=time.monotonic())
    assert "3 places de gagnées" in alerts.finish_line(10)
    assert "meilleure course" in alerts.finish_line(16)
    assert "Victoire" in alerts.finish_line(1)
    alerts.RACE.update(start=13, t0=time.monotonic())
    evenements.noter("tete_a_queue")
    evenements.noter("sortie_piste")
    assert "compliquée" in alerts.finish_line(16)


def test_finish_line_without_grid():
    alerts.RACE.update(start=0, t0=None)
    assert alerts.finish_line(5) == "Drapeau à damier ! Tu finis P5. Bien joué."


def test_alone_in_class_no_sentence():
    assert alerts.car_sentence("Innovative", "Hendrick Motorsport 2023 #24:LM", alone=True) == ""


def test_overlay_tyres_no_minus_273():
    from types import SimpleNamespace

    import overlays

    t = overlays.tyres(SimpleNamespace(tyre_temp=[-273.15] * 4, tyre_zones=[[-273.15] * 3] * 4))
    assert t["temp"] == [0, 0, 0, 0] and t["zones"][0] == [0, 0, 0]


def test_track_temp_jump_when_leaving_is_silent():
    from types import SimpleNamespace

    w = alerts.Weather() if hasattr(alerts, "Weather") else None
    if w is None:
        return
    said = []
    s = SimpleNamespace(track="Brands Hatch", session_code=1, track_temp=30.0)
    w._tt_key, w._tt_ref, w._tt_ref_t = (s.track, s.session_code), 30.0, time.monotonic() - 1000
    for t in (29.0, 28.0, 27.0, 26.0, 25.0):  # vrai refroidissement, lent
        s.track_temp = t
        w._track_temp(s, lambda k, t, **kw: said.append(t))
    assert len(said) == 1
    for t in (19.0, 14.0, 9.0, 3.0):  # chute rapide en quittant la course
        s.track_temp = t
        w._track_temp(s, lambda k, t, **kw: said.append(t))
    assert len(said) == 1


def test_degats_avec_pourcentages(monkeypatch):
    """12/12 : « aéro endommagé à 10 % » puis « la voiture va bien » à la question sur les dégâts. Maintenant les chiffres."""
    import pitmenu
    import questions
    from strategy import Plan
    from telemetry import Snapshot

    monkeypatch.setattr(pitmenu, "_req", lambda *a, **k: (200, {"wearables": {"body": {"aero": 0.10}, "suspension": [0, 0, 0, 0.12]}}))
    s = Snapshot()
    s.on_track = True
    r = questions.repairs(s, Plan())
    assert "aéro abîmé à 10 %" in r and "12 %" in r and "va bien" not in r
    monkeypatch.setattr(pitmenu, "_req", lambda *a, **k: (200, {"wearables": {"body": {"aero": 0.0}, "suspension": [0, 0, 0, 0]}}))
    assert "%" not in questions.repairs(s, Plan())


def test_plus_de_pneus_neufs_disponibles():
    """12/12 : le menu en ligne ne proposait plus de pneus neufs : on ne promet plus « 4 pneus neufs »."""
    import pitmenu

    def tyre(pmc, name):
        return {
            "PMC Value": pmc,
            "name": name,
            "currentSetting": 0,
            "settings": [{"text": "Aucun changement"}, {"text": "INVALID"}, {"text": "INVALID"}],
        }

    menu = [tyre(pitmenu.TIRES, "TIRES:")] + [tyre(w, "X TIRE:") for w in pitmenu.WHEELS]
    menu[0]["settings"].append({"text": "Pneus mixtes"})
    new, changes = pitmenu.plan_menu(menu, None, (0, 1, 2, 3), "Medium", None)
    assert any("plus de pneus neufs" in c for c in changes)
    assert all(it["currentSetting"] == 0 for it in new)


def test_track_temp_silencieuse_apres_le_damier():
    """26/12 (AC EVO, Brands Hatch) : « la piste se refroidit, 20 degrés » en revenant au menu après l'arrivée."""
    from types import SimpleNamespace

    w = alerts.Weather()
    said = []
    s = SimpleNamespace(track="Brands Hatch", session_code=1, track_temp=20.0, done=True, in_garage=False)
    w._tt_key, w._tt_ref, w._tt_ref_t = (s.track, s.session_code), 30.0, time.monotonic() - 1000
    w._track_temp(s, lambda k, t, **kw: said.append(t))
    assert not said
    s.done = False  # même retour en piste ensuite : nouvelle référence, pas d'annonce
    w._track_temp(s, lambda k, t, **kw: said.append(t))
    assert not said


def test_track_temp_saut_en_quittant_avant_la_fin():
    """27/12 (AC EVO, Brands Hatch Indy) : « la piste se refroidit, 25 degrés, 5 de moins » en quittant la course."""
    from types import SimpleNamespace

    w, said = alerts.Weather(), []
    s = SimpleNamespace(track="Brands Hatch", session_code=1, track_temp=30.0)
    w._tt_key, w._tt_ref, w._tt_ref_t = (s.track, s.session_code), 30.0, time.monotonic() - 1000
    w._track_temp(s, lambda k, t, **kw: said.append(t))
    s.track_temp = 25.0  # d'un coup : le menu du jeu
    w._track_temp(s, lambda k, t, **kw: said.append(t))
    assert said == []
