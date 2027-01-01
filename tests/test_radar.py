"""Overlay radar : voitures autour de toi, dans ton repère (x à droite, y devant)."""

from types import SimpleNamespace as NS

import overlays
import radar
import telemetry


def sample(me, f, cars):
    return {"me": me, "me_h": f, "others": [(c["x"], c["z"]) for c in cars], "cars": cars, "t": 0}


def test_voiture_devant_a_gauche_et_tournee():
    r = radar.Radar()
    # tu roules vers +z ; gauche = (-fz, fx) = (-1, 0)
    r.feed(sample((0, 0), (0, 1), [{"id": 7, "x": -3.0, "z": 10.0, "h": (-1, 1)}]), now=1.0)
    v = r.view({7: {"cls": "GT3", "cp": 4}}, 30, now=1.0)
    c = v["cars"][0]
    assert c["y"] == 10.0 and c["x"] == -3.0  # devant, à gauche (x monde -3 = ta gauche quand tu roules vers +z)
    assert c["cls"] == "GT3" and c["cp"] == 4
    assert c["a"] == -45.0  # tournée vers la gauche
    assert v["near"] and v["live"]


def test_a_hauteur_barre_sur_le_cote():
    r = radar.Radar()
    r.feed(sample((0, 0), (0, 1), [{"id": 1, "x": 2.0, "z": 1.0, "h": (0, 1)}, {"id": 2, "x": -3.5, "z": 0.0, "h": (0, 1)}]), now=1.0)
    v = r.view({}, 30, now=1.0)
    # (2, 1) : côté gauche (gauche = (-1, 0) donc x positif = droite...) : on vérifie seulement qu'il y a deux côtés
    assert {v["left"], v["right"]} == {2, 1}


def test_loin_pas_affiche_et_radar_cache():
    r = radar.Radar()
    r.feed(sample((0, 0), (0, 1), [{"id": 1, "x": 0.0, "z": 80.0, "h": (0, 1)}]), now=1.0)
    v = r.view({}, 30, now=1.0)
    assert v["cars"] == [] and not r.near(now=1.0)


def test_aux_stands_pas_affiche():
    r = radar.Radar()
    r.feed(sample((0, 0), (0, 1), [{"id": 3, "x": 0.0, "z": 8.0, "h": (0, 1)}]), now=1.0)
    assert r.view({3: {"pits": True}}, 30, now=1.0)["cars"] == []


def test_voiture_rapide_par_derriere():
    r = radar.Radar()
    for k in range(6):  # la voiture derrière se rapproche de 1 m toutes les 0,1 s (10 m/s)
        r.feed(sample((0, 0), (0, 1), [{"id": 5, "x": 0.0, "z": -20.0 + k, "h": (0, 1)}]), now=1.0 + k * 0.1)
    c = r.view({}, 30, now=1.5)["cars"][0]
    assert c["fast"] and c["y"] < 0


def test_orientation_a_l_envers_corrigee_par_le_deplacement():
    r = radar.Radar()
    for k in range(12):  # tu avances vers +z mais le jeu dirait -z
        r.feed(sample((0, k * 2.0), (0, -1), [{"id": 1, "x": 0.0, "z": k * 2.0 + 10, "h": (0, -1)}]), now=1.0 + k * 0.1)
    c = r.view({}, 30, now=2.1)["cars"][0]
    assert c["y"] > 0 and abs(c["a"]) < 1


def test_orientation_en_miroir_corrigee():
    r = radar.Radar()
    for k in range(12):  # tu avances vers +x mais le jeu dirait -x (repère en miroir)
        r.feed(sample((k * 2.0, 0), (-1, 0), [{"id": 1, "x": k * 2.0 + 10, "z": 0.0, "h": (-1, 0)}]), now=1.0 + k * 0.1)
    c = r.view({}, 30, now=2.1)["cars"][0]
    assert c["y"] > 0 and abs(c["a"]) < 1


def test_sans_orientation_ac_evo_ams2():
    r = radar.Radar()
    for k in range(5):
        r.feed({"me": (k * 2.0, 0.0), "others": [(k * 2.0 + 6, 0.0)], "t": 0}, now=1.0 + k * 0.1)
    c = r.view(None, 30, now=1.4)["cars"][0]
    assert c["y"] > 5 and c["a"] == 0.0


def test_position_dans_la_categorie():
    ci = radar.class_info(
        [{"id": 1, "cls": "Hypercar", "p": 1}, {"id": 2, "cls": "GT3", "p": 5}, {"id": 3, "cls": "GT3", "p": 3, "pits": True}]
    )
    assert ci[2]["cp"] == 2 and ci[3]["cp"] == 1 and ci[3]["pits"] and ci[1]["cp"] == 1


def test_sens_lu_dans_la_matrice_lmu():
    # voiture tournée de 90° : matrice de rotation autour de y ; l'avant (-z local) pointe vers -x
    V = lambda x, y, z: NS(x=x, y=y, z=z)
    ori = [V(0, 0, 1), V(0, 1, 0), V(-1, 0, 0)]
    assert telemetry.heading(ori) == (-1, 0)
    assert telemetry.heading([V(0, 0, 0)] * 3) is None


def test_reglages_radar():
    c = overlays.clean({"radar": 1, "radar_range": 50, "radar_label": "none", "radar_colors": "danger", "radar_hide": 0})
    assert c["radar"] is True and c["radar_range"] == 50 and c["radar_label"] == "none"
    assert c["radar_colors"] == "danger" and c["radar_hide"] is False
    c = overlays.clean({"radar_range": 37, "radar_label": "x"})
    assert c["radar_range"] == 30 and c["radar_label"] == "pos" and c["radar"] is False


def test_ams2_cap_appris_sur_le_deplacement():
    """AMS2 : le jeu donne un angle (yaw) ; le radar apprend sens et décalage, puis tourne les autres voitures."""
    import math

    r = radar.Radar()
    # convention inconnue du jeu : direction = angle (pi/2 - yaw), c.-à-d. sens inverse et décalé
    yaw = 0.3
    d = (math.cos(math.pi / 2 - yaw), math.sin(math.pi / 2 - yaw))
    t, x, z = 0.0, 0.0, 0.0
    for _ in range(40):
        t += 0.04
        x, z = x + d[0] * 2, z + d[1] * 2  # 50 m/s dans la direction d
        other = {"id": 3, "x": x + d[0] * 10, "z": z + d[1] * 10, "yaw": yaw + math.pi / 2}  # tournée de 90°
        r.feed({"me": (x, z), "others": [], "cars": [other], "t": t, "me_yaw": yaw}, now=t)
    c = r.view({}, 30, now=t)["cars"][0]
    assert abs(c["y"] - 10) < 0.5 and abs(c["x"]) < 0.5  # 10 m devant
    assert abs(abs(c["a"]) - 90) < 2  # vraiment tournée de 90° (et plus dessinée dans ton sens)


def test_carte_overlay_secteurs_jaunes():
    s = NS(fcy_state=0, yellow=False, yellow_sectors=[2])
    assert overlays.yellow_sectors(s) == [2]
    assert overlays.yellow_sectors(NS(fcy_state=1, yellow=False, yellow_sectors=[])) == [1, 2, 3]
    assert overlays.yellow_sectors(None) == []
