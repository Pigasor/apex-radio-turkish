"""Mots que la voix lit mal : écrits comme on les dit (le texte affiché ne change pas)."""

import voice


def test_bips_se_dit_bip():
    # 23/12 (tuto) : « des bips » était lu « bipse »
    assert voice.speakable_fr("Tu préfères des bips ? Des Bips pour le spotter, un bip.") == (
        "Tu préfères des bip ? Des Bip pour le spotter, un bip."
    )


def test_setup():
    assert voice.speakable_fr("ton setup et tes setups") == "ton sétup et tes sétups"
