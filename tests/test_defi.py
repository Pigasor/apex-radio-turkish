"""Défi de la semaine côté Apex (25/12) : bon circuit et bonne catégorie, meilleur tour gardé, envoi au site, trophée."""

import time
from types import SimpleNamespace

import pytest

import defi
import siteapex
import trophees


@pytest.fixture
def d(tmp_path, monkeypatch):
    monkeypatch.setattr(defi, "FILE", tmp_path / "defi.json")
    monkeypatch.setattr(trophees, "COUNTERS", tmp_path / "trophees.json")
    monkeypatch.setattr(siteapex, "kick", lambda *a: None)
    fin = int(time.time() * 1000) + 3 * 86400000
    cur = {"semaine": "2026-12-21", "jeu": "lmu", "circuit": "Spa-Francorchamps", "groupe": "Hyper", "fin": fin}
    defi._state.update(defi=cur, lu=time.time(), rang=None, pilotes=None)
    yield cur
    defi._state.update(defi=None, lu=0.0)


def snap(track="Spa-Francorchamps", cls="Hyper"):
    return SimpleNamespace(track=track, car_class=cls, car_model="Toyota TR010", car="#7 Toyota Gazoo Racing 2026 #7:LM")


def test_seulement_le_circuit_et_la_categorie_du_defi(d):
    assert defi.matches(d, "Spa-Francorchamps", "Hyper")
    assert not defi.matches(d, "Spa-Francorchamps", "LMP2")
    assert not defi.matches(d, "Spa-Francorchamps (AC EVO)", "Hyper")  # même nom, autre jeu
    assert not defi.on_lap(snap(cls="LMP2"), 125.0, None)


def test_meilleur_tour_de_la_semaine(d):
    assert defi.on_lap(snap(), 125.4, [40.0, 45.0, 40.4])
    assert not defi.on_lap(snap(), 126.0, None)  # plus lent
    assert defi.on_lap(snap(), 124.9, None)
    u = defi.ui()
    assert u["meilleur"] == 124900 and not u["envoye"] and u["circuit"] == "Spa-Francorchamps"


def test_envoi_et_trophee(d, monkeypatch):
    defi.on_lap(snap(), 124.9, None)
    appels = []

    def faux(method, path, body=None, token=None, timeout=10):
        appels.append((method, path, body))
        if path == "/api/apex/defi":
            return 200, {"ok": True, "meilleur": body["temps_ms"], "rang": 2, "pilotes": 7}
        return 200, {"ok": True, "participations": 3, "podiums": 1, "victoires": 0, "defi": {**d, "rang": 2, "pilotes": 7}}

    monkeypatch.setattr(siteapex, "_call", faux)
    defi._state["lu"] = 0
    defi.tick("jeton", True)
    envoi = [b for m, p, b in appels if p == "/api/apex/defi"][0]
    assert envoi["temps_ms"] == 124900 and envoi["classe"] == "Hyper" and envoi["voiture"] == "Toyota TR010"
    assert defi.ui()["envoye"] and defi.ui()["rang"] == 2
    assert trophees.stats()["defi"] == 2  # podium = argent
    appels.clear()
    defi.tick("jeton", True)
    assert not [p for m, p, b in appels if p == "/api/apex/defi"]  # déjà envoyé


def test_rien_ne_part_sans_la_case(d, monkeypatch):
    defi.on_lap(snap(), 124.9, None)
    appels = []
    monkeypatch.setattr(siteapex, "_call", lambda *a, **k: appels.append(a) or (200, {"ok": True, "defi": d}))
    defi.tick("jeton", False)
    assert not [a for a in appels if a[1] == "/api/apex/defi"]


def test_defi_fini(d):
    d["fin"] = int(time.time() * 1000) - 1000
    assert defi.current() is None and defi.ui() is None
    assert not defi.on_lap(snap(), 120.0, None)


def test_mur_des_soutiens(monkeypatch):
    monkeypatch.setattr(
        siteapex, "_call", lambda *a, **k: (200, {"ok": True, "soutiens": [{"nom": "Winnie"}, {"x": 1}, {"nom": "A" * 80}]})
    )
    siteapex._soutiens()
    assert siteapex._state["soutiens"] == ["Winnie", "A" * 40]
    assert siteapex.ui()["soutiens"] == ["Winnie", "A" * 40]
    siteapex._state.pop("soutiens", None)
