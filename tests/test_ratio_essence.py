"""« Fuel ratio » des Hypercars / GT3 : calcul, choix dans le menu, calibration en sortie des stands."""

from types import SimpleNamespace

import pitmenu


def _menu(ratio_idx=78):
    return [
        {"PMC Value": 6, "name": "VIRTUAL ENERGY:", "currentSetting": 50, "settings": [{"text": f"{i}%"} for i in range(101)]},
        {
            "PMC Value": 7,
            "name": "FUEL RATIO:",
            "currentSetting": ratio_idx,
            "settings": [{"text": f"{(i + 5) / 100:.2f}"} for i in range(106)],
        },
        {"PMC Value": 8, "name": "TIRES:", "currentSetting": 0, "settings": [{"text": "Aucun changement"}]},
    ]


def test_ratio_cible_marge_en_tours():
    # relais : 83 l pour 100 % avec ratio 0,83 ; 2,5 l et 3 % par tour -> énergie 33,3 tours
    lo, hi = pitmenu.ratio_target(0.83, 83.0, 1.0, 2.5, 0.03)
    assert abs(pitmenu.ratio_laps(lo, 83.0, 1.0, 0.83, 2.5, 0.03) - 0.2) < 1e-9
    assert abs(pitmenu.ratio_laps(hi, 83.0, 1.0, 0.83, 2.5, 0.03) - 0.5) < 1e-9
    # beaucoup trop d'essence (ratio 1,0 pour une voiture qui n'en brûle que 2 l/tour) : on baisse
    assert pitmenu.ratio_target(1.0, 100.0, 1.0, 2.0, 0.03)[1] < 0.7
    assert pitmenu.ratio_target(None, 83, 1, 2.5, 0.03) is None
    assert pitmenu.ratio_target(0.8, 83, 1, None, 0.03) is None


def test_menu_reste_sous_un_demi_tour_et_annonce():
    cible = pitmenu.ratio_target(0.83, 83.0, 1.0, 2.5, 0.03)
    new, changes = pitmenu.plan_menu(_menu(), 80.0, None, "Medium", None, energy_total=0.9, energy_now=0.1, ratio=cible)
    ri = pitmenu.ratio_item(new)
    r = float(ri["settings"][ri["currentSetting"]]["text"])
    assert r == 0.84 and 0.2 <= pitmenu.ratio_laps(r, 83.0, 1.0, 0.83, 2.5, 0.03) <= 0.5
    assert any("ratio" in c for c in changes)


def test_cran_trop_gros_on_prend_le_plus_petit_au_dessus_du_mini():
    new, _ = pitmenu.plan_menu(_menu(), 80.0, None, "Medium", None, energy_total=0.9, energy_now=0.1, ratio=(0.871, 0.878))
    ri = pitmenu.ratio_item(new)
    assert ri["settings"][ri["currentSetting"]]["text"] == "0.88"


def test_ratio_deja_bon_rien_a_dire_et_pas_de_ratio_sans_essence():
    _, changes = pitmenu.plan_menu(_menu(ratio_idx=79), 80.0, None, "Medium", None, energy_total=0.9, energy_now=0.1, ratio=(0.838, 0.846))
    assert not any("ratio" in c for c in changes)
    new, _ = pitmenu.plan_menu(_menu(), 0, None, "Medium", None, energy_total=None, energy_now=0.5, ratio=(0.9, 0.95))
    assert pitmenu.ratio_item(new)["currentSetting"] == 78  # « pas d'essence » : on ne touche pas au ratio


def _snap(**kw):
    d = dict(on_track=True, in_pits=False, fuel=50.0, energy=0.6, car="#7", track="Spa", laps_done=5, game="lmu")
    d.update(kw)
    return SimpleNamespace(**d)


