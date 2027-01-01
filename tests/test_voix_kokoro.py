"""Voix anglaises Kokoro (Apache 2.0) et effet radio réglable."""

import json
from pathlib import Path

import voice


def test_catalogue_et_fichiers():
    ids = {v["id"] for v in voice.catalog("en")}
    assert {"michael", "emma", "lj"} <= ids
    onnx, voices = voice.Voice._files("emma")
    assert onnx.name == "kokoro-v1.0.onnx" and voices.name == "voices-v1.0.bin"
    assert voice.Voice._files("siwis")[1].name.endswith(".onnx.json")


def test_vocabulaire_kokoro_livre_avec_l_appli():
    v = json.loads((Path(voice.__file__).parent / "kokoro_vocab.json").read_text(encoding="utf-8"))
    assert len(v) > 100 and v[" "] == 16 and "ˈ" in v


def test_effet_radio_a_la_frequence_de_kokoro():
    import numpy as np

    pcm = (np.sin(np.arange(24000) / 10) * 8000).astype(np.int16).tobytes()
    out = voice._radio(pcm, voice.KOKORO_RATE, 1.3)
    assert len(out) > len(pcm)  # clics de micro ajoutés
