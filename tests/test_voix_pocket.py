"""21/12 : voix Pocket (Estelle, Paul) à la place de Jessica et Pierre."""

import pocket
import voice


def test_texte_prepare_comme_pocket_tts():
    assert pocket.prepare("box box, ce tour") == ("Box box, ce tour.", 3)
    assert pocket.prepare("« Libre » : vas-y") == ("Libre , vas-y.", 3)
    assert pocket.prepare("Il te reste six tours d'essence, on rentre au prochain passage")[1] == 1
    assert pocket.prepare("Victoire !")[0] == "Victoire !"


def test_migration_des_voix_retirees():
    c = {"fr": "jessica", "en": "lj"}
    assert voice.migrate_choice(c) == ("Jessica", "Estelle") and c["fr"] == "estelle"
    assert voice.migrate_choice(c) is None  # déjà fait
    c = {"fr": "pierre"}
    assert voice.migrate_choice(c) == ("Pierre", "Paul") and c["fr"] == "paul"
    c = {"fr": "siwis"}
    assert voice.migrate_choice(c) is None and c["fr"] == "siwis"


def test_fichiers_pocket():
    f = voice.Voice._files("paul")
    assert f[0].name == "flow_main_int8.onnx" and f[1].name == "paul.npz" and f[1].parent.name == "voix"
    assert f[0].parent == voice.Voice._files("estelle")[0].parent  # un seul modèle pour les deux voix
    assert voice.DEFAULT["fr"] == "estelle"
    ids = {v["id"] for v in voice.catalog("fr")}
    assert {"estelle", "paul", "siwis"} <= ids and not {"jessica", "pierre"} & ids


def test_chiffres_et_sigles_en_lettres():
    """21/12 (1er essai en jeu) : le modèle lit mal les chiffres (« 39 % » -> « par le 300 ») et les sigles."""
    assert pocket.number_fr(39) == "trente-neuf"
    assert pocket.number_fr(71) == "soixante-et-onze"
    assert pocket.number_fr(80) == "quatre-vingts"
    assert pocket.number_fr(94) == "quatre-vingt-quatorze"
    assert pocket.number_fr(200) == "deux-cents"
    assert pocket.number_fr(1500) == "mille-cinq-cents"
    assert pocket.words_fr("Aéro à 39 pour cent, 3,05 litres") == "Aéro à trente-neuf pour cent, trois virgule zéro cinq litres"
    assert pocket.words_fr("Il te reste 1 tour.") == "Il te reste un tour."
    assert pocket.words_fr("version WEC, P 3") == "version ouèc, pé trois"
    assert pocket.words_fr("L'arrière gauche") == "L'arrière gauche"


def test_phrases_courtes_rallongees_pour_pocket():
    import pocket

    assert pocket.smooth_fr("Radio active.") == "La radio est active."
    assert pocket.smooth_fr("Laurent, contact, dégâts légers.") == "Laurent, petit contact, quelques dégâts légers."
    assert pocket.smooth_fr("Pour info. Personne perd une place, P11.") == "Pour info. Personne perd une place, il est onzième."
    assert pocket.smooth_fr("Tu es en GT3.") == "Tu roules en GT3 aujourd'hui."
    # les phrases longues ne bougent pas
    long = "Tu es en LMP2, version WEC. Charge bien un setup fait pour la LMP2 WEC."
    assert pocket.smooth_fr(long) == long
    assert [pocket.ordinal_fr(n) for n in (1, 5, 9, 21)] == ["premier", "cinquième", "neuvième", "vingt-et-unième"]


