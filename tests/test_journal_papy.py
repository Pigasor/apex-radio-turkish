"""29/12 (journaux d'un joueur LMU) : comparaisons absurdes au record, reconnaissance affamée par le jeu."""

import threading

import laptimes
from radio import GameFirst


def test_pas_de_comparaison_pour_un_tour_hors_norme():
    assert laptimes.close_to_best(83.4, 82.6)
    assert laptimes.close_to_best(86.0, 82.6)  # +3,4 s : encore un vrai tour
    assert not laptimes.close_to_best(421.6, 83.1)  # 7 minutes (passage au garage)
    assert not laptimes.close_to_best(108.8, 83.2)  # +25 s : sortie, tête-à-queue
    assert not laptimes.close_to_best(82.0, 82.6)  # plus rapide : c'est un record, annoncé à part


def test_reconnaissance_pas_affamee():
    assert GameFirst.PATIENCE <= 5
    with GameFirst() as g:  # hors Windows : rien ne change, et pas d'erreur
        assert isinstance(g._done, threading.Event)
    assert g._done.is_set()
