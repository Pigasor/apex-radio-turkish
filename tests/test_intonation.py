"""Intonation des voix (24/12) : pauses entre les phrases, débit selon l'urgence, « ! » gardés pour les voix Pocket."""

import numpy as np

import pocket
import voice


def _bip(seconds: float, freq: float = 220.0) -> np.ndarray:
    t = np.arange(int(pocket.SAMPLE_RATE * seconds)) / pocket.SAMPLE_RATE
    return (0.3 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_tempo_plus_rapide_raccourcit_sans_changer_la_hauteur():
    x = _bip(2.0)
    y = pocket.tempo(x, 1.1)
    assert abs(len(y) / len(x) - 1 / 1.1) < 0.03
    assert not np.isnan(y).any()
    # même hauteur : la fréquence dominante ne bouge pas (un simple rééchantillonnage la ferait monter de 10 %)
    f = np.fft.rfftfreq(len(y), 1 / pocket.SAMPLE_RATE)[np.argmax(np.abs(np.fft.rfft(y)))]
    assert abs(f - 220.0) < 3.0
    # même volume
    assert abs(np.sqrt(np.mean(y[2000:-2000] ** 2)) - np.sqrt(np.mean(x**2))) < 0.03


def test_tempo_neutre_et_son_trop_court():
    x = _bip(1.0)
    assert pocket.tempo(x, 1.0) is x
    court = _bip(0.01)
    assert len(pocket.tempo(court, 1.2)) == len(court)


class _FausseVoix(pocket.PocketVoice):
    """Le moteur sans le modèle : chaque phrase « dite » fait 0,1 s de son."""

    def __init__(self):
        class _Mimi:
            def run(self, _out, _feed):
                return [np.full(2400, 0.1, np.float32)]

        self.mimi = _Mimi()

    def chunks(self, text):
        return [p.strip() for p in text.split(".") if p.strip()]

    def latents(self, chunk, after):
        return np.zeros((1, 3, pocket.LATENT), np.float32)


def test_pause_entre_deux_phrases_seulement():
    v = _FausseVoix()
    une = v.synth("Box box.", pause=0.2)
    deux = v.synth("Box box. Ce tour.", pause=0.2)
    assert len(une) == 2400  # pas de silence avant ni après
    assert len(deux) == 2400 + int(0.2 * pocket.SAMPLE_RATE) + 2400
    assert len(v.synth("Box box. Ce tour.", pause=0.0)) == 4800


def test_debit_selon_l_urgence():
    assert voice.debit("À gauche !", spot=True) == voice.FAST
    assert voice.debit("Box, box !", urgent=True) == voice.FAST
    assert voice.debit("Vert, vert, vert ! C'est parti !", urgent=True) == voice.FAST
    # une réponse à ta question est urgente, mais longue : débit normal pour bien la comprendre
    assert voice.debit("Il te reste six tours d'essence, tu peux finir sans t'arrêter.", urgent=True) == 1.0
    assert voice.debit("La pluie arrive dans dix minutes.") == 1.0


def test_points_d_exclamation_gardes_pour_pocket(monkeypatch):
    monkeypatch.setattr(voice, "voice_lang", lambda lang=None: "fr")
    assert voice.spoken("Victoire ! Énorme course, bravo !", exclaim=True) == "Victoire! Énorme course, bravo!"
    assert voice.spoken("À gauche !", exclaim=True) == "À gauche!"
    # Piper et Kokoro : le point, comme avant
    assert voice.spoken("Victoire ! Bravo !") == "Victoire . Bravo ."
