"""25/12, journal d'un joueur (Monza 90 min, Hypercar) : deux soucis.
1. « pas de réparation » contient « ratio » (répa-ratio-n) : l'ingé répondait sur le ratio d'essence et la réparation
   restait dans le menu des stands.
2. « On vise 1 arrêt, je remplis » puis l'économie n'est pas tenue : le plan repasse à 2 arrêts (moitié du plein à
   chaque arrêt) sans rien dire. Maintenant l'ingé l'annonce."""

import i18n
import questions as q
from strategy import Engineer
from telemetry import Snapshot


def test_pas_de_reparation_n_est_pas_une_question_de_ratio(monkeypatch):
    i18n.set_lang("fr")
    vu = []
    monkeypatch.setattr(q, "RATIO_INFO", lambda: vu.append("ratio") or "ratio conseillé")
    monkeypatch.setattr(q, "RATIO_SET", lambda r, apply=True: vu.append("set") or True)
    s = Snapshot()
    s.on_track, s.session = True, "course"
    out = q.answer("pas de réparation", s, q.Plan() if hasattr(q, "Plan") else None)
    assert vu == [] and "réparation" in out  # c'est la commande des réparations qui répond
    assert q.answer("quel est mon ratio", s, None) == "ratio conseillé"  # la vraie question marche toujours


def _run(e, fpl, laps_done, fuel):
    s = Snapshot()
    s.on_track, s.session, s.game_phase = True, "course", 5
    s.fuel, s.fuel_capacity, s.laps_done, s.lap_frac = fuel, 75.0, laps_done, 0.1
    s.time_left = (85 - laps_done) * 101.7
    s.last_lap = s.best_lap = 101.7
    s.elapsed = 500.0 + laps_done * 101.7
    e._per_lap = lambda attr, safe=False: fpl if attr == "fuel" else None
    return e.update(s)


def test_retour_a_plus_d_arrets_annonce():
    i18n.set_lang("fr")
    e = Engineer()
    said = []
    e.on_say = lambda t, u: said.append(t)
    e._avg_lap = lambda: 101.7
    p = _run(e, 2.72, 1, 75.0)
    assert p.fewer_stops and p.stops_needed == 2
    p = _run(e, 2.95, 3, 75.0 - 2 * 2.95)  # la conso monte : l'économie ne suffit plus
    assert not p.fewer_stops and p.stops_needed == 3
    assert any("Changement de plan" in t and "3 arrêts" in t for t in said)
