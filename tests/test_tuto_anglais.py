"""27/12 : journal d'un joueur anglophone, le tuto restait bloqué sur l'arrêt aux stands."""

import re

import decouverte as d


def _ok(text: str, n: int) -> bool:
    return bool(re.search(d.INTENTS[n], d._norm(text)))


def test_arret_en_anglais():
    for t in ("Set the pit menu.", "pit stop.", "Set a pit stop.", "Set the pit main.", "prepare the pit stop"):
        assert _ok(t, 14), t


def test_pneus_pour_l_arret_en_anglais():
    for t in ("Change the wet tire.", "fit the wet tyres", "keep the tyres", "change only the two fronts"):
        assert _ok(t, 30), t


def test_francais_toujours_compris():
    assert _ok("prépare-moi l'arrêt", 14)
    assert _ok("mets les pneus pluie", 30)
    assert not _ok("quelle position", 14)
