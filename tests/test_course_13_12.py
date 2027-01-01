"""Course du 13/12 (Watkins Glen, en ligne) : briefing « course de 2 minutes », pneus neufs refusés au stand."""

import pitmenu


def _line(pmc, name, texts, cur):
    return {"PMC Value": pmc, "name": name, "currentSetting": cur, "settings": [{"text": t} for t in texts]}


TY = ["Aucun changement", "Neuf Medium ", "Neuf Mouillé ", "INVALID"]


def test_resume_tires_ignore_si_les_4_roues_sont_bonnes():
    new = [_line(8, "TIRES:", TY + ["x"], 1)] + [_line(p, n, TY, 1) for p, n in zip(pitmenu.WHEELS, pitmenu.WHEEL_NAMES)]
    check = [_line(8, "TIRES:", TY + ["x"], 4)] + [_line(p, n, TY, 1) for p, n in zip(pitmenu.WHEELS, pitmenu.WHEEL_NAMES)]
    assert pitmenu._mismatches(new, check)[0] == []


def test_texte_compare_pas_le_numero():
    new = [_line(13, "FL TIRE:", TY, 1)]
    check = [_line(13, "FL TIRE:", ["Aucun changement", "Utilisé Medium", "Neuf Medium", "Neuf Mouillé"], 2)]
    assert pitmenu._mismatches(new, check)[0] == []


def test_arriere_refuse():
    new = [_line(p, n, TY, 1) for p, n in zip(pitmenu.WHEELS, pitmenu.WHEEL_NAMES)]
    check = [_line(p, n, TY, 1 if k < 2 else 0) for k, (p, n) in enumerate(zip(pitmenu.WHEELS, pitmenu.WHEEL_NAMES))]
    bad, detail = pitmenu._mismatches(new, check)
    assert bad == ["RL TIRE:", "RR TIRE:"] and detail["RL TIRE:"] == ("Neuf Medium", "Aucun changement", True)
    assert pitmenu._wheels_said(bad) == "l'arrière"


def test_briefing_ignore_le_compte_a_rebours():
    import tactics
    from telemetry import Snapshot

    t = tactics.FuelBook.__new__(tactics.FuelBook)
    s = Snapshot()
    s.session, s.time_left, s.max_laps, s.game_phase = "course", 120.0, None, 3
    t.need = lambda s: {"laps": 85, "stop": True, "litres": 230, "cap": 75, "energy": None}
    t._mine = lambda s: {"race_min": 150}
    t._stops = lambda s, n: None
    t._planned_min = lambda: None  # pas de planning des relais
    t.weather = None
    out = t.briefing(s)
    assert "2 minutes" not in out and "150 minutes" in out


def test_briefing_prend_la_duree_du_planning(monkeypatch):
    """20/12 (6 h de Laurent) : « course de 144 minutes » (la dernière course ici) au lieu des 360 du planning."""
    from types import SimpleNamespace

    import i18n
    import relais
    import tactics
    from telemetry import Snapshot

    i18n.set_lang("fr")
    monkeypatch.setattr(relais.Relay, "LAST", SimpleNamespace(cfg={"on": True, "race_min": 360}))
    t = tactics.FuelBook.__new__(tactics.FuelBook)
    s = Snapshot()
    s.session, s.time_left, s.max_laps, s.game_phase = "course", 120.0, None, 3
    t.need = lambda s: {"laps": 211, "stop": True, "litres": 560, "cap": 75, "energy": None}
    t._mine = lambda s: {"race_min": 144}
    t._stops = lambda s, n: None
    t.weather = None
    out = t.briefing(s)
    assert "6 heures" in out and "144" not in out


def test_2e_ecriture_par_le_texte():
    want = [_line(15, "RL TIRE:", TY, 1)]
    # après l'écriture de TIRES, la liste de la roue arrière a changé : le n° 1 est devenu « Neuf Mouillé »
    check = [_line(15, "RL TIRE:", ["Aucun changement", "Neuf Mouillé ", "Neuf Medium ", "INVALID"], 1)]
    assert pitmenu._fix_by_text(want, check) == ["RL TIRE:"]
    assert check[0]["currentSetting"] == 2


def test_scenario_complet_pneus_pluie_evites(monkeypatch):
    """Le jeu refait la liste de l'arrière après l'écriture : Apex réécrit par le texte, jamais de pneus pluie."""
    import copy

    import i18n

    i18n.set_lang("fr")
    fuel = {"PMC Value": 7, "name": "FUEL:", "currentSetting": 40, "settings": [{"text": f"{i}l"} for i in range(80)]}
    base = [fuel, _line(8, "TIRES:", TY + ["Pneus mixtes"], 0)] + [_line(p, n, TY, 0) for p, n in zip(pitmenu.WHEELS, pitmenu.WHEEL_NAMES)]
    state = {"menu": copy.deepcopy(base)}
    shifted = ["Aucun changement", "Neuf Mouillé ", "Neuf Medium ", "INVALID"]

    def req(method, path, body=None):
        if method == "POST":
            m = copy.deepcopy(body)
            for it in m:  # le jeu : à l'arrière, la liste change, le numéro écrit garde sa place
                if it["name"] in ("RL TIRE:", "RR TIRE:") and it["settings"][1]["text"] != shifted[1]:
                    it["settings"] = [{"text": t} for t in shifted]
            state["menu"] = m
        return 200, None

    monkeypatch.setattr(pitmenu, "_req", req)
    monkeypatch.setattr(pitmenu, "read_menu", lambda: copy.deepcopy(state["menu"]))
    monkeypatch.setattr(pitmenu.time, "sleep", lambda x: None)
    said = []
    crew = pitmenu.PitCrew({})
    crew._say = said.append
    crew._run(55.0, None, None, (0, 1, 2, 3), "Medium", None)
    for it in state["menu"]:
        if it["name"] in pitmenu.WHEEL_NAMES:
            assert "mouill" not in it["settings"][it["currentSetting"]]["text"].lower()
            assert "neuf medium" in it["settings"][it["currentSetting"]]["text"].lower()
    assert not any("pas réussi" in x for x in said)


def test_tours_selon_le_planning(monkeypatch):
    from types import SimpleNamespace

    import relais
    import tactics
    from telemetry import Snapshot

    monkeypatch.setattr(relais.Relay, "LAST", SimpleNamespace(cfg={"on": True, "race_min": 360}))
    t = tactics.FuelBook.__new__(tactics.FuelBook)
    t._mine = lambda s: {"race_min": 144}
    t._pace = lambda d: (2.6, 100.0)
    s = Snapshot()
    s.session, s.time_left, s.max_laps, s.game_phase, s.fuel_capacity = "course", 120.0, None, 3, 75.0
    assert t.need(s)["laps"] == 216  # 360 min à 1:40, pas 87 (144 min)
