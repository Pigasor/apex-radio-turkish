# -*- coding: utf-8 -*-
"""
Apex Radio - application Assetto Corsa (AC1).

Assetto Corsa ne donne, dans sa memoire partagee, que TA voiture. Cette petite application tourne DANS le jeu
(elle connait toutes les voitures) et ecrit leur position dans un fichier que lit Apex Radio :
%LOCALAPPDATA%\\Apex Radio\\ac1_cars.tsv. Ca permet le spotter, les ecarts et le classement.

Ecrite pour le Python 3.3 embarque dans Assetto Corsa : pas de f-string, que des modules de base.
"""

import os
import re
import time

import ac
import acsys

APP_NAME = "ApexRadioAC1"
SEND_EVERY = 0.05  # secondes entre deux ecritures (20 par seconde)
INFO_EVERY = 3.0  # secondes entre deux relectures des noms
VERSION = 1

_win = None
_label = None
_acc = 0.0
_info_t = -99.0
_names = {}
_models = {}
_disp = {}
_root = None
_path = None
_tmp = None
_sent = 0
_last_err = ""
_clock = 0.0


def _setup_path():
    global _path, _tmp
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    folder = os.path.join(base, "Apex Radio")
    if not os.path.isdir(folder):
        os.makedirs(folder)
    _path = os.path.join(folder, "ac1_cars.tsv")
    _tmp = _path + ".tmp"


def _clean(t):
    return str(t).replace("\t", " ").replace("\n", " ").replace("\r", " ").strip()


def _find_root():
    """Dossier d'Assetto Corsa (celui qui contient content/cars)."""
    cands = []
    try:
        cands.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
    except Exception:
        pass
    cands.append(os.getcwd())
    for c in cands:
        if os.path.isdir(os.path.join(c, "content", "cars")):
            return c
    return ""


def _display_name(model):
    """Nom complet d'une voiture (« Mercedes-AMG GT3 »), lu dans content/cars/<modele>/ui/ui_car.json."""
    global _root
    if model in _disp:
        return _disp[model]
    name = ""
    try:
        if _root is None:
            _root = _find_root()
        if _root and model:
            path = os.path.join(_root, "content", "cars", model, "ui", "ui_car.json")
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read(4000)
            m = re.search(r'"name"\s*:\s*"((?:[^"\\]|\\.)*)"', txt)
            if m:
                name = m.group(1)
                if "\\" in name:
                    try:
                        import json

                        name = json.loads('"' + name + '"')
                    except Exception:
                        pass
    except Exception:
        name = ""
    _disp[model] = _clean(name)
    return _disp[model]


def _num(fn, default=0):
    try:
        return fn()
    except Exception:
        return default


def _refresh_names(n):
    for i in range(n):
        _names[i] = _clean(_num(lambda: ac.getDriverName(i), ""))
        _models[i] = _clean(_num(lambda: ac.getCarName(i), ""))


def _gather():
    n = ac.getCarsCount()
    now = time.time()
    global _info_t
    if now - _info_t > INFO_EVERY or len(_names) != n:
        _info_t = now
        _refresh_names(n)
    rows = []
    for i in range(n):
        pos = _num(lambda: ac.getCarState(i, acsys.CS.WorldPosition), (0.0, 0.0, 0.0))
        if not pos or (pos[0] == 0 and pos[1] == 0 and pos[2] == 0):
            continue
        spd = _num(lambda: ac.getCarState(i, acsys.CS.SpeedMS), 0.0)
        spl = _num(lambda: ac.getCarState(i, acsys.CS.NormalizedSplinePosition), 0.0)
        laps = _num(lambda: ac.getCarState(i, acsys.CS.LapCount), 0)
        best = _num(lambda: ac.getCarState(i, acsys.CS.BestLap), 0)
        last = _num(lambda: ac.getCarState(i, acsys.CS.LastLap), 0)
        pit = 1 if _num(lambda: ac.isCarInPitlane(i), 0) else 0
        lb = _num(lambda: ac.getCarLeaderboardPosition(i), 0)
        rows.append(
            "%d\t%.2f\t%.2f\t%.2f\t%.5f\t%d\t%d\t%d\t%d\t%d\t%s\t%s\t%s"
            % (
                i,
                pos[0],
                pos[2],
                spd,
                spl,
                int(laps),
                pit,
                int(lb),
                int(best),
                int(last),
                _names.get(i, ""),
                _models.get(i, ""),
                _display_name(_models.get(i, "")),
            )
        )
    return n, rows


def _write(n, rows):
    head = "APEXAC1\t%d\t%.3f\t%d" % (VERSION, time.time(), n)
    with open(_tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "\n" + "\n".join(rows) + "\nEND\n")
    os.replace(_tmp, _path)  # remplacement d'un coup : Apex Radio ne lit jamais un fichier a moitie ecrit


def _show(text):
    try:
        ac.setText(_label, text)
    except Exception:
        pass


def _error(e):
    global _last_err
    msg = "%s: %s" % (type(e).__name__, e)
    if msg != _last_err:
        _last_err = msg
        try:
            ac.log("[ApexRadioAC1] " + msg)
        except Exception:
            pass
        _show("Erreur (voir py_log.txt)")


def acMain(ac_version):
    global _win, _label
    _win = ac.newApp(APP_NAME)
    ac.setTitle(_win, "Apex Radio")
    ac.setSize(_win, 190, 60)
    _label = ac.addLabel(_win, "Demarrage...")
    ac.setPosition(_label, 10, 32)
    try:
        _setup_path()
        ac.log("[ApexRadioAC1] ecrit dans " + _path)
    except Exception as e:
        _error(e)
    return APP_NAME


def acUpdate(deltaT):
    global _acc, _sent, _clock
    _acc += deltaT
    if _acc < SEND_EVERY or _path is None:
        return
    _acc = 0.0
    try:
        n, rows = _gather()
        _write(n, rows)
        _sent += 1
        if time.time() - _clock > 1.0:
            _clock = time.time()
            _show("OK : %d voitures" % len(rows))
    except Exception as e:
        _error(e)


def acShutdown():
    try:
        if _path and os.path.exists(_path):
            os.remove(_path)  # plus de jeu : plus de voitures (Apex Radio repasse en mode seul)
    except Exception:
        pass
