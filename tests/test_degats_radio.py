"""20/12 (pilote) : la radio dit où la voiture est touchée et son état en %."""

from types import SimpleNamespace as NS

import i18n
import overlays
from alerts import Damage


def test_pourcentage_et_zones():
    z = overlays.damage_zones(NS(game="lmu", dents=[1, 2, 0, 0, 0, 0, 0, 0], part_off=False))
    assert z == [2, 1, 0, 0, 0, 0, 0, 0]
    assert overlays.damage_pct(z) == 81
    i18n.set_lang("fr")
    assert overlays.damage_where(z) == "avant gauche, avant"
    assert overlays.damage_where(z, [2, 0, 0, 0, 0, 0, 0, 0]) == "avant"  # seulement ce qui vient d'empirer


def test_annonce_du_contact():
    i18n.set_lang("fr")
    d = Damage()
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    base = dict(on_track=True, track="Spa", session_code=10, in_pits=False, pit_state=0, game="ams2", game_phase=5,
                flat=[False] * 4, wheel_off=[False] * 4, part_off=False)  # fmt: skip
    car = [{"me": True, "spd": 50}]
    d.update(NS(**base, dents=[0] * 8, cars=car), say)
    d.update(NS(**base, dents=[1, 0, 0, 0, 0, 0, 0, 0], cars=car), say)
    assert said and "Avant." in said[-1] and "Voiture à 94 %" in said[-1]
