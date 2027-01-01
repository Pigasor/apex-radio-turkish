"""Essai AC EVO du 21/12 (Brands Hatch Indy) : « Tour invalidé » sur la grille, « combien de toi ? » pas compris."""

from types import SimpleNamespace

import i18n
import laptimes
import questions
from questions import Plan
from telemetry import Snapshot


def _lt():
    lt = laptimes.LapTimes.__new__(laptimes.LapTimes)
    lt._invalid = False
    lt._told = False
    lt._lap_t0 = -100.0
    lt._tl_t = -1e9
    lt.beh = None
    return lt


def _snap(phase):
    return SimpleNamespace(lap_invalid=True, in_pits=False, session="course", game_phase=phase, tl_steps=0, cars=[])


def test_pas_de_tour_invalide_avant_le_feu_vert():
    said = []
    _lt()._now_invalid(_snap(4), lambda *a, **k: said.append(a))
    assert said == []


def test_tour_invalide_apres_le_feu_vert():
    said = []
    _lt()._now_invalid(_snap(5), lambda *a, **k: said.append(a))
    assert said


def test_combien_de_toi_compris_comme_les_tours():
    i18n.set_lang("fr")
    s = Snapshot()
    s.connected, s.on_track, s.session = True, True, "course"
    s.max_laps, s.laps_done = 4, 1
    assert "3 tours" in questions.answer("Combien de toi ?", s, Plan())


def test_journal_des_zones_de_pneus_une_ligne_par_tour(capsys):
    """24/12 : une ligne par tour avec la moyenne des 3 zones de chaque pneu (pour savoir dans quel sens les lire)."""
    import acevo

    src = acevo.ACEvoSource()
    imo = [(90.0, 85.0, 80.0)] * 4
    lcr = [(80.0, 85.0, 90.0)] * 4
    for _ in range(150):
        src._tyre_log(3, 40.0, False, imo, lcr)
    src._tyre_log(3, 5.0, False, [(0.0, 0.0, 0.0)] * 4, [(0.0, 0.0, 0.0)] * 4)  # à l'arrêt : ne compte pas
    src._tyre_log(3, 40.0, True, [(0.0, 0.0, 0.0)] * 4, [(0.0, 0.0, 0.0)] * 4)  # aux stands : ne compte pas
    assert capsys.readouterr().out == ""
    src._tyre_log(4, 40.0, False, imo, lcr)  # nouveau tour : la ligne du tour 3 part dans le journal
    out = capsys.readouterr().out
    assert out.count("AC EVO pneus, tour 3") == 1
    assert "I/M/O AVG 90/85/80 AVD 90/85/80" in out and "G/C/D AVG 80/85/90" in out
