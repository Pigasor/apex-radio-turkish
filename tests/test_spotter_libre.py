"""15/12 : plusieurs voitures qui doublent à la suite -> un seul « libre », à la fin."""

import alerts


class V:
    def __init__(self):
        self.dit = []

    def say(self, m, spot=False):
        self.dit.append(m)


def test_pas_de_libre_entre_deux_voitures():
    v = V()
    sp = alerts.Spotter(v)
    t = 0.0
    sp._set(True, False, t)  # 1re voiture à gauche
    t += 2
    sp._set(False, False, t)  # partie
    t += 0.5
    sp._set(False, False, t)
    t += 0.2
    sp._set(True, False, t)  # 2e voiture, avant la fin du délai : pas de « libre »
    t += 2
    sp._set(False, False, t)
    for _ in range(30):
        t += 0.05
        sp._set(False, False, t)
    assert v.dit == ["À gauche !", "C'est libre !"]


def test_libre_quand_plus_personne():
    v = V()
    sp = alerts.Spotter(v)
    sp._set(False, True, 0.0)
    sp._set(False, False, 3.0)
    sp._set(False, False, 3.2)
    assert v.dit == ["À droite !"]
    sp._set(False, False, 3.5)  # 29/12 (Laurent) : « libre » plus tôt, 0,4 s après (avant : 1 s)
    assert v.dit == ["À droite !", "C'est libre !"]


def test_pas_de_libre_apres_depassement_rapide():
    """15/12 (Laurent) : encore trop de « libre ». Une voiture à côté 1 s (dépassement rapide) : pas de « libre »."""
    v = V()
    sp = alerts.Spotter(v)
    sp._set(True, False, 0.0)
    for k in range(1, 40):
        sp._set(False, False, 1.0 + k * 0.1)
    assert v.dit == ["À gauche !"]
    v.dit.clear()
    sp._set(True, True, 20.0)  # des deux côtés, même court : « libre » à la fin
    for k in range(1, 40):
        sp._set(False, False, 21.0 + k * 0.1)
    assert v.dit == ["Des deux côtés !", "C'est libre !"]


def test_spotter_en_bips():
    """17/12 : au choix, des bips du côté de la voiture au lieu de la voix."""
    import annonces
    import voice

    class VB(V):
        def __init__(self):
            super().__init__()
            self.bips = []

        def spot_beep(self, side):
            self.bips.append(side)

    annonces.load({"spotter_son": "bips"})
    try:
        v = VB()
        sp = alerts.Spotter(v)
        sp._set(True, False, 0.0)
        sp._set(True, True, 1.0)
        assert v.bips == ["left", "both"] and v.dit == []
    finally:
        annonces.load(None)
    pcm = voice.beep_pcm("left", 8000)
    assert pcm.shape[1] == 2 and abs(pcm[:, 0]).max() > 0.1 and abs(pcm[:, 1]).max() == 0
    assert abs(voice.beep_pcm("right", 8000)[:, 0]).max() == 0


def test_bips_deux_voitures_du_meme_cote():
    # iRacing : « deux à gauche » = 3 bips à gauche, rien à droite
    import voice

    deux, une = voice.beep_pcm("left2", 8000), voice.beep_pcm("left", 8000)
    assert abs(deux[:, 1]).max() == 0 and abs(deux[:, 0]).max() > 0
    assert len(deux) > len(une)
