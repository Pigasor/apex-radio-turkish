"""23/12 (Laurent, tuto) : grosses chutes d'images/s dès qu'il parlait, « reparle » compris « Répare-le »."""

import i18n
import questions
from quickcmd import PHRASES
from radio import GameFirst
from strategy import Plan
from telemetry import Snapshot


def test_phrases_du_tuto_en_commandes_rapides():
    # comprises par le petit moteur (~0,1 s) : plus de grande reconnaissance (plusieurs secondes de processeur)
    for p in (
        "radio check",
        "quelle météo",
        "silence",
        "reparle",
        "quelle position",
        "mon dernier tour",
        "température des freins",
        "est-ce qu'il va pleuvoir",
        "état de la voiture",
        "prépare-moi l'arrêt",
        "température des pneus",  # 29/12 (joueur : -100 images/s sur ces deux-là)
        "mon meilleur chrono",
    ):
        assert p in PHRASES["fr"], p
    assert len(set(PHRASES["fr"])) == len(PHRASES["fr"]) and len(set(PHRASES["en"])) == len(PHRASES["en"])


def test_commandes_rapides_comprises():
    """Chaque phrase rapide ajoutée le 23/12 a une vraie réponse (pas « je n'ai pas compris »)."""
    i18n.set_lang("fr")

    class V:
        quiet = False

    questions.VOICE = V()  # « silence » / « reparle » parlent à la voix
    s = Snapshot()
    s.connected = s.on_track = True
    for p in PHRASES["fr"][PHRASES["fr"].index("radio check") :]:
        r = questions.answer(p, s, Plan())
        assert "pas compris" not in r and "Pas compris" not in r, (p, r)


def test_repare_le_veut_dire_reparle():
    class V:
        quiet = True

    questions.VOICE = V()
    i18n.set_lang("fr")
    for t in ("Repare-le.", "Répare le.", "reparle"):
        assert "toutes les infos" in questions.command(t), t
        assert not questions.VOICE.quiet
        questions.VOICE.quiet = True
    assert questions.command("répare la carrosserie") is None  # un vrai ordre de réparation reste un ordre


def test_priorite_du_jeu_sans_windows():
    with GameFirst() as g:  # hors Windows : rien ne change, et pas d'erreur
        assert g.h is None
