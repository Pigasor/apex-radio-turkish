"""28/12 (un testeur) : « Paul -> George, il prend la voix féminine » : la voix du pack n'avait pas pu être téléchargée."""

import threading

import voice


def test_echec_de_telechargement_garde_la_voix(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "MODELS", tmp_path)

    def boom(*a, **k):
        raise OSError("404")

    monkeypatch.setattr(voice, "_download", boom)
    v = voice.Voice.__new__(voice.Voice)
    v.loaded, v.downloading, v._piper, v._pocket = ("fr", "paul"), None, None, object()
    dit = []
    v.say = lambda t, **k: dit.append(t)
    monkeypatch.setitem(voice.CHOICE, "fr", "george")
    t = threading.Thread(target=v._fetch, args=("george",))
    t.start()
    t.join()
    assert voice.CHOICE["fr"] == "paul"
    assert v.loaded == ("fr", "paul")
    assert dit and "George" in dit[0] and "garde" in dit[0]
