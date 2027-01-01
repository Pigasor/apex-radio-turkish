"""Écran d'attente : la liste complète des jeux pris en charge (24/12)."""

import re
from pathlib import Path

import app

HTML = (Path(app.__file__).resolve().parent / "ui" / "index.html").read_text(encoding="utf-8")


def test_l_ecran_d_attente_cite_tous_les_jeux():
    m = re.search(r'<p id="wgames">(.*?)</p>', HTML, re.S)
    assert m
    for name in app.GAME_NAMES.values():
        assert name in m.group(1), name
