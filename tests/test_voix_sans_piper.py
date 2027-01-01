"""22/12 : avec une voix Pocket (ou Kokoro) choisie au démarrage, Piper n'est pas chargé : les phrases doivent sortir."""

import voice


def test_une_voix_kokoro_ou_pocket_suffit():
    v = voice.Voice.__new__(voice.Voice)
    v._piper = None
    assert not v._has_engine()
    v._pocket = object()
    assert v._has_engine()
