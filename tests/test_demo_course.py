"""Course de démo (telemetry.DemoSource) : un vrai plateau qui montre les nouveautés. Les autres voitures s'arrêtent
vraiment au stand (et le temps perdu s'apprend), le classement suit les tours parcourus, ton arrêt coûte du temps."""

import tactics
from telemetry import DemoSource


def _course(jusqu_a: float, pit_au_tour: int | None = None, pas: float = 0.2):
    """Fait rouler la démo (horloge simulée) jusqu'à jusqu_a secondes de course ; renvoie (source, lectures)."""
    src = DemoSource()
    t = [0.0]
    src.clock = lambda: t[0]
    src.t0 = 0.0
    pits, stops = tactics.PitLoss(), tactics.RivalStops()
    pits.FILE = None
    snaps = []
    while True:
        t[0] += pas
        s = src.read()
        pits.update(s)
        stops.update(s)
        if pit_au_tour is not None and s.laps_done == pit_au_tour and not src.pit_requested and not src.stops:
            src.request_pit(30.0, 1.0, True)
        snaps.append(s)
        if s.elapsed >= jusqu_a:
            return src, snaps, pits, stops


def test_le_plateau_et_le_classement():
    src, snaps, _, _ = _course(5)
    s = snaps[-1]
    assert len(s.cars) == 16 and s.num_cars == 16
    assert s.class_position == 4 and s.position == 4  # P4 au départ, les LMGT3 sont un tour derrière
    assert s.ahead["name"] == "S. Weber" and s.behind["name"] == "J. Dupont"
    assert 2.0 < s.gap_class_ahead < 3.0 and 1.0 < s.gap_class_behind < 2.0
    assert {c["rel"] for c in s.cars if c["name"] in ("S. Weber", "J. Dupont")} == {"ahead", "behind"}
    assert [r["cpos"] for r in s.rivals] == [1, 2, 3, 5, 6, 7, 8, 9]


def test_les_rivaux_s_arretent_et_le_temps_perdu_s_apprend():
    src, snaps, pits, stops = _course(1300)
    tanaka = next(c for c in snaps[-1].cars if c["name"] == "K. Tanaka")
    assert tanaka["stops"] == 1  # premier arrêt au tour 9 (deux arrêts prévus)
    assert any(c["pits"] for s in snaps for c in s.cars if c["name"] == "K. Tanaka")
    assert stops.stint(stops.car_key(tanaka)) == 9.0  # « il devrait rentrer dans N tours »
    hyper = [x["loss"] for x in pits.samples if x["cls"] == "Hypercar"]
    assert hyper and all(28 < x < 38 for x in hyper)  # Tanaka et Novak : 32 et 33 s


def test_ton_arret_coute_du_temps():
    src, snaps, pits, _ = _course(2300, pit_au_tour=19)
    assert src.stops == 1
    out_lap = max(s.last_lap or 0 for s in snaps)
    assert out_lap > 125  # le tour de l'arrêt : ~98 s + 34 s au stand
    assert snaps[-1].best_lap < 100  # il ne compte pas comme meilleur tour
    assert any(s.in_pits for s in snaps)
    # pendant l'arrêt, tu n'avances plus : ta place sur la piste ne bouge pas
    stopped = [next(c for c in s.cars if c.get("me"))["laps"] for s in snaps if s.in_pits]
    assert max(stopped) - min(stopped) < 1e-6


def test_les_tours_sont_chronometres_exactement():
    src, snaps, _, _ = _course(400, pas=0.37)
    laps = {s.last_lap for s in snaps if s.last_lap}
    assert all(abs(x - round(x)) > 1e-6 for x in laps)  # pas arrondis à la lecture suivante
    assert all(97 < x < 99.5 for x in laps)
