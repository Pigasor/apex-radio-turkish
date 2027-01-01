"""AC EVO : le free roam (balade en monde ouvert) n'est pas une séance d'essais."""

from acevo import freeroam


def test_freeroam_names():
    assert freeroam("Free Roam")
    assert freeroam("FREEROAM")
    assert freeroam("Practice", "nurburgring_openworld")
    assert not freeroam("Free Practice", "Monza")
    assert not freeroam("Practice", "Imola")
    assert not freeroam("Race", "Spa")
