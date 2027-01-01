"""Journal d'un joueur (26/12, iRacing GT3, 1.5.8 Microsoft Store) : plantage dans vosk, « rajoute 10 litres »
avec un réservoir presque plein, températures pneus inconnues."""

import i18n
import questions as q
import quickcmd
from strategy import Plan
from telemetry import Snapshot


def _snap(fuel):
    s = Snapshot()
    s.on_track, s.session, s.fuel, s.fuel_capacity = True, "essais", fuel, 33.0
    return s


def test_rajoute_10_litres_reservoir_presque_plein(monkeypatch):
    i18n.set_lang("fr")
    vu = []
    monkeypatch.setattr(q, "AMOUNT_SET", lambda l, e: vu.append(l) or True)
    r = q.answer("Rajoute 10 litres d'essence.", _snap(23.0), Plan())
    assert vu == [33.0] and "33 litres" in r  # la place pour 10 : comme avant
    vu.clear()
    r = q.answer("Rajoute 10 litres d'essence.", _snap(30.0), Plan())
    assert vu == [33.0] and "3 litres" in r and "plein" in r
    vu.clear()
    r = q.answer("Rajoute 10 litres d'essence.", _snap(32.6), Plan())
    assert vu == [] and "déjà plein" in r


def test_temoin_de_plantage_des_commandes_rapides(monkeypatch, tmp_path):
    monkeypatch.setattr(quickcmd, "CRASH_FILE", tmp_path / "plantage.txt")
    monkeypatch.setattr(quickcmd, "_version", lambda: "1.5.9")
    assert not quickcmd.crashed_before()
    quickcmd.CRASH_FILE.write_text("1.5.9\n", encoding="utf-8")  # Apex a planté pendant une reconnaissance
    assert quickcmd.crashed_before()
    qk = quickcmd.Quick()
    qk.load("fr")
    assert qk.off and qk.recognize([0.0] * 16000, "fr") is None
    quickcmd.CRASH_FILE.write_text("1.5.8\n", encoding="utf-8")  # nouvelle version : on réessaie
    assert not quickcmd.crashed_before()


def test_pas_de_temoin_apres_une_erreur_python(monkeypatch, tmp_path):
    import sys
    import types

    monkeypatch.setattr(quickcmd, "CRASH_FILE", tmp_path / "plantage.txt")

    class Boom:
        def __init__(self, *a):
            raise RuntimeError("grammaire")

    monkeypatch.setitem(sys.modules, "vosk", types.SimpleNamespace(KaldiRecognizer=Boom))
    qk = quickcmd.Quick()
    qk.model, qk.lang, qk.off = object(), "fr", False
    assert qk.recognize([0.0] * 16000, "fr") is None
    assert not quickcmd.CRASH_FILE.exists()