def test_calibration_seulement_si_le_plein_a_ete_fait(monkeypatch):
    lus = []
    monkeypatch.setattr(pitmenu, "read_menu", lambda: lus.append(1) or _menu(ratio_idx=80))

    class T:  # fil exécuté tout de suite
        def __init__(self, target, daemon=None):
            self.t = target

        def start(self):
            self.t()

    monkeypatch.setattr(pitmenu.threading, "Thread", T)
    crew = pitmenu.PitCrew({})
    crew._calibrate(_snap())  # en piste
    crew._calibrate(_snap(in_pits=True, fuel=10.0))  # entre aux stands avec 10 l
    crew._calibrate(_snap(in_pits=True, fuel=10.0))
    crew._calibrate(_snap(fuel=10.4, energy=0.95))  # repart sans essence : pas de calibration
    assert getattr(crew, "cal", None) is None and not lus
    crew._calibrate(_snap(in_pits=True, fuel=10.0))
    crew._calibrate(_snap(fuel=84.0, energy=1.0))  # repart avec le plein
    assert crew.cal == (0.85, 84.0, 1.0)
    p = SimpleNamespace(fuel_per_lap=2.5, energy_per_lap=0.03)
    assert crew.ratio_for(p) == pitmenu.ratio_target(0.85, 84.0, 1.0, 2.5, 0.03)
    crew._calibrate(_snap(car="#8"))  # autre voiture : on oublie
    assert crew.cal is None


def test_depart_sur_la_grille_calibre(monkeypatch):
    monkeypatch.setattr(pitmenu, "read_menu", lambda: _menu(ratio_idx=78))

    class T:
        def __init__(self, target, daemon=None):
            self.t = target

        def start(self):
            self.t()

    monkeypatch.setattr(pitmenu.threading, "Thread", T)
    crew = pitmenu.PitCrew({})
    crew._calibrate(_snap(laps_done=0, fuel=80.0, energy=1.0))
    assert crew.cal == (0.83, 80.0, 1.0)


def test_grille_energie_qui_arrive_apres(monkeypatch):
    monkeypatch.setattr(pitmenu, "read_menu", lambda: _menu(ratio_idx=75))

    class T:
        def __init__(self, target, daemon=None):
            self.t = target

        def start(self):
            self.t()

    monkeypatch.setattr(pitmenu.threading, "Thread", T)
    crew = pitmenu.PitCrew({})
    crew._calibrate(_snap(laps_done=0, fuel=78.0, energy=None))  # grille : pas encore d'énergie
    assert getattr(crew, "cal", None) is None
    crew._calibrate(_snap(laps_done=0, fuel=77.9, energy=1.0))
    assert crew.cal == (0.80, 77.9, 1.0)
    # Peugeot 13/12 : 2,365 l et 3,3 % par tour -> ratio conseillé vers 0,75
    lo, hi = crew.ratio_for(SimpleNamespace(fuel_per_lap=2.365, energy_per_lap=0.033))
    assert 0.73 < lo < hi < 0.76


def test_question_ratio_a_la_radio(monkeypatch):
    import questions as q
    from strategy import Plan
    from telemetry import Snapshot

    crew = pitmenu.PitCrew({})
    crew.cal = (0.80, 78.0, 1.0)
    s, p = Snapshot(), Plan()
    s.on_track, s.energy, s.fuel, s.session = True, 0.7, 60.0, "course"
    p.fuel_per_lap, p.energy_per_lap = 2.365, 0.033
    monkeypatch.setattr(q, "RATIO_INFO", lambda: crew.ratio_text(s, p))
    for phrase in [
        "Quel est mon ratio ?",
        "Quel est le ratio du carburant ?",
        "Calcule mon ratio d'essence.",
        "Moratio carburant est à 0,80.",
    ]:
        r = q.answer(phrase, s, p)
        assert "ratio de 0,74" in r and "tu es à 0,80" in r, (phrase, r)
    s.energy = None
    assert "pas d'énergie virtuelle" in q.answer("quel ratio ?", s, p)
