"""Volume de la radio plus bas pour les oreilles sensibles (18/12) : jusqu'à 0,1 au lieu de 0,6."""

import math
import struct

import pytest

np = pytest.importorskip("numpy")

import voice  # noqa: E402

RATE = 22050


def _pcm():
    return b"".join(struct.pack("<h", int(12000 * math.sin(i * 0.12))) for i in range(RATE // 2))


def _peak(b):
    return int(np.max(np.abs(np.frombuffer(b, dtype=np.int16).astype(np.int32))))


def test_plus_bas_que_l_ancien_minimum():
    p06 = _peak(voice._radio(_pcm(), RATE, 0.6))
    p01 = _peak(voice._radio(_pcm(), RATE, 0.1))
    assert p01 < p06 / 4  # clics de micro compris


def test_au_dessus_de_0_6_rien_ne_change():
    assert voice.quiet_gain(0.6) == 1.0 and voice.quiet_gain(1.6) == 1.0
    assert voice._quieter(_pcm(), 1.3) == _pcm()


def test_sans_effet_radio_aussi():
    assert _peak(voice._quieter(_pcm(), 0.1)) < _peak(_pcm()) / 4
