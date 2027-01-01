"""« Tout est chaud » annoncé trop tôt (Laurent, 22/12 : freins sous 200 °C, pneus à 75 °C)."""

import i18n
from alerts import WarmUp
from telemetry import Snapshot


def _s(tyre, brake, t):
    s = Snapshot()
    s.on_track, s.session, s.car_class, s.tyre_opt, s.elapsed = True, "essais", "LMP2", 90.0, t
    s.tyre_temp = [tyre] * 4
    s.brake_temp = [brake] * 4
    return s


def test_pas_chaud_apres_un_seul_gros_freinage():
    i18n.set_lang("fr")
    w = WarmUp()
    said = []
    say = lambda k, txt: said.append(txt)  # noqa: E731
    w.start(_s(40, 100, 0))
    w.update(_s(40, 100, 1), say)  # « pneus froids, freins froids »
    w.update(_s(60, 650, 30), say)  # un gros freinage : pic à 650 °C
    w.update(_s(75, 180, 60), say)  # pneus à 75 °C, freins retombés à 180 °C
    assert not any("chaud" in x or "température" in x and "attaquer" in x for x in said[1:])
    w.update(_s(82, 420, 90), say)
    assert any("attaquer" in x or "jouer" in x or "pousser" in x for x in said[1:])
