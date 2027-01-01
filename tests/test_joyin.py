"""Boutons du volant en mode partagé (joyin) : compatibilité des réglages et appuis brefs."""

import joyin


def test_guid_sdl_et_nouveau_guid_designent_le_meme_volant():
    # guid SDL DirectInput d'un volant USB (CRC du nom, VID 0x346E, PID 0x0006, version 0x0110)
    sdl = "0300d3a46e3400000600000010010000"
    assert joyin.guid_vidpid(sdl) == (0x346E, 0x0006)
    assert joyin.same_device(sdl, joyin.make_guid(0x346E, 0x0006))
    assert not joyin.same_device(sdl, joyin.make_guid(0x346E, 0x0007))


def test_guid_sans_vid_pid_compare_tel_quel():
    nom = "05000000" + "41" * 12  # guid « nom » (pas de VID/PID)
    assert joyin.guid_vidpid(nom) is None
    assert joyin.same_device(nom, nom)
    assert not joyin.same_device(nom, joyin.make_guid(1, 2))
    assert joyin.guid_vidpid(None) is None and joyin.guid_vidpid("zz") is None


def test_boutons_par_rapport_et_appuis_brefs():
    d = joyin.Device(joyin.make_guid(1, 2), "Volant", 64)
    assert d.update(1, [1, 5]) == [0, 4]  # usages HID 1 et 5 = boutons 0 et 4
    assert d.update(2, [40]) == [39]  # autre rapport : le bouton 0 reste appuyé
    assert d.pressed() == {0, 4, 39}
    assert d.update(1, [5]) == []  # relâche le 0, rien de nouveau
    assert d.update(1, []) == [] and d.pressed() == {39}
    assert d.update(2, [40]) == []  # toujours appuyé : pas un nouvel appui


def test_lecteur_hors_windows_ne_fait_rien():
    r = joyin.Reader(log=lambda *_: None)
    with r._lock:
        r.devices[7] = joyin.Device(joyin.make_guid(1, 2), "Box", 8)
        r.devices[7].update(0, [3])
        r._edges.append((r.devices[7].guid, 2))
    sdl_guid = "03001234010000000200000000000000"
    assert r.is_pressed(sdl_guid, 2) and not r.is_pressed(sdl_guid, 1)
    assert r.pressed() == [(joyin.make_guid(1, 2), "Box", 2)]
    assert r.pop_edges() == [(joyin.make_guid(1, 2), 2)] and r.pop_edges() == []
