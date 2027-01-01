"""23/12 (Laurent) : Estelle sans effet radio, « on ne l'entend pas beaucoup »."""

import numpy as np

import voice


def _pcm(amp):
    t = np.arange(24000) / 24000.0
    x = amp * np.sin(2 * np.pi * 220 * t) * (0.3 + 0.7 * (t % 0.5 < 0.25))  # syllabes fortes / faibles
    return (x * 32767).astype(np.int16).tobytes()


def _rms(b):
    x = np.frombuffer(b, dtype=np.int16).astype(np.float32) / 32768.0
    return float(np.sqrt(np.mean(x * x))), float(np.max(np.abs(x)))


def test_pocket_plus_fort_sans_effet_radio():
    raw = _pcm(0.25)  # Pocket sort bas
    r0, _ = _rms(raw)
    r1, p1 = _rms(voice._louder(raw, 1.6))
    assert r1 > 3 * r0 and p1 <= 0.98  # bien plus fort, sans saturer
    r2, _ = _rms(voice._louder(raw, 1.0))
    r3, _ = _rms(voice._louder(raw, 0.3))
    assert r1 > r2 > r3  # le réglage de volume compte toujours (et baisse franchement sous 0,6)
    assert voice._louder(b"\x00\x00" * 100, 1.6) == b"\x00\x00" * 100  # silence : inchangé
