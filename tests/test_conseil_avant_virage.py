"""Conseil de pilotage dit au tour suivant, juste avant le virage (« Prochain virage : … »), pas 2 virages trop tard."""

from types import SimpleNamespace

import reflap
import sobriete

# circuit de 4000 m : virage 4 de 0,30 à 0,32, virage 5 de 0,34 à 0,36 (enchaînement), virage 9 de 0,80 à 0,82
CORNERS = [{"id": 4, "start": 0.30, "end": 0.32}, {"id": 5, "start": 0.34, "end": 0.36}, {"id": 9, "start": 0.80, "end": 0.82}]
S = SimpleNamespace(track_len=4000.0)


def make(cid="9", lap=3):
    r = reflap.RefLap(SimpleNamespace(map=SimpleNamespace(corners=lambda: CORNERS)))
    r.lap = lap
    r.cue = {"cid": cid, "msg": f"Virage {cid} : tu freines trop tôt, retarde ton point de freinage.", "lap": 3}
    said = []
    return r, said, lambda k, m: said.append(m)


def test_pas_dit_sur_le_meme_tour():
    r, said, say = make(lap=3)
    r._say_cue(0.78, 50.0, S, say)
    assert not said and r.cue


def test_dit_au_tour_suivant_avant_le_virage():
    r, said, say = make(lap=4)
    r._say_cue(0.60, 50.0, S, say)  # 800 m à 50 m/s = 16 s : trop tôt
    assert not said
    r._say_cue(0.70, 50.0, S, say)  # 400 m = 8 s avant : on le dit
    assert said == ["Prochain virage : tu freines trop tôt, retarde ton point de freinage."]
    assert r.cue is None
    assert sobriete._TECH.search(said[0])  # toujours coupé en course


def test_attend_la_sortie_du_virage_d_avant():
    r, said, say = make("5", lap=4)
    r._say_cue(0.31, 40.0, S, say)  # dans le virage 4, 3 s avant le 5 : on attend
    assert not said and r.cue
    r._say_cue(0.325, 60.0, S, say)  # sorti du 4, 60 m du 5 à 60 m/s = 1 s : trop tard, on laisse tomber
    assert not said and r.cue is None


def test_trop_tard_ou_trop_vieux():
    r, said, say = make(lap=4)
    r._say_cue(0.79, 60.0, S, say)  # 40 m : moins de 3 s
    assert not said and r.cue is None
    r, said, say = make(lap=6)
    r._say_cue(0.70, 50.0, S, say)
    assert not said and r.cue is None


def test_texte_toutes_langues():
    assert reflap.cue_text("Kurve 5: Du bremst zu früh.").endswith("Du bremst zu früh.")
    assert reflap.cue_text("Turn 12: brake later.").endswith("brake later.")


def test_chicane_dit_avant_avec_virage_d_apres():
    r, said, say = make("5", lap=4)
    r._say_cue(0.25, 50.0, S, say)  # avant le 4, 360 m du 5 (7 s) : un virage à passer avant
    assert said and said[0].startswith("Au virage d'après : ")
    assert sobriete._TECH.search(said[0])


def test_deux_virages_avant_on_attend():
    r, said, say = make("5", lap=4)
    CORNERS.insert(0, {"id": 3, "start": 0.27, "end": 0.28})
    try:
        r._say_cue(0.25, 50.0, S, say)
        assert not said and r.cue
    finally:
        CORNERS.pop(0)
