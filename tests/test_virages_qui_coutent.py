"""Les 3 virages qui coûtent : temps de chaque virage sur les tours propres de la séance (reflap), au débrief,
à la question « où je perds du temps » et au briefing de la course suivante."""

import json
import time

import debrief
import i18n
import reflap
import tactics
from telemetry import Snapshot

L_M = 5000.0


class _Map:
    def corners(self):
        return [{"id": 1, "start": 0.2, "end": 0.25}, {"id": 2, "start": 0.6, "end": 0.65}]


class _Beh:
    map = _Map()


def _trace(slow=1.0):
    """Un tour à 50 m/s, plus lent dans le virage 2 (zone 0,54 à 0,69 du tour) selon `slow`."""
    out = []
    for k in range(1000):
        f = k / 1000
        v = 50.0 * (slow if 0.54 <= f < 0.69 else 1.0)
        out.append((f, v, 0.0, 1.0, None, None, 0))
    return out


def _session(tmp_path, monkeypatch):
    monkeypatch.setattr(reflap, "COSTLY", tmp_path / "virages.json")
    r = reflap.RefLap(_Beh())
    r.key = "lmu | Spa | Porsche 963"
    return r


def test_classe_le_virage_qui_coute(tmp_path, monkeypatch):
    i18n.set_lang("fr")
    r = _session(tmp_path, monkeypatch)
    r._add_stats(_trace(), L_M)  # le meilleur passage partout
    for _ in range(3):
        r._add_stats(_trace(0.9), L_M)  # puis 10 % moins vite dans le virage 2
    top = r.costly()
    assert [c["id"] for c in top] == ["2"]  # le virage 1 ne coûte rien
    assert abs(top[0]["perte"] - 1.67) < 0.02 and top[0]["tours"] == 4  # 750 m : 15 s au lieu de 16,67 s
    assert "au virage 2 que tu perds le plus : 1,7 seconde par tour" in r.session_text()
    # gardé pour le briefing de la prochaine fois
    assert json.loads((tmp_path / "virages.json").read_text(encoding="utf-8"))[r.key]["corners"][0]["id"] == "2"


def test_pas_assez_de_tours(tmp_path, monkeypatch):
    r = _session(tmp_path, monkeypatch)
    r._add_stats(_trace(), L_M)
    r._add_stats(_trace(0.9), L_M)
    assert r.costly() == [] and r.session_text() == ""


def _snap():
    s = Snapshot()
    s.game, s.track, s.car, s.session, s.session_code = "lmu", "Spa", "Porsche 963", "course", 10
    return s


def test_briefing_de_la_course_suivante(tmp_path, monkeypatch):
    i18n.set_lang("fr")
    f = tmp_path / "virages.json"
    old = {"t": round(time.time()) - 3600, "corners": [{"id": "5", "perte": 0.3}, {"id": "9", "perte": 0.2}]}
    f.write_text(json.dumps({"lmu | Spa | Porsche 963": old}), encoding="utf-8")
    monkeypatch.setattr(reflap, "COSTLY", f)
    r = reflap.RefLap(_Beh())
    assert r.last_time_text(_snap()) == "La dernière fois ici, tu perdais le plus de temps au virage 5 et au virage 9."
    # écrit pendant cette séance-ci : ce n'est pas « la dernière fois »
    r.key, old["t"] = "lmu | Spa | Porsche 963", round(time.time()) + 5
    f.write_text(json.dumps({"lmu | Spa | Porsche 963": old}), encoding="utf-8")
    assert r.last_time_text(_snap()) == ""

    fb = tactics.FuelBook.__new__(tactics.FuelBook)
    s = _snap()
    s.time_left, s.max_laps, s.game_phase = 1800.0, None, 3
    fb.need = lambda s: {"laps": 15, "stop": False, "litres": 40, "cap": 90.0, "energy": None}
    fb._mine = lambda s: {"race_min": 30, "fpl": 2.5, "avg": 120.0}
    fb._tank = lambda s, n: ""
    fb.weather = None
    fb.corners_hint = lambda s: "La dernière fois ici, c'est au virage 5 que tu perdais le plus de temps."
    assert fb.briefing(s).endswith("c'est au virage 5 que tu perdais le plus de temps.")


def test_debrief_affiche_les_virages():
    i18n.set_lang("fr")
    d = {
        "track": "Spa",
        "date": "24/12/2026 20:00",
        "car": "Porsche 963",
        "session": "course",
        "laps": [{"n": 1, "time": 140.0, "sectors": None, "valid": True, "pit": False, "pos": 3, "fuel_used": 2.5}],
        "start_pos": 3,
        "end_pos": 3,
        "virages": [
            {"id": "3", "perte": 0.32, "tours": 8, "nom": ["le Raidillon", "Raidillon"]},
            {"id": "9", "perte": 0.21, "tours": 8, "nom": None},
        ],
    }
    page = debrief.render(d)
    assert "Où tu perds du temps" in page
    assert "Virage 3 · Le Raidillon" in page and "0,32 s perdues par tour en moyenne, sur 8 tours" in page
    assert "Virage 9</b>" in page


def test_ou_je_perds_du_temps_pas_en_double(monkeypatch):
    import questions
    from strategy import Plan

    i18n.set_lang("fr")

    class _Ref:
        ref, last_cmp = {"lap": 100.0}, {"1": {}}

        def report(self):
            return "Par rapport à ton meilleur tour, rien de net à signaler."

        def session_text(self):
            return "Sur la séance, c'est au virage 2 que tu perds le plus."

    monkeypatch.setattr(questions, "REFLAP", _Ref())
    monkeypatch.setattr(questions, "BEHAVIOR", None)
    s = Snapshot()
    s.on_track = True
    r = questions.answer("où je perds du temps", s, Plan())
    assert r.count("Par rapport à ton meilleur tour") == 1 and r.count("Sur la séance") == 1
