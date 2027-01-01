"""Journal d'un joueur (13/12, Hypercar en ligne, version 1.5.4) : phrases non comprises."""

import time
from types import SimpleNamespace as N

import alerts
import questions as q
from strategy import Plan
from telemetry import Snapshot


def _snap():
    s = Snapshot()
    s.on_track, s.session, s.fuel, s.fuel_capacity, s.energy = True, "course", 34.0, 110.0, 0.5
    return s


def test_ratio_a_la_voix_avec_energie(monkeypatch):
    vu = []
    monkeypatch.setattr(q, "RATIO_SET", lambda r, apply=True: vu.append(("ratio", r, apply)) or True)
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(("amount", l, e)) or True)
    r = q.answer("Pourrais-tu mettre le ratio à 0,96 et 100% de VE ?", _snap(), Plan())
    assert vu[0] == ("ratio", 0.96, False) and vu[1][0] == "amount" and vu[1][2] == 1.0
    assert "0,96" in r and "plein" in r
    vu.clear()
    r = q.answer("Mémor ratio carburant à 0.96.", _snap(), Plan())
    assert vu == [("ratio", 0.96, False), ("ratio", 0.96, True)] and "0,96" in r


def test_ev_mal_entendu_et_plan(monkeypatch):
    vu = []
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(e) or True)
    for p in ["Mais levé à 100%.", "Mais mon nevet à 100%, Pierre.", "Mets-moi le plan."]:
        vu.clear()
        q.answer(p, _snap(), Plan())
        assert vu == [1.0], p


def test_a_nul_les_pneus(monkeypatch):
    vu = []
    monkeypatch.setattr(q, "TYRES_SET", lambda w: vu.append(w) or True)
    r = q.answer("A nul, les changements de pneus.", _snap(), Plan())
    assert vu == [()] and "garde les pneus" in r


def test_trafic_a_la_radio(monkeypatch):
    t = alerts.Traffic(None)
    monkeypatch.setattr(q, "TRAFFIC_INFO", lambda: t.info())
    assert "pas de trafic" in q.answer("Il y a beaucoup de trafic ou pas ?", _snap(), Plan())
    t.slow_now = (time.monotonic(), [(6.2, "GT3"), (9.0, "GT3"), (15.0, "LMP2")])
    r = q.answer("Combien de temps j'ai sur le trafic ?", _snap(), Plan())
    assert "une GT3, à 6 secondes" in r and "3 voitures" in r
    t.slow_now = (time.monotonic(), [])
    assert "piste est libre" in q.answer("Il y a du trafic ?", _snap(), Plan())


def test_ratio_force_dans_le_menu():
    import pitmenu

    menu = [
        {"PMC Value": 6, "name": "VIRTUAL ENERGY:", "currentSetting": 50, "settings": [{"text": f"{i}%"} for i in range(101)]},
        {"PMC Value": 7, "name": "FUEL RATIO:", "currentSetting": 10, "settings": [{"text": f"{(i + 1) / 100:.2f}"} for i in range(112)]},
    ]
    new, changes = pitmenu.plan_menu(menu, None, None, "", None, None, 0.4, (0.96, 0.96))
    ri = pitmenu.ratio_item(new)
    assert ri["settings"][ri["currentSetting"]]["text"] == "0.96" and any("0,96" in c for c in changes)
    _ = N


def test_pneus_mixtes_n_est_pas_un_train_de_pneus():
    import pitmenu

    m = [
        {
            "PMC Value": 8,
            "name": "TIRES:",
            "currentSetting": 0,
            "settings": [{"text": "Aucun changement"}, {"text": "INVALID"}, {"text": "INVALID"}, {"text": "Pneus mixtes"}],
        }
    ]
    new, changes = pitmenu.plan_menu(m, None, "same", "Medium", None)
    assert new[0]["currentSetting"] == 0 and changes == ["on garde les pneus"]


def test_ecart_de_plus_d_un_tour_et_tour_anormal():
    s = _snap()
    s.last_lap, s.position, s.class_position = 96.0, 15, 15
    s.rivals = [{"place": 14, "name": "Joe Pench", "gap": 197.8, "last_lap": 244.0, "cpos": 14}]
    r = q.answer("Écart, P14.", s, Plan())
    assert "2 tours d'avance" in r and "plus vite" not in r and "moins vite" not in r
