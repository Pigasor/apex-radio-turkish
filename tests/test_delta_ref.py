"""23/12 : le delta de l'overlay se compare au meilleur tour de la séance (comme la ligne MEILLEUR), ou au record."""

import laptimes


def test_reference_du_delta():
    lt = laptimes.LapTimes()
    rec, ses = [1.0] * laptimes.BINS, [2.0] * laptimes.BINS
    lt.rec_ref = rec
    laptimes.DELTA_REF = "session"
    lt._pick_ref()
    assert lt.ref is rec and lt.ref_kind == "record"  # pas encore de tour dans la séance : le record en secours
    lt.ses_ref = ses
    lt._pick_ref()
    assert lt.ref is ses and lt.ref_kind == "session"
    laptimes.DELTA_REF = "record"
    try:
        lt._pick_ref()
        assert lt.ref is rec and lt.ref_kind == "record"
    finally:
        laptimes.DELTA_REF = "session"


def test_reglage_garde():
    import overlays

    assert overlays.clean({"delta_ref": "record"})["delta_ref"] == "record"
    assert overlays.clean({"delta_ref": "n'importe"})["delta_ref"] == "session"
