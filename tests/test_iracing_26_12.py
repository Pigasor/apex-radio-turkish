"""Remarques d'un joueur iRacing (26/12) : « libre » annoncé tard ; collisions et dégâts jamais annoncés."""

import time
from types import SimpleNamespace as N

import alerts
import i18n


def test_libre_vite_sur_iracing():
    i18n.set_lang("fr")
    dit = []
    sp = alerts.Spotter(type("V", (), {"say": lambda self, m, spot=False: dit.append((time.monotonic(), m))})())
    t0 = time.monotonic()
    while time.monotonic() - t0 < 3.0:  # voiture à gauche pendant 3 s
        sp.feed({"lr": 2, "speed": 40})
        time.sleep(0.02)
    t1 = time.monotonic()
    while time.monotonic() - t1 < 2.0:  # iRacing : libre
        sp.feed({"lr": 1, "speed": 40})
        time.sleep(0.02)
    libre = [t for t, m in dit if "ibre" in m or "égagé" in m]
    assert libre and libre[0] - t1 < 1.0, dit  # avant : plus de 2 s après


def _s(inc=0, rep=0.0, opt=0.0, pits=False):
    return N(
        on_track=True,
        track="spa",
        session_code=10,
        game="iracing",
        in_pits=pits,
        game_phase=5,
        finish_status=0,
        ir_incidents=inc,
        ir_repair=rep,
        ir_repair_opt=opt,
        repair=False,
        no_repair=False,
        repair_all=False,
    )


def test_degats_iracing(monkeypatch):
    i18n.set_lang("fr")
    monkeypatch.setattr(alerts.Damage, "IR_WAIT", 0.05)
    d, dit = alerts.Damage(), []
    say = lambda _k, m, **kw: dit.append(m)
    d.update(_s(), say)
    d.update(_s(inc=4), say)  # choc
    assert not dit  # on attend que le jeu mette à jour les dégâts
    s = _s(inc=4, opt=25.0)
    time.sleep(0.06)
    d.update(s, say)
    assert dit and "dégâts légers" in dit[-1] and "25 secondes" in dit[-1]
    assert s.repair and not s.repair_all
    s = _s(inc=8, rep=40.0, opt=25.0)
    d.update(s, say)
    time.sleep(0.06)
    d.update(s, say)
    assert "obligatoire" in dit[-1] and "40" in dit[-1] and s.repair_all
    n = len(dit)
    d.update(_s(inc=12, rep=40.0, opt=25.0), say)
    time.sleep(0.06)
    d.update(_s(inc=12, rep=40.0, opt=25.0), say)
    assert dit[-1] == "Contact ! Pas de dégâts." and len(dit) == n + 1
    d.update(_s(inc=12, pits=True), say)  # réparé au stand
    d.update(_s(inc=12), say)
    time.sleep(0.06)
    d.update(_s(inc=12), say)
    assert len(dit) == n + 1


def test_dernier_tour_et_debris_iracing():
    from types import SimpleNamespace as N2

    i18n.set_lang("fr")
    ll, dit = alerts.LastLap(), []
    say = lambda _k, m, **kw: dit.append(m)

    def s(laps, white=False, debris=False):
        return N2(
            session="course",
            on_track=True,
            done=False,
            in_pits=False,
            laps_done=laps,
            max_laps=None,
            time_left=100.0,
            track="spa",
            session_code=10,
            game="iracing",
            white_flag=white,
            debris=debris,
        )

    ll.update(s(10), say)
    ll.update(s(10, debris=True), say)
    ll.update(s(10, debris=True), say)
    ll.update(s(11, white=True), say)
    ll.update(s(11, white=True), say)
    assert dit == ["Attention, débris sur la piste !", "Dernier tour !"]


def test_pneus_par_roue_iracing(monkeypatch):
    import iracing

    vu = []
    monkeypatch.setattr(iracing, "pit_command", lambda *a: vu.append(a))
    monkeypatch.setattr(iracing.time, "sleep", lambda x: None)
    i18n.set_lang("fr")
    assert iracing.set_pit(None, ()) == ["on garde les pneus"] and vu == [(iracing.PIT_CLEAR_TIRES,)]
    vu.clear()
    out = iracing.set_pit(None, (0, 1))  # « change juste les avant » : avant, aucune roue
    assert (iracing.PIT_LF, 0) in vu and (iracing.PIT_RF, 0) in vu and out == ["2 pneus neufs"]


def test_repare_tout_en_iracing(monkeypatch):
    """30/12 (joueur iRacing) : « répare tout » : réparation rapide s'il en reste, sinon rester arrêté."""
    import iracing

    i18n.set_lang("fr")
    vu = []
    monkeypatch.setattr(iracing, "pit_command", lambda *a: vu.append(a) or True)
    monkeypatch.setattr(iracing.time, "sleep", lambda x: None)
    out = iracing.set_pit(None, (), "all", 2, 0.0)
    assert (iracing.PIT_FAST_REPAIR,) in vu and "réparation rapide demandée (il t'en reste 2)" in out
    vu.clear()
    out = iracing.set_pit(None, (), "all", 0, 41.6)
    assert (iracing.PIT_FAST_REPAIR,) not in vu and "environ 42 secondes" in out[0]
    vu.clear()
    iracing.set_pit(None, (), None, 3, 0.0)  # pas demandé : on ne gaspille pas une réparation rapide
    assert (iracing.PIT_FAST_REPAIR,) not in vu
