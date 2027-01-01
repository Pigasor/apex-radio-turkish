"""28/12 (joueur iRacing) : drapeaux, sorties de piste et incidents, iRating, pneus gardés par défaut."""

from types import SimpleNamespace as NS

import alerts
import iracing
import questions
from strategy import Plan
from telemetry import Snapshot


def test_pneus_gardes_sans_ordre(monkeypatch):
    envoye = []
    monkeypatch.setattr(iracing, "pit_command", lambda *a: envoye.append(a))
    monkeypatch.setattr(iracing.time, "sleep", lambda *_: None)
    done = iracing.set_pit(20.0, None)
    assert (iracing.PIT_CLEAR_TIRES,) in envoye
    assert any("garde" in d or "keep" in d for d in done)
    envoye.clear()
    iracing.set_pit(None, "same")  # « change les pneus » : les 4
    assert len([a for a in envoye if a[0] in (iracing.PIT_LF, iracing.PIT_RF, iracing.PIT_LR, iracing.PIT_RR)]) == 4


def test_texte_des_incidents():
    t = alerts.Damage._ir_incident_txt(1, 3, None)
    assert "Hors piste" in t and "3" in t
    t = alerts.Damage._ir_incident_txt(2, 14, 17)
    assert "Perte de contrôle" in t and "14 sur 17" in t and "plus que 3" in t
    assert "plus que" not in alerts.Damage._ir_incident_txt(1, 5, 17)


def _snap(**kw):
    base = dict(
        game="iracing",
        in_pits=False,
        game_phase=5,
        finish_status=0,
        ir_incidents=0,
        ir_repair=0.0,
        ir_repair_opt=0.0,
        ir_incident_limit=17,
        meatball=False,
    )
    base.update(kw)
    return NS(**base)


def test_sortie_de_piste_annoncee(monkeypatch):
    d, dit = alerts.Damage(), []
    say = lambda _k, m, **kw: dit.append(m)  # noqa: E731
    t = [1000.0]
    monkeypatch.setattr(alerts.time, "monotonic", lambda: t[0])
    d._iracing(_snap(ir_incidents=2), say)
    d._iracing(_snap(ir_incidents=3), say)  # +1x
    t[0] += d.IR_WAIT + 1
    d._iracing(_snap(ir_incidents=3), say)
    assert dit and "Hors piste" in dit[-1] and "3 sur 17" in dit[-1]


def test_drapeau_meatball(monkeypatch):
    d, dit = alerts.Damage(), []
    say = lambda _k, m, **kw: dit.append(m)  # noqa: E731
    d._iracing(_snap(), say)
    d._iracing(_snap(meatball=True), say)
    d._iracing(_snap(meatball=True), say)
    assert len([m for m in dit if "rond orange" in m]) == 1


def test_irating():
    s = Snapshot(connected=True, on_track=True, game="iracing", session="course")
    s.irating = 1850
    s.ahead = {"name": "Jean Dupont", "irating": 2400, "car": "Porsche"}
    s.behind = {"name": "Paul Martin", "irating": 1200}
    r = questions.answer("quel iRating", s, Plan())
    assert "1850" in r and "Dupont : 2400" in r and "Martin : 1200" in r
    assert "2400 d'iRating" in questions.answer("qui est devant", s, Plan())