def test_phrases_completes_pour_pocket():
    """23/12 : le style télégraphique (« Stand réglé : … », « tu es P8 ») était souvent mal prononcé par Estelle et Paul."""
    import pocket

    f = pocket.smooth_fr
    assert f("Attention, pneus froids et freins froids. Doucement au premier freinage.") == (
        "Attention, les pneus et les freins sont froids. Doucement au premier freinage."
    )
    assert f("Attention, freins froids. Freine plus tôt les premiers virages.") == (
        "Attention, les freins sont froids. Freine plus tôt dans les premiers virages."
    )
    assert f("Attention, pneus froids. Fais-les monter en température avant d'attaquer.").startswith("Attention, les pneus sont froids.")
    assert (
        f("Tour invalidé au virage 12. Attention aux limites de piste.")
        == "Ton tour est invalidé au virage 12. Attention aux limites de piste."
    )
    assert f("Tour invalidé, attention aux limites de piste.") == "Ton tour est invalidé, attention aux limites de piste."
    assert f("Stand réglé : réservoir à 53 litres, 4 pneus neufs.") == "Le stand est réglé : réservoir à 53 litres, 4 pneus neufs."
    assert (
        f("Setup course mis à jour, version 8. Recharge-le au garage.")
        == "Le setup course est mis à jour, version 8. Recharge-le au garage."
    )
    # positions : en toutes lettres
    assert f("Premier tour bouclé, tu es P10.") == "Premier tour bouclé, tu es dixième."
    assert f("Une place de plus, tu es P8. Bien joué !") == "Une place de plus, tu es huitième. Bien joué !"
    assert f("Le leader, Mateos, est aux stands. Tu es P3.") == "Le leader, Mateos, est aux stands. Tu es troisième."
    assert f("Mateos est maintenant P1.") == "Mateos est maintenant en tête."
    assert f("Tu es P1 dans ta catégorie.") == "Tu es en tête de ta catégorie."
    assert f("Personne gagne une place, P1.") == "Personne gagne une place, il est en tête."
    assert (
        f("Mode équipier : c'est Paul qui roule, P7 dans sa catégorie.")
        == "Mode équipier : c'est Paul qui roule, septième dans sa catégorie."
    )
    assert f("P5 Hessdoerfer arrive pour te prendre un tour, 5 secondes derrière.") == (
        "Le cinquième, Hessdoerfer, arrive pour te prendre un tour, 5 secondes derrière."
    )
    assert (
        f("P5 arrive pour te prendre un tour, 5 secondes derrière.") == "Le cinquième arrive pour te prendre un tour, 5 secondes derrière."
    )
    assert f("P3, tu es sur le podium, garde la tête froide !") == "Troisième, tu es sur le podium, garde la tête froide !"
    assert f("TC Cut passé sur 3, je réévalue.") == "TC Cut passé sur 3, je regarde ce que ça donne."
    assert f("Tes pneus ont 12 tours. Reste dehors.") == "Tes pneus ont 12 tours. Tu restes en piste."
    assert f("Stands ouverts. Il reste 12 tours.") == "Les stands sont ouverts. Il reste 12 tours."
    assert f("Limiteur !") == "Mets le limiteur !"
    assert f("Limiteur, tu vas prendre une pénalité !") == "Mets le limiteur, tu vas prendre une pénalité !"
    # spotter : mesuré sur 6 essais par phrase et par voix
    assert [f(t) for t in ("À gauche !", "À droite !", "Deux à gauche !", "Deux à droite !")] == [
        "À ta gauche !",
        "À ta droite !",
        "Deux sur ta gauche !",
        "Deux sur ta droite !",
    ]
    # rien ne change ailleurs
    for t in (
        "C'est libre !",
        "Des deux côtés !",
        "Jaune devant !",
        "Le stand est réglé.",
        "Pneus froids : 34 degrés.",
        "Tu es P2 : bien joué.".replace("P2", "deuxième"),
    ):
        assert f(t) == t


def test_pseudo_en_capitales_lu_pas_epele():
    import pocket

    assert pocket.words_fr("PAUL Personne au volant") == "Paul Personne au volant"
    assert "èl èm" in pocket.words_fr("ELMS")


def test_spotter_avec_la_voix_de_l_inge(tmp_path, monkeypatch):
    """23/12 au soir (Laurent) : « la voix du spotter en raccord avec la voix de l'ingénieur » (plus de Siwis à part)."""
    import voice

    v = voice.Voice.__new__(voice.Voice)
    v._spot_cache, v.volume, v.loaded = {}, 1.0, ("fr", "estelle")
    monkeypatch.setattr(voice, "voice_lang", lambda: "fr")
    used = []
    v._render_piper = lambda text, piper=None, speaker=None: used.append("piper") or b"s"
    v._render_pocket = lambda text, rate=1.0: used.append("pocket") or b"p"
    v._pocket = object()
    assert v._wav("À gauche !", True) == b"p"
    assert v._wav("Box, box !", False) == b"p"
    assert used == ["pocket", "pocket"]
    assert not hasattr(v, "_spot_voice")


def test_phrases_completes_bien_envoyees_a_pocket(monkeypatch):
    """23/12 : smooth_fr passait après spoken() (« ! » -> « . », « P10 » -> « P 10 ») : les règles avec « ! » ou une
    position ne servaient jamais. On vérifie le texte vraiment envoyé à la voix."""
    import voice

    v = voice.Voice.__new__(voice.Voice)
    v._spot_cache, v.volume, v.loaded = {}, 1.0, ("fr", "estelle")
    monkeypatch.setattr(voice, "voice_lang", lambda: "fr")
    monkeypatch.setattr(voice, "RADIO_EFFECT", False)
    sent = []

    class FakePocket:
        def synth(self, text, rate=1.0, pause=0.2):
            import numpy as np

            sent.append(text)
            return np.zeros(10, np.int16)

    v._pocket = FakePocket()
    v._wav("Premier tour bouclé, tu es P10.", False)
    v._wav("Box, box !", False)
    v._wav("Stand réglé : réservoir à 53 litres.", False)
    assert "dixième" in sent[0] and "P 10" not in sent[0] and "P10" not in sent[0]
    assert "tu rentres" in sent[1]
    assert sent[2].startswith("Le stand est réglé")


def test_setup_et_debrief_bien_dits_par_pocket():
    """24/12 (tuto, Laurent) : Estelle disait mal « setup » (compris « CETUP ») et « débrief »."""
    import pocket
    import voice

    t = pocket.words_fr(voice.speakable_fr("Ouvre l'atelier setup, tes setups. Débrief et débriefs."))
    assert t == "Ouvre l'atelier sètteupe, tes sètteupes. débrife et débrifes."
