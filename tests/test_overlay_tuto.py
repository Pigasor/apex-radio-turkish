"""23/12 : le tuto a son bloc par-dessus le jeu (étape n / N, la phrase à dire), sans case à cocher."""

import overlays


def test_bloc_tuto_sans_case():
    assert "tuto" in overlays.BLOCKS
    c = overlays.clean({"tuto": True, "radio": True})
    assert "tuto" not in c and c["radio"]  # suit le tuto, jamais une case des Réglages
    d = overlays.data(None, {}, [], c)
    assert "tuto" in d["scales"]
