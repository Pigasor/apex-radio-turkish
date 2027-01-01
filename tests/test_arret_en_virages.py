"""Voiture arrêtée : dite en virages par rapport à toi (« dans 2 virages ») plutôt que par son numéro."""

from types import SimpleNamespace as NS

import cornernames
import i18n
import incidents

CORNERS = [{"id": 1, "start": 0.10, "end": 0.15}, {"id": 2, "start": 0.30, "end": 0.35}, {"id": 3, "start": 0.50, "end": 0.55}]


class Beh:
    map = NS(corners=lambda: CORNERS)

    def corner_at(self, f, ahead=0.0):
        for c in CORNERS:
            if c["start"] - ahead <= f < c["end"]:
                return c["id"]
        return None


def _inc():
    i18n.set_lang("fr")
    cornernames.ACTIVE.clear()
    return incidents.Incidents(Beh())


def test_au_prochain_virage():
    assert _inc()._rel(0.05, 0.12) == "au prochain virage"


def test_dans_deux_virages():
    assert _inc()._rel(0.05, 0.32) == "dans 2 virages"
    assert _inc()._rel(0.12, 0.32) == "au prochain virage"  # tu es dans le virage 1 : il ne compte plus


def test_au_freinage_du_virage_suivant():
    assert _inc()._rel(0.05, 0.29) == "dans 2 virages"  # juste avant le virage 2, dans son freinage


def test_ligne_droite():
    inc = _inc()
    assert inc._rel(0.05, 0.08) == "juste devant toi, avant le prochain virage"
    assert inc._rel(0.05, 0.20) == "après le prochain virage"
    assert inc._rel(0.05, 0.40) == "après 2 virages"


def test_avec_le_nom_du_virage():
    inc = _inc()
    cornernames.ACTIVE[2] = ("les Esses", "the Esses")
    assert inc._rel(0.05, 0.32) == "dans 2 virages, aux Esses"
    assert inc._rel(0.15, 0.20) == "juste devant toi, avant les Esses"
    cornernames.ACTIVE.clear()


def test_sans_carte_comme_avant():
    i18n.set_lang("fr")
    inc = incidents.Incidents(None)
    assert inc._rel(0.05, 0.3) == "sur la piste"


def test_compte_des_virages():
    inc = _inc()
    assert inc._count(0.05, 0.12) == 1 and inc._count(0.05, 0.52) == 3 and inc._count(0.05, 0.40) == 2
    assert inc._count(None, 0.3) is None
