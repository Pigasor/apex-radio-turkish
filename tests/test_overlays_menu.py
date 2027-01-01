"""Overlays cachés au garage / dans les menus de la séance, visibles en piste (demande de Laurent, 25/12)."""

from types import SimpleNamespace

import overlays


def test_cache_au_garage_arrete():
    assert not overlays.driving(SimpleNamespace(on_track=True, in_garage=True, speed=0.0))


def test_visible_en_piste_et_en_sortant_du_garage():
    assert overlays.driving(SimpleNamespace(on_track=True, in_garage=False, speed=0.0))  # arrêt au stand, grille
    assert overlays.driving(SimpleNamespace(on_track=True, in_garage=True, speed=8.0))  # on sort du box


def test_cache_hors_voiture():
    assert not overlays.driving(SimpleNamespace(on_track=False, speed=0.0))
    assert not overlays.driving(SimpleNamespace())
