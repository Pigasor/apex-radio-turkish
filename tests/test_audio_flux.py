"""23/12 : Apex se fermait d'un coup, sans message, quand le pilote appuyait sur le bouton radio pendant que l'ingé
parlait. Le bip du micro (sd.play) fermait le flux de la voix au moment où la voix l'arrêtait elle-même (sd.stop) :
deux fils sur le même flux PortAudio. Chaque son a maintenant son propre flux."""

import io
import re
import sys
import threading
import time
import types
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


class _Stop(Exception):
    pass


class FakeStream:
    log: list = []

    def __init__(self, samplerate, channels, dtype, device=None, latency=None, callback=None, finished_callback=None):
        self.cb, self.fin, self.channels = callback, finished_callback, channels
        self.halt = threading.Event()
        FakeStream.log.append(("open", channels, device, latency))

    def start(self):
        FakeStream.log.append(("start",))

        def run():
            out = np.zeros((256, self.channels), "float32")
            while not self.halt.is_set():
                try:
                    self.cb(out, 256, None, None)
                except _Stop:
                    break
                time.sleep(0.002)
            self.fin()

        threading.Thread(target=run, daemon=True).start()

    def abort(self):
        FakeStream.log.append(("abort",))
        self.halt.set()

    def close(self):
        FakeStream.log.append(("close",))
        self.halt.set()


def _fake_sd(monkeypatch):
    def interdit(*a, **k):
        raise AssertionError("le flux global de sounddevice (sd.play / sd.stop) ne doit plus servir")

    sd = types.SimpleNamespace(OutputStream=FakeStream, CallbackStop=_Stop, play=interdit, stop=interdit, wait=interdit)
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    FakeStream.log = []
    return sd


def test_son_joue_en_entier_dans_son_propre_flux(monkeypatch):
    import voice

    _fake_sd(monkeypatch)
    assert voice.play_stream(np.zeros(2560, "float32"), 25600, 3, latency="low") is True
    kinds = [e[0] for e in FakeStream.log]
    assert kinds == ["open", "start", "close"]  # fini tout seul : pas de coupure, flux fermé
    assert FakeStream.log[0] == ("open", 1, 3, "low")


def test_son_coupe_tout_de_suite(monkeypatch):
    import voice

    _fake_sd(monkeypatch)
    t = time.monotonic()
    assert voice.play_stream(np.zeros((25600, 2), "float32"), 25600, None, stop=lambda: True) is False
    assert time.monotonic() - t < 0.5  # une seconde de son, coupée aussitôt
    assert [e[0] for e in FakeStream.log] == ["open", "start", "abort", "close"]


def test_voix_coupee_par_le_pilote(monkeypatch, capsys):
    import voice

    _fake_sd(monkeypatch)
    v = voice.Voice.__new__(voice.Voice)
    v._hush, v._cut, v._busy = threading.Event(), threading.Event(), "info"
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(np.zeros(22050, "<i2").tobytes())
    v._hush.set()  # le pilote appuie sur le bouton radio
    assert v._play_device(buf.getvalue(), 2) is True
    assert "coupée par le pilote" in capsys.readouterr().out
    assert ("abort",) in FakeStream.log and FakeStream.log[-1] == ("close",)


def test_plus_de_flux_global_partage():
    for name in ("voice.py", "radio.py"):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert not re.search(r"\bsd\.(play|stop|wait)\(", src), name
