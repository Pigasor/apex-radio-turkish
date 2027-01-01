"""29/12 (Laurent) : pas assez d'infos sur les voitures lentes : « Attention, GT3 plus lente devant » quand on arrive
dessus ; et le spotter dit « libre » plus tôt."""

from types import SimpleNamespace as NS

import i18n
from alerts import Spotter, Traffic


def _approche(t, said, start=80.0, rate=3.0, secs=25):
    me = {"me": True, "c": "P2", "cls": "LMP2", "f": 0.5}
    now = 1000.0
    for k in range(secs):
        d = start - rate * k
        gt = {"id": 7, "c": "GT3", "cls": "GT3", "f": 0.5 + d / 1000.0, "best": 110.0}
        s = NS(track_len=1000.0, cars=[me, gt])
        t._slower_ahead(s, me, {"GT3": 110.0, "P2": 100.0}, 100.0, 10.0, now, lambda _k, m, **kw: said.append(m))
        now += 1.0


def test_attention_plus_lente_devant():
    i18n.set_lang("fr")
    t = Traffic()
    said = []
    _approche(t, said)
    assert said == ["Attention, GT3 plus lente devant."], said


def test_pas_d_attention_si_on_ne_revient_pas():
    t = Traffic()
    said = []
    _approche(t, said, start=25.0, rate=0.0)
    assert said == []


def test_libre_plus_tot():
    assert Spotter.CLEAR_DELAY <= 0.8 and Spotter.CLEAR_SAY <= 0.4
