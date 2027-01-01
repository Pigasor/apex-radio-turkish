"""20/12 (6 h) : au changement de pilote, « rentre aux stands / repart des stands » plusieurs fois en quelques secondes."""

from types import SimpleNamespace as NS

from equipier import TeamWatch


def _s(pits, stops):
    return NS(on_track=False, team=dict(driver="PAUL Personne", cpos=7, pits=pits, stops=stops, compound="Medium"))


def test_une_seule_annonce_par_arret():
    w = TeamWatch()
    said = []
    say = lambda _k, txt, **kw: said.append(txt)  # noqa: E731
    w.update(_s(False, 3), say)  # « Mode équipier : … »
    for pits, stops in [(True, 3), (False, 4), (True, 4), (False, 5), (True, 5)]:
        w.update(_s(pits, stops), say)
    assert sum("rentre" in t for t in said) == 1
    assert sum("repart" in t for t in said) == 1
