"""Course au temps : plus de conseil essence une fois le chrono à 0 (dernier tour)."""

from strategy import Engineer


def test_pas_de_conseil_essence_chrono_a_zero():
    e = Engineer()
    said = []
    e.on_say = lambda t, u: said.append(t)
    e._past_zero = True
    e.say("stint:save", "Pas d'arrêt, économise 0,3 litre.")
    e.say("once:enough", "Tu as ce qu'il faut.")
    assert said == []
    e.say(None, "Drapeau à damier !")
    assert len(said) == 1
