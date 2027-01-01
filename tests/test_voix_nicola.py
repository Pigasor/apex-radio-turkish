"""28/12 : un joueur italien n'avait que la voix de femme Paola ; Nicola (Kokoro) ajoute une voix d'homme."""

import voice


def test_nicola_italien_homme():
    lang, model, folder, speaker, shown, femme, _ = voice.VOICES["nicola"]
    assert (lang, folder, speaker, femme) == ("it", voice.KOKORO, "im_nicola", False)
    assert shown.startswith("Nicola")


def test_langue_kokoro_selon_la_voix():
    assert voice.KOKORO_LANG["i"] == "it"
    assert voice.KOKORO_LANG["a"] == "en-us"
    assert voice.KOKORO_LANG["b"] == "en-gb-x-rp"


def test_italien_a_une_voix_homme_et_femme():
    it = [v for v in voice.VOICES.values() if v[0] == "it"]
    assert any(v[5] for v in it) and any(not v[5] for v in it)
