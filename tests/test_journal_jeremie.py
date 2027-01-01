"""27/12 (journal d'un joueur, LMU GT3 en ligne) : « Tu récupères une place, Szydlo… Tu es P13. » dit deux fois."""

from types import SimpleNamespace as NS

import alerts


def _snap(pos, t):
    return NS(
        on_track=True,
        session="course",
        done=False,
        class_position=pos,
        position=pos,
        track="t",
        session_code=1,
        in_pits=False,
        elapsed=t,
        laps_done=5,
        cars=[{"me": True, "cls": "GT3"}],
        ahead={"name": "K. Szydlo"},
        behind={},
        game="lmu",
    )


def _step(pl, pos, t, dit):
    for dt in (0.0, pl.STABLE + 0.5):
        pl.update(_snap(pos, t + dt), lambda _k, m, **kw: dit.append(m))


def test_place_recuperee_pas_dite_deux_fois(monkeypatch):
    pl, dit = alerts.Places(), []
    monkeypatch.setattr(pl, "_how", lambda s, d: "slow")
    pl.key = ("t", 1)
    pl.start, pl.told_start, pl.last_said, pl.last_t, pl.cand = 0, True, 14, -999.0, 14
    pl.cand_t, pl.prev_ahead = 0.0, "K. Szydlo"
    _step(pl, 13, 100.0, dit)
    assert len(dit) == 1 and "P13" in dit[0]
    monkeypatch.setattr(pl, "_how", lambda s, d: "?")
    _step(pl, 14, 100.0 + pl.COOLDOWN + 2, dit)  # il repasse devant un instant
    monkeypatch.setattr(pl, "_how", lambda s, d: "slow")
    _step(pl, 13, 100.0 + 2 * pl.COOLDOWN + 4, dit)
    assert sum("Szydlo" in m for m in dit) == 1
