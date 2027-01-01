"""Stratégie face aux rivaux (idée de Frank) : arrêts des voitures devant / derrière et ce que ça change pour ton arrêt."""

import i18n
import questions
import tactics
from strategy import Plan
from telemetry import Snapshot


def _course(laps_me=30.0, ahead_stops=1, behind_stops=1, gap_ahead=1.8, gap_behind=4.0):
    s = Snapshot()
    s.on_track, s.session, s.track, s.session_code = True, "course", "Spa", 10
    s.pit_stops = 1
    s.ahead = {"name": "Max Verstappen", "cpos": 4}
    s.behind = {"name": "Lando Norris", "cpos": 6}
    s.gap_class_ahead, s.gap_class_behind = gap_ahead, gap_behind
    s.cars = [
        {"name": "Moi", "me": True, "stops": 1, "laps": laps_me},
        {"name": "Max Verstappen", "stops": ahead_stops, "laps": laps_me + 0.1},
        {"name": "Lando Norris", "stops": behind_stops, "laps": laps_me - 0.1},
    ]
    return s


def _suivi(stops_at):
    """Fait rouler la course : la voiture devant s'arrête aux tours donnés."""
    st = tactics.RivalStops()
    s = _course(laps_me=0, ahead_stops=0, behind_stops=0)
    st.update(s)
    n = 0
    for lap in range(0, 31):
        if lap in stops_at:
            n += 1
        s.cars[1].update(stops=n, laps=float(lap))
        st.update(s)
    return st


def test_relais_habituel_et_prochain_arret():
    st = _suivi({12, 24})
    assert st.stint("Max Verstappen") == 12
    assert st.next_in("Max Verstappen", 30) == 6  # 24 + 12 - 30
    assert st.stint("Inconnu") is None


def test_premier_relais_seulement_si_vu_depuis_le_depart():
    st = tactics.RivalStops()
    s = _course(laps_me=10, ahead_stops=1)  # déjà un arrêt quand Apex arrive : on ne sait pas quand
    st.update(s)
    s.cars[1].update(stops=2, laps=20.0)
    st.update(s)
    assert st.stint("Max Verstappen") is None


def test_question_devant_avec_conseil_undercut(monkeypatch):
    i18n.set_lang("fr")
    monkeypatch.setattr(tactics, "STOPS", _suivi({12, 24}))
    s = _course(laps_me=30.0, ahead_stops=2)
    p = Plan(ready=True, stops_needed=1, laps_until_box=3)
    r = questions.answer("quand est-ce que la voiture devant va s'arrêter", s, p)
    assert "Devant, Verstappen s'est arrêté une fois de plus que toi." in r
    assert "Il devrait rentrer dans 6 tours." in r
    assert "undercut" in r


def test_ma_propre_question_d_arret_n_est_pas_celle_des_rivaux(monkeypatch):
    i18n.set_lang("fr")
    s = _course()
    p = Plan(ready=True, stops_needed=1, laps_until_box=3)
    r = questions.answer("quand est-ce que je dois rentrer au stand", s, p)
    assert "Devant," not in r and "Derrière," not in r


def test_rien_a_la_radio_hors_course():
    s = _course()
    s.session = "essais"
    assert "seulement en course" in questions.rival_stops(s, Plan())


def test_on_repond_seulement_sur_la_voiture_demandee():
    i18n.set_lang("fr")
    s = _course()
    r = questions.answer("quand s'arrête la voiture derrière", s, Plan(ready=True, stops_needed=1, laps_until_box=3))
    assert "Derrière, Norris" in r and "Devant," not in r


def test_les_autres_langues_comprennent_la_question():
    try:
        i18n.set_lang("de")
        assert i18n.understand("wann stoppt der Vordermann") == "quand s'arrête la voiture devant"
        assert i18n.understand("wann kommt der Hintermann rein") == "quand s'arrête la voiture derrière"
        assert i18n.understand("wann box") == "quand est-ce que je rentre au stand"  # ton arrêt à toi, inchangé
        i18n.set_lang("pt")
        assert i18n.understand("quando o da frente vai parar") == "quand s'arrête la voiture devant"
    finally:
        i18n.set_lang("fr")


def test_jeu_sans_nombre_d_arrets():
    """ACC, AMS2, iRacing… ne donnent pas le nombre d'arrêts des autres : Apex le dit au lieu d'inventer « pas encore arrêté »."""
    i18n.set_lang("fr")
    s = _course()
    for c in s.cars:
        c.pop("stops")
    assert "ne vois pas les arrêts" in questions.rival_stops(s, Plan())
    st = tactics.RivalStops()
    st.update(s)
    assert st.cars == {}


def test_changement_de_pilote_en_endurance():
    """Le nom du pilote change au relais : on suit la voiture (son id), pas le nom."""
    st = tactics.RivalStops()
    s = _course(laps_me=0, ahead_stops=0)
    s.cars[1].update(id=7)
    st.update(s)
    for lap, n, nom in ((10, 0, "A. Pilote"), (12, 1, "B. Relayeur"), (24, 2, "A. Pilote")):
        s.cars[1].update(stops=n, laps=float(lap), name=nom)
        st.update(s)
    assert st.stint(7) == 12
    assert st.next_in(7, 30) == 6


def test_plus_d_arret_avant_l_arrivee(monkeypatch):
    i18n.set_lang("fr")
    monkeypatch.setattr(tactics, "STOPS", _suivi({12, 24}))
    s = _course(laps_me=30.0, ahead_stops=2)
    p = Plan(ready=True, stops_needed=0, laps_to_finish=3)
    r = questions.answer("quand s'arrête la voiture devant", s, p)
    assert "Il ne devrait plus s'arrêter." in r and "undercut" not in r
