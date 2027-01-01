"""23/12 : Apex s'était fermé tout seul pendant le tuto sans rien dire. Au lancement suivant, si le journal d'avant
s'arrête net (pas de fin normale), le tableau de bord propose d'envoyer ce journal."""

import os
import time

import app
import desktop

DEBUT = "Python 3.12.8 · win32\n" + "  Ligne de la course qui tourne normalement.\n" * 20


def _journal(tmp_path, fin="", age=60.0):
    f = tmp_path / "journal.txt"
    f.write_text(DEBUT + fin, encoding="utf-8")
    t = time.time() - age
    os.utime(f, (t, t))
    return f


def test_arret_net_c_est_un_plantage(tmp_path):
    r = app.previous_crash(_journal(tmp_path, "  Spotter : voiture à gauche.\n"))
    assert r and r["when"] and not r["fatal"]


def test_fins_normales(tmp_path):
    for fin in (
        "  Arrêt demandé depuis le tableau de bord.\n",
        "  Arrêt demandé depuis l'icône.\n",
        "  Fenêtre fermée : arrêt d'Apex Radio.\n",
        "  Fin normale d'Apex : Windows s'arrête.\n",
        "  Mise à jour : installation de v1.5.8 lancée, Apex se ferme.\n",
    ):
        assert app.previous_crash(_journal(tmp_path, fin)) is None, fin


def test_fin_normale_meme_apres_une_exception_attrapee(tmp_path):
    # sous Windows, faulthandler écrit aussi des exceptions que la bibliothèque rattrape ensuite
    fin = "Windows fatal exception: access violation\n\nThread 0x1 (most recent call first):\n  Arrêt demandé depuis le tableau de bord.\n"
    assert app.previous_crash(_journal(tmp_path, fin)) is None


def test_plantage_ecrit_par_faulthandler(tmp_path):
    fin = "Windows fatal exception: access violation\n\nCurrent thread 0x0000 (most recent call first):\n  File \"voice.py\"\n"
    r = app.previous_crash(_journal(tmp_path, fin), boot=time.time())
    assert r and r["fatal"]  # même si le PC a redémarré depuis


def test_pc_redemarre_ou_apex_mis_a_jour_depuis(tmp_path):
    f = _journal(tmp_path, "  Spotter : voiture à gauche.\n", age=3600)
    assert app.previous_crash(f, boot=time.time() - 60) is None  # le PC a été éteint avec Apex ouvert
    assert app.previous_crash(f, updated=time.time() - 60) is None  # l'installateur a fermé l'ancienne version
    assert app.previous_crash(f, boot=time.time() - 7200, updated=time.time() - 7200)


def test_journal_vide_ou_absent(tmp_path):
    f = tmp_path / "journal.txt"
    assert app.previous_crash(f) is None
    f.write_text("Python 3.12\n", encoding="utf-8")
    assert app.previous_crash(f) is None


def test_lancement_garde_le_journal_et_propose_de_l_envoyer(tmp_path, monkeypatch):
    local, journaux = tmp_path / "local", tmp_path / "journaux"
    local.mkdir()
    _journal(local, "  Spotter : voiture à gauche.\n")
    monkeypatch.setattr(app, "LOCAL", local)
    monkeypatch.setattr(app, "JOURNAUX", journaux)
    monkeypatch.setattr(app, "_session_start", lambda: None)
    monkeypatch.setattr(app, "_installed_time", lambda: time.time() - 86400)
    monkeypatch.setattr(app, "CRASH_INFO", None)
    app.keep_previous_journal()
    assert app.CRASH_INFO and os.path.exists(app.CRASH_INFO["path"])
    assert app.CRASH_INFO["path"].startswith(str(journaux))
    app.hide_crash()
    assert app.CRASH_INFO is None


def test_arret_de_windows_ne_retient_pas_le_pc(monkeypatch, capsys):
    """La fenêtre cachée dans la barre des tâches ne doit pas empêcher l'arrêt du PC, et le journal finit proprement."""
    w = desktop.AppWindow("http://localhost:8765", hide_on_close=True)
    timers = []
    monkeypatch.setattr(desktop.threading, "Timer", lambda *a, **k: timers.append(a) or type("T", (), {"start": lambda self: None})())
    monkeypatch.setattr(desktop, "windows_shutting_down", lambda: True)
    assert w._closing() is True and timers
    assert "Fin normale d'Apex" in capsys.readouterr().out


def test_heures_de_windows_sans_windows():
    assert app._session_start() is None and app._boot_time() is None  # la CI tourne sous Linux
