"""Atelier setup, dernière étape : vibreurs mal encaissés, roue qui décolle, suspension en butée."""

import i18n
from suspension import SuspLog


def _m(lap, i, defl, vacc=0.0, curb=0, load=(4000.0,) * 4, ride=(0.015, 0.02)):  # garde au sol comme l'Oreca de Laurent
    return {
        "lap": lap,
        "f": i / 400,
        "pits": False,
        "speed": 60.0,
        "ride": list(ride),
        "curb": curb,
        "defl": list(defl),
        "vacc": vacc,
        "dfa": [4000.0, 6000.0],
        "load": list(load),
    }


def _tour(log, lap, kerbs=0, lift=False, stop_hits=0, axle="F"):
    """Un tour de 400 lectures ; `kerbs` chocs sur vibreur encaissés par l'essieu `axle`."""
    hits = {100 + 60 * k for k in range(max(kerbs, stop_hits))}
    for i in range(400):
        d = [0.02, 0.02, 0.02, 0.02]
        vacc, curb, load = 0.0, 0, [4000.0] * 4
        if stop_hits and i % 10 == 0:
            d[2] = d[3] = 0.030  # l'arrière revient souvent au même maxi : butée
        if i in hits:
            vacc = 40.0
            curb = 2 if kerbs else 0
            if axle == "F":
                d[0] = d[1] = 0.028  # l'avant bouge d'un coup
            else:
                d[2] = d[3] = 0.030
        if lift and any(0 < i - h <= 6 for h in hits):
            load = [100.0, 100.0, 4000.0, 4000.0]
        log.feed(_m(lap, i, d, vacc, curb, load))


def _laps(n, **kw):
    log = SuspLog(out=lambda *_: None)
    for lap in range(1, n + 1):
        _tour(log, lap, **kw)
    log.feed(_m(n + 1, 0, [0.02] * 4))
    return log


def test_vibreurs_mal_encaisses_avant():
    assert ("fast_bump_soft", "F") in _laps(3, kerbs=3).findings


def test_pas_de_conseil_avant_3_tours_ni_pour_un_choc_isole():
    assert _laps(2, kerbs=3).findings == []
    assert _laps(4, kerbs=1).findings == []


def test_roue_qui_decolle():
    assert ("fast_rebound_soft", "F") in _laps(3, kerbs=3, lift=True).findings


def test_talonne_sur_la_butee_arriere():
    assert ("packer_less", "R") in _laps(3, stop_hits=3, axle="R").findings


def test_oubli_au_nouveau_setup():
    log = _laps(3, kerbs=3)
    log.reset_history()
    assert log.findings == []


def test_atelier_propose_un_cran_plus_souple(tmp_path, monkeypatch):
    import setups

    i18n.set_lang("fr")
    svm = "\n".join(
        ['VehicleClassSetting="Oreca_07 LMP2"', "[GENERAL]", "Symmetric=1//Oui"]
        + [f"[{w}]\nFastBumpSetting=5//5\nFastReboundSetting=5//5\nPackerSetting=4//4 mm" for w in setups.WHEEL_SECTIONS]
    )
    (tmp_path / "Watkins").mkdir()
    (tmp_path / "Watkins" / "mon.svm").write_text(svm, encoding="utf-8")
    monkeypatch.setattr(setups, "HISTORY", tmp_path / "h.json")
    monkeypatch.setattr(
        setups,
        "game_limits",
        lambda v: {f"{w}/{k}": [0, 11] for w in setups.WHEEL_SECTIONS for k in ("FastBumpSetting", "FastReboundSetting", "PackerSetting")},
    )
    ws = setups.Workshop({"setups_dir": str(tmp_path)})
    monkeypatch.setattr(ws, "state_full", lambda track: {"folder": "Watkins", "current": "mon.svm", "versions": []})
    monkeypatch.setattr(ws, "class_mismatch", lambda track: None)
    monkeypatch.setattr(ws, "_bad_moves", lambda st: set())
    monkeypatch.setattr(ws, "_learn_limits", lambda st, s: {})
    p = ws.propose("Watkins", [], [("fast_bump_soft", "F"), ("packer_less", "R")])
    got = {(c["section"], c["key"]): c for c in p["changes"]}
    assert ("FRONTLEFT", "FastBumpSetting") in got and ("FRONTRIGHT", "FastBumpSetting") in got
    assert ("REARLEFT", "PackerSetting") in got and ("REARRIGHT", "PackerSetting") in got
    assert "vibreurs" in got[("FRONTLEFT", "FastBumpSetting")]["why"]
