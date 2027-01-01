"""28/12 (vocal d'un joueur) : en course, on donne le total voulu dans le réservoir, ou « retire 10 litres »."""

import i18n
import questions as q
from strategy import Plan
from telemetry import Snapshot


def _snap(fuel=20.0):
    s = Snapshot()
    s.on_track, s.session, s.fuel, s.fuel_capacity, s.pit_stops = True, "course", fuel, 100.0, 1
    return s


def _plan(total=80.0):
    p = Plan()
    p.fuel_total, p.fuel_to_add = total, total - 20.0
    return p


def _setup(monkeypatch, cur=None):
    i18n.set_lang("fr")
    vu = []
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(l) or True)
    monkeypatch.setattr(q, "AMOUNT_GET", lambda: cur)
    return vu


def test_total_dans_le_reservoir(monkeypatch):
    for phrase in (
        "Je veux 60 litres dans le réservoir.",
        "Mets 60 litres au total.",
        "Remplis jusqu'à 60 litres.",
        "Mets le réservoir à 60 litres.",
    ):
        vu = _setup(monkeypatch)
        r = q.answer(phrase, _snap(), _plan())
        assert vu == [60.0], phrase
        assert "60 litres dans le réservoir" in r


def test_retire_des_litres_au_plan(monkeypatch):
    vu = _setup(monkeypatch)
    r = q.answer("Retire 10 litres.", _snap(), _plan(80.0))
    assert vu == [70.0] and "70 litres" in r
    vu = _setup(monkeypatch)
    q.answer("Enlève 15 litres.", _snap(), _plan(80.0))
    assert vu == [65.0]
    vu = _setup(monkeypatch)
    q.answer("Mets 10 litres de moins.", _snap(), _plan(80.0))
    assert vu == [70.0]


def test_retire_part_de_l_ordre_deja_donne(monkeypatch):
    vu = _setup(monkeypatch, cur=(1, 60.0, None))  # « 60 litres dans le réservoir » déjà dit pour cet arrêt
    q.answer("Retire 10 litres.", _snap(), _plan(80.0))
    assert vu == [50.0]


def test_retire_sans_plan(monkeypatch):
    vu = _setup(monkeypatch)
    r = q.answer("Retire 10 litres.", _snap(), Plan())
    assert vu == [] and "total voulu" in r


def test_mets_10_litres_ajoute_toujours(monkeypatch):
    vu = _setup(monkeypatch)
    q.answer("Rajoute 10 litres d'essence.", _snap(20.0), _plan())
    assert vu == [30.0]


def test_en_anglais(monkeypatch):
    vu = _setup(monkeypatch)
    i18n.set_lang("en")
    try:
        q.answer("Remove 10 litres.", _snap(), _plan(80.0))
        q.answer("60 litres in the tank.", _snap(), _plan(80.0))
        q.answer("Fill up to 50 litres.", _snap(), _plan(80.0))
    finally:
        i18n.set_lang("fr")
    assert vu == [70.0, 60.0, 50.0]
