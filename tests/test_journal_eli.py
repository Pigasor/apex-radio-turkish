"""Journal d'un joueur (27/12, LMU, BMW M4 GT3 au Paul Ricard, course multiclasse d'une heure)."""

from types import SimpleNamespace as V

import telemetry


def _v(tbl, lbl, laps, dist):
    return V(mTimeBehindLeader=tbl, mLapsBehindLeader=lbl, mTotalLaps=laps, mLapDist=dist)


def test_ecart_juste_quand_le_leader_double_une_seule_des_deux_voitures():
    lap, L = 130.0, 5800.0
    moi = _v(40.0, 0, 9, 2900.0)  # même tour que le leader général
    p2 = _v(47.0 - 130.0, 1, 9, 2900.0 - 7 / 130 * L)  # doublé par le leader : l'écart au leader repart de zéro
    g = telemetry.lmu_gap(moi, p2, lap, L)
    assert g is not None and abs(g - 7.0) < 0.5  # avant : rien (« il me faut un tour complet »)
    p2b = _v(47.0 + 130.0, 0, 9, 2900.0 - 7 / 130 * L)  # l'autre sens : avant « 137 secondes »
    assert abs(telemetry.lmu_gap(moi, p2b, lap, L) - 7.0) < 0.5
    normal = _v(47.0, 0, 9, 2900.0 - 7 / 130 * L)
    assert abs(telemetry.lmu_gap(moi, normal, lap, L) - 7.0) < 1e-6  # cas normal : la formule du jeu, précise
    tour = _v(40.0 + 3.0, 1, 8, 2900.0 - 3 / 130 * L)  # un tour et 3 s derrière : vraiment un tour d'écart
    assert abs(telemetry.lmu_gap(moi, tour, lap, L) - 133.0) < 1.0


def test_energie_5_pourcent(monkeypatch):
    import i18n
    import questions as q
    from strategy import Plan
    from telemetry import Snapshot

    i18n.set_lang("fr")
    vu = []
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(e) or True)
    s = Snapshot()
    s.on_track, s.session, s.energy, s.fuel_capacity = True, "course", 0.5, 100.0
    r = q.answer("Règle le stand avec 5% d'énergie.", s, Plan())
    assert not vu and "déjà 50 %" in r and "rajoute 5 %" in r
    r = q.answer("Rajoute 5% d'énergie.", s, Plan())
    assert vu and abs(vu[-1] - 0.55) < 1e-6 and "55 %" in r
    vu.clear()
    q.answer("Mets l'énergie à 100 %.", s, Plan())
    assert vu == [1.0]


def test_questions_mal_comprises():
    import i18n
    import questions as q
    from strategy import Plan
    from telemetry import Snapshot

    i18n.set_lang("fr")
    s = Snapshot()
    s.on_track, s.session, s.time_left, s.last_lap, s.track_temp, s.air_temp = True, "course", 480, 130.0, 40.0, 25.0
    assert "piste 40" in q.answer("Temperature de pistes.", s, Plan())  # avant : les températures des pneus
    assert "8 minutes" in q.answer("Combien de temps de course ?", s, Plan())
    assert "pas compris" not in q.answer("Où sont mes concurrents ?", s, Plan()).lower()
    assert "pas encore de temps" not in q.answer("Quelle est ma régularité ?", s, Plan())


def test_briefing_arret_au_dernier_tour():
    import i18n
    import tactics
    from telemetry import Snapshot

    i18n.set_lang("fr")
    t = tactics.FuelBook.__new__(tactics.FuelBook)
    s = Snapshot()
    s.session, s.time_left, s.max_laps, s.game_phase = "course", 120.0, None, 3
    t.need = lambda s: {"laps": 28, "stop": True, "litres": 96, "cap": 95.0, "energy": None}
    t._mine = lambda s: {"race_min": 60, "fpl": 3.4, "avg": 130.0}
    t._stops = lambda s, n: (1, 28)
    t.weather = None
    out = t.briefing(s)
    assert "vers le tour 28" not in out and "sans s'arrêter" in out


def test_reservoir_jamais_plus_petit_que_l_essence_vue():
    seen = {}
    assert telemetry.tank_capacity(seen, "Peugeot", 107.0, 70.0) == 107.0  # 27/12 : 2 arrêts au lieu d'un
    assert telemetry.tank_capacity(seen, "Peugeot", 33.0, 70.0) == 107.0  # même en fin de relais
    assert telemetry.tank_capacity(seen, "BMW", 50.0, 100.0) == 100.0  # cas normal


def test_pas_de_conseil_sur_un_reglage_na():
    import setups

    class S:
        vehicle = "Peugeot 9X8"

        def get(self, sec, key):
            return (0, "N/A", "")

    ws = setups.Workshop.__new__(setups.Workshop)
    ws.catalog = {}
    assert ws._step(S(), "REARWING", "RWSetting", 1) is None


def test_c_est_full(monkeypatch):
    import i18n
    import questions as q
    from strategy import Plan
    from telemetry import Snapshot

    i18n.set_lang("fr")
    s = Snapshot()
    s.on_track, s.session, s.energy, s.fuel_capacity, s.fuel = True, "course", 0.3, 110.0, 33.0
    vu = []
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(e) or True)
    assert "plein" in q.answer("100% ? Non, c'est full.", s, Plan()) and vu == [1.0]


