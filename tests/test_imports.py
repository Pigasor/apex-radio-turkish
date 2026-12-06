"""Smoke test: every app module imports without the game, a microphone or Windows.

Heavy libraries (Piper, faster-whisper, Vosk, WebView, pystray) are imported lazily inside functions, so this runs
on a Linux CI runner without them. A module that starts importing one at top level fails here.
"""

import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULES = sorted(p.stem for p in ROOT.glob("*.py"))


def test_modules_found():
    assert "app" in MODULES and len(MODULES) > 30


@pytest.mark.parametrize("name", MODULES)
def test_import(name):
    importlib.import_module(name)
