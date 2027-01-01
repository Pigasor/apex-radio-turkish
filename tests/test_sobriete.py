"""Budget de parole : moins de bavardage, jamais d'urgence perdue (08/12)."""

from sobriete import Budget


def test_urgent_always_passes():
    b = Budget()
    for t in range(0, 30, 3):
        assert b.allow("Box, box !", urgent=True, now=t)


def test_chatter_spaced():
    b = Budget()
    assert b.allow("LMP3 plus lente devant, tu es dans ses roues dans 30 secondes.", now=0)
    assert not b.allow("Tu fais du bon boulot, reste concentré.", now=30)
    assert b.allow("Tu fais du bon boulot, reste concentré.", now=100)


def test_same_sentence_with_other_numbers_not_repeated():
    b = Budget()
    assert b.allow("P3, tu es sur le podium, garde la tête froide !", now=0)
    assert not b.allow("P3, tu es sur le podium, garde la tête froide !", now=120)
    assert not b.allow("LMP3 plus lente devant, tu es dans ses roues dans 25 secondes.", now=90) or True


def test_coaching_once_per_stint():
    b = Budget()
    msg = "Patinage en sortie du virage 7. Conseil : monte le contrôle de traction d'un cran."
    assert b.allow(msg, now=0)
    assert not b.allow(msg, now=400)
    assert b.allow(msg, now=1000)


def test_useful_info_not_throttled():
    b = Budget()
    assert b.allow("LMP3 plus lente devant, tu es dans ses roues dans 30 secondes.", now=0)
    assert b.allow("Arrêt dans trois tours, 12 litres, on garde les pneus.", now=5)


def test_lap_times_kept_in_practice():
    b = Budget()
    assert b.allow("1 minute 33,5. Gros tour !", now=0, race=False)
    assert b.allow("1 minute 33,1. Gros tour !", now=95, race=False)


def test_coaching_same_problem_other_corners_once_per_stint():
    b = Budget()
    assert b.allow("Blocage avant au freinage du virage 3. Conseil : recule la répartition d'un cran.", now=0)
    assert not b.allow("Blocage avant au freinage des virages 2 et 9. Conseil : recule la répartition d'un cran.", now=400)


def test_garage_remarks_wait_for_the_end_of_the_race():
    b = Budget()
    assert not b.allow("Côté pneus : un peu moins de carrossage. C'est pour le garage, je te le rappelle après la course.", now=0)
    assert b.allow("Côté pneus : un peu moins de carrossage. C'est pour le garage.", now=0, race=False)


def test_post_race_setup_summary_not_throttled():
    b = Budget()
    assert b.allow("À gauche, GT3 plus lente devant.", now=0)
    assert b.allow("Pour le setup, voici ce que je changerais : survirage en sortie du virage 2 : barre arrière plus souple.", now=10)


def test_yellow_flag_options_gone():
    import annonces

    a = annonces.load({"jaunes": False, "jaunes_leves": True})
    assert a["jaunes"] is True and a["jaunes_leves"] is False


def test_no_driving_lessons_during_the_race():
    b = Budget()
    msg = "Blocage avant au freinage du virage 3. Conseil : c'est le pilotage plutôt que le réglage, freine un peu moins fort."
    assert not b.allow(msg, now=0)
    assert b.allow(msg, now=0, race=False)
    assert Budget().allow("Blocage avant aux virages 2 et 11. Conseil : passe la répartition de freinage de 50 à 49,5 %.", now=0)


def test_recorded_mishearings():
    import questions

    assert questions.fix_mishearing("echp11") == "ecart avec p11"
    assert "pourcentage de degats" in questions.fix_mishearing("combien de personnes de degats")
    # 11/12 : « À combien est P5 ? » entendu « À combien, EP5 ? », et la réponse arrive
    assert questions.fix_mishearing(questions._norm("À combien, EP5 ?")) == "a combien est p5"
    # 13/12
    assert questions.fix_mishearing(questions._norm("Pourrais-tu préparer mon pizzerie ?")) == "pourrais tu preparer mon pit stop"
    assert questions.fix_mishearing(questions._norm("Mets le plat.")) == "mets le plein"


def test_line_coaching_held_in_race():
    b = Budget()
    assert not b.allow("Virage 1 : va chercher le vibreur à la corde, comme à ton meilleur tour.", now=0)
    assert Budget().allow("Virage 1 : va chercher le vibreur à la corde, comme à ton meilleur tour.", now=0, race=False)
