"""Essai AC EVO du 26/12 (Brands Hatch Indy, BMW puis Porsche) : conseil setup au-delà des limites,
« Tour invalidé » sur la grille, 2e course de suite sans départ ni briefing."""

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import acevo
import acevo_setup as a
import behavior
import i18n
import laptimes

VRAI = Path(__file__).parent / "data" / "acevo_bmw_m4_gt3.carsetup"


@pytest.fixture(autouse=True)
def _fr(monkeypatch, tmp_path):
    i18n.set_lang("fr")
    monkeypatch.setattr(a, "LIMITS_FILE", tmp_path / "acevo_limites.json")


def test_conseil_radio_pas_au_dela_des_limites(monkeypatch):
    s = a.CarSetup(VRAI)  # barre arrière à 15 000 : le minimum connu de la BMW M4 GT3
    assert a.at_limit(s, "arb_r")
    assert not a.at_limit(s, "arb_f") and not a.at_limit(None, "arb_r")
    monkeypatch.setattr(behavior, "AT_LIMIT", lambda car, p: a.at_limit(s, p))
    monkeypatch.setattr(behavior, "VEHICLE", "BMW M4 GT3 Evo")
    out = behavior._drop_blocked("barre antiroulis arrière plus souple ou un cran d'aileron arrière")
    assert "barre" not in out and "aileron" in out


def test_atelier_relie_au_setup_charge(tmp_path, monkeypatch):
    base = tmp_path / "Car Setups"
    d = base / "BMW M4 GT3 Evo" / "Brands Hatch"
    d.mkdir(parents=True)
    shutil.copy(VRAI, d / "mon setup.carsetup")
    monkeypatch.setattr(a, "STATE", tmp_path / "acevo_setups.json")
    w = a.Workshop(base)
    w.car, w.track = "BMW M4 GT3 Evo", "Brands Hatch Indy (AC EVO)"
    w.select("mon setup.carsetup")
    assert a.at_limit(w.setup(), "arb_r")


def _lt():
    lt = laptimes.LapTimes.__new__(laptimes.LapTimes)
    lt._invalid = False
    lt._told = False
    lt._lap_t0 = 0.0
    lt.beh = None
    return lt


def _snap(phase, laps):
    return SimpleNamespace(lap_invalid=True, in_pits=False, session="course", game_phase=phase, laps_done=laps, tl_steps=0, cars=[])


def test_pas_de_tour_invalide_sur_la_grille_phase_inconnue():
    said = []
    _lt()._now_invalid(_snap(0, 0), lambda *x, **k: said.append(x))
    assert not said
    _lt()._now_invalid(_snap(0, 2), lambda *x, **k: said.append(x))
    assert said  # en course (2e tour) : on le dit


class _Page:
    def __init__(self, obj):
        self.obj = obj

    def read(self, _cls):
        return self.obj


def test_course_relancee_est_une_nouvelle_course(capsys):
    src = acevo.ACEvoSource.__new__(acevo.ACEvoSource)
    g, p, st = acevo.Graphics(), acevo.Physics(), acevo.Static()
    src.__init__()
    src.pages = {"graphics": _Page(g), "physics": _Page(p), "static": _Page(st)}
    src.alive = lambda: True
    g.status = 2
    st.sessionName = b"Race"
    st.session = 1
    st.track = b"brands_hatch"
    st.trackConfig = b"indy"
    g.totalLapCount = 4
    s1 = src.read()
    assert s1.session == "course"
    g.totalLapCount = 0  # « Recommencer » : même séance pour le jeu, les tours repartent de 0
    s2 = src.read()
    assert s2.session_code != s1.session_code
    assert "course relancée" in capsys.readouterr().out
    g.totalLapCount = 1
    assert src.read().session_code == s2.session_code


def test_course_finie_le_reste_meme_si_le_drapeau_retombe():
    src = acevo.ACEvoSource.__new__(acevo.ACEvoSource)
    g, p, st = acevo.Graphics(), acevo.Physics(), acevo.Static()
    src.__init__()
    src.pages = {"graphics": _Page(g), "physics": _Page(p), "static": _Page(st)}
    src.alive = lambda: True
    g.status, st.sessionName, st.session, st.track = 2, b"Race", 1, b"brands_hatch"
    g.totalLapCount = 3
    assert not src.read().done
    g.flag, g.totalLapCount = 8, 4  # damier
    assert src.read().done
    g.flag = 0  # AC EVO remet le drapeau à 0 au tour de décélération
    assert src.read().done
    g.totalLapCount = 0  # « Recommencer » : nouvelle course
    assert not src.read().done


def test_grosse_perte_de_places_annoncee():
    """27/12 (Laurent, AC EVO) : P5, contact, P9 sans rien dire, puis « Une place de plus, tu es P8 »."""
    from types import SimpleNamespace as NS

    import alerts

    pl, dit = alerts.Places(), []
    pl.key = ("brands", 1)
    pl.start, pl.told_start, pl.last_said, pl.last_t, pl.cand = 0, True, 5, -999.0, 9
    pl.cand_t = 0.0
    s = NS(
        on_track=True,
        session="course",
        done=False,
        class_position=9,
        position=9,
        track="brands",
        session_code=1,
        in_pits=False,
        elapsed=100.0,
        laps_done=1,
        cars=[{"me": True, "cls": "GT"}],
        ahead={},
        behind={},
        game="acevo",
    )
    pl.update(s, lambda _k, m, **kw: dit.append(m))
    assert dit and "4 places" in dit[0] and "P9" in dit[0]
