"""21/12 (pilotes sur AC EVO) : « voiture arrêtée » à chaque tour en approchant des stands, pour des voitures garées."""

from types import SimpleNamespace as NS

import i18n
import incidents
from acevo import ACEvoSource


class Beh:
    map = NS(corners=lambda: [{"id": 1, "start": 0.10, "end": 0.15}], saved=False)

    def corner_at(self, f, ahead=0.0):
        return 1 if 0.10 - ahead <= f < 0.15 else None


def _snap(cars):
    me = {"me": True, "id": 0, "x": 0, "z": 0, "f": 0.05, "spd": 50, "off": False}
    return NS(on_track=True, game_phase=5, in_pits=False, session="course", track="Imola", session_code=10, yellow=False, cars=[me] + cars)


def _patch_time(monkeypatch, t):
    monkeypatch.setattr(incidents.time, "monotonic", lambda: t[0])


def test_voiture_garee_jamais_annoncee(monkeypatch):
    i18n.set_lang("fr")
    t = [1000.0]
    _patch_time(monkeypatch, t)
    inc = incidents.Incidents(Beh())
    said = []
    inc.say = lambda _k, txt, **kw: said.append(txt)
    parked = {"id": 5, "x": 100, "z": 0, "f": 0.12, "spd": 0.0, "off": False, "pits": False}
    for _ in range(30):  # 30 s en piste : elle n'a jamais roulé
        t[0] += 1
        inc.update(_snap([dict(parked, f=0.9)]))  # derrière toi : rien à dire
    for _ in range(5):  # tu arrives vers les stands, elle est devant toi
        t[0] += 1
        inc.update(_snap([parked]))
    assert said == []


def test_accident_annonce_une_seule_fois(monkeypatch):
    i18n.set_lang("fr")
    t = [1000.0]
    _patch_time(monkeypatch, t)
    inc = incidents.Incidents(Beh())
    said = []
    inc.say = lambda _k, txt, **kw: said.append(txt)
    car = {"id": 7, "x": 100, "z": 0, "f": 0.12, "spd": 40.0, "off": False, "pits": False}
    inc.update(_snap([car]))
    for _ in range(4):  # elle s'arrête devant toi
        t[0] += 1
        inc.update(_snap([dict(car, spd=0.0)]))
    assert len(said) == 1 and "arrêtée" in said[0]
    t[0] += 120  # un tour plus tard, toujours au même endroit
    for _ in range(4):
        t[0] += 1
        inc.update(_snap([dict(car, spd=0.0)]))
    assert len(said) == 1


def test_ac_evo_zone_des_stands():
    src = ACEvoSource.__new__(ACEvoSource)
    src.pit_cells = {(10, 3)}
    assert src._in_pit_zone(61.0, 19.0)  # case voisine
    assert not src._in_pit_zone(200.0, 19.0)
