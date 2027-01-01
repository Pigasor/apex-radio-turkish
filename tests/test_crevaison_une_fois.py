"""14/12 : « Crevaison avant droite ! » dit deux fois de suite (le jeu montre la crevaison par à-coups)."""

from types import SimpleNamespace as NS

import alerts


def _s(flat, spd=50, in_pits=False):
    return NS(
        on_track=True,
        track="Watkins",
        session_code=10,
        cars=[{"me": True, "spd": spd}],
        in_pits=in_pits,
        pit_state=0,
        dents=[0] * 8,
        flat=list(flat),
        wheel_off=[False] * 4,
        part_off=False,
        game="acevo",
        after_checkered=False,
    )


def test_crevaison_annoncee_une_seule_fois_jusqu_au_stand():
    d, dit = alerts.Damage(), []
    say = lambda *a, **k: dit.append(a[1])  # noqa: E731
    d._apply = lambda s: None
    d._api_ok = lambda s: False
    seq = [[0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 0], [0, 1, 0, 0], [0, 1, 0, 0]]
    for f in seq:
        d.update(_s([bool(x) for x in f]), say)
    assert sum("Crevaison" in t for t in dit) == 1
    d.update(_s([False] * 4, spd=0, in_pits=True), say)  # passage au stand
    d.update(_s([False] * 4), say)
    d.update(_s([False, True, False, False]), say)
    assert sum("Crevaison" in t for t in dit) == 2