def test_au_stand_on_met_ce_qui_a_ete_annonce():
    from types import SimpleNamespace as NS

    import strategy

    annonce = strategy.Plan()
    annonce.ready, annonce.energy_target, annonce.fuel_total = True, 1.0, 70.0
    eng = NS(_per_lap=lambda attr, safe=False: 0.022 if attr == "energy" else 2.5, relay_tyres=False, plan=annonce)
    s = NS(fuel=33.0, fuel_capacity=110.0, energy=0.30)
    p = strategy.Plan()
    p.laps_to_finish = 28.0
    strategy.Engineer._pit_now(eng, s, p, 2.5, 0.022)
    assert p.energy_target == 1.0  # « box box, énergie à 100 % » : pas 97 % au menu (27/12)


def test_journal_27_12_seiya(monkeypatch):
    """Même course de 90 min à Monza, autre split : arrêt, roue perdue, voiture « Custom Team »."""
    import alerts
    import i18n
    import questions as q
    from strategy import Plan
    from telemetry import Snapshot

    i18n.set_lang("fr")
    s = Snapshot()
    s.on_track, s.session, s.game = True, "course", "acevo"
    r = q.answer("Combien de temps va me coûter l'arrêt ?", s, Plan())
    assert "temps perdu au stand" in r and "tour" not in r.split(":")[0]  # avant : « tu rentres à la fin du tour 47 »
    d = alerts.Damage()
    dit = []
    d._check = (0.0, None)
    d._big_hit = __import__("time").monotonic()
    d.wear = {"aero": 0.0, "susp": [0, 0, 0, 0]}
    d._last_fetch, d._fetching = 1.0, False
    d._verdict(lambda _k, m, **kw: dit.append(m))
    assert not dit  # pas de « Contact, pas de dégâts » juste après « Roue avant droite perdue ! »


def test_garder_les_pneus_ne_touche_pas_a_l_essence(monkeypatch):
    """27/12 (joueur) : « quand je lui dis de ne pas remplacer les pneus, il rajoute automatiquement de l'essence »."""
    from types import SimpleNamespace as NS

    import pitmenu

    vu = []

    class T:
        def __init__(self, target, args, daemon):
            self.a = args

        def start(self):
            vu.append(self.a)

    monkeypatch.setattr(pitmenu.threading, "Thread", T)
    monkeypatch.setattr(pitmenu, "orders_open", lambda s: True)
    crew = pitmenu.PitCrew({})
    s = NS(game="lmu", pit_stops=0, energy=0.6, fuel=50.0, fuel_capacity=110.0, compound="Medium")
    p = NS(fuel_to_add=40.0, fuel_total=90.0, energy_target=0.95, tyre_compound=None, change_tyres=None, repair=False, no_repair=False)
    crew.tyres_for = (0, ())
    crew.prepare(s, p, asked=True, mark_done=False, only="tyres")
    fuel_total, energy_total, _now, tyres = vu[-1][:4]
    assert fuel_total is None and energy_total is None and tyres == ()
    crew.busy = False
    crew.prepare(s, p, asked=True, mark_done=False)  # à l'approche de l'arrêt : l'essence est réglée comme d'habitude
    assert vu[-1][0] == 90.0


def test_dernier_tour_annonce():
    from types import SimpleNamespace as NS

    import alerts
    import i18n

    i18n.set_lang("fr")
    ll, dit = alerts.LastLap(), []
    say = lambda _k, m, **kw: dit.append(m)

    def s(laps, left, done=False):
        return NS(
            session="course",
            on_track=True,
            done=done,
            in_pits=False,
            laps_done=laps,
            max_laps=None,
            time_left=left,
            track="monza",
            session_code=10,
        )

    ll.update(s(58, 30.0), say)
    ll.update(s(59, -3.0), say)  # chrono à zéro en passant la ligne : dernier tour
    ll.update(s(59, -50.0), say)
    assert dit == ["Dernier tour !"]
    ll.update(s(60, -90.0, done=True), say)
    assert dit == ["Dernier tour !"]
    lt, dit2 = alerts.LastLap(), []
    for n in (8, 9):
        lt.update(
            NS(
                session="course",
                on_track=True,
                done=False,
                in_pits=False,
                laps_done=n,
                max_laps=10,
                time_left=None,
                track="x",
                session_code=10,
            ),
            lambda _k, m, **kw: dit2.append(m),
        )
    assert dit2 == ["Dernier tour !"]


def test_places_gagnees_pendant_les_arrets_des_autres():
    from types import SimpleNamespace as NS

    import alerts
    import i18n

    i18n.set_lang("fr")
    pl, dit = alerts.Places(), []
    pl.key = ("monza", 10)
    pl.start, pl.told_start, pl.last_said, pl.last_t, pl.cand = 12, True, 7, -999.0, 4
    pl.cand_t = 0.0
    cars = [{"me": True, "cls": "HY"}] + [{"name": f"x{i}", "cls": "HY", "pits": True} for i in range(3)]
    s = NS(
        on_track=True,
        session="course",
        done=False,
        class_position=4,
        position=10,
        track="monza",
        session_code=10,
        in_pits=False,
        elapsed=100.0,
        laps_done=30,
        cars=cars,
        ahead={},
        behind={},
        game="lmu",
    )
    pl.update(s, lambda _k, m, **kw: dit.append(m))
    assert not dit  # avant : « 3 places de plus, tu es P4 »
