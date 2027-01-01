"""24/12 : setups d'AC EVO (.carsetup, protobuf). Fichier d'essai : le setup de Laurent (BMW M4 GT3 Evo, Brands Hatch),
valeurs vérifiées avec les captures du garage d'AC EVO."""

import hashlib
import shutil
from pathlib import Path

import pytest

import acevo_setup as a
import i18n

VRAI = Path(__file__).parent / "data" / "acevo_bmw_m4_gt3.carsetup"


@pytest.fixture(autouse=True)
def _fr():
    i18n.set_lang("fr")


@pytest.fixture
def evo(tmp_path, monkeypatch):
    """Un faux dossier « Car Setups » avec le setup de Laurent, et l'état de l'atelier dans un dossier à part."""
    base = tmp_path / "Car Setups"
    d = base / "BMW M4 GT3 Evo" / "Brands Hatch"
    d.mkdir(parents=True)
    shutil.copy(VRAI, d / "test pour apex radio.carsetup")
    monkeypatch.setattr(a, "STATE", tmp_path / "acevo_setups.json")
    monkeypatch.setattr(a, "BACKUPS", tmp_path / "setup_backups" / "acevo")
    monkeypatch.setattr(a, "LIMITS_FILE", tmp_path / "acevo_limites.json")
    w = a.Workshop(base)
    w.car, w.track = "BMW M4 GT3 Evo", "Brands Hatch Indy (AC EVO)"
    return w, d


def test_lecture_comme_dans_le_garage():
    s = a.CarSetup(VRAI)
    assert s.ok() and s.car_id == "ks_bmw_m4_gt3"
    garage = {
        "pression": (26.0, 26.0, 25.5, 25.5),
        "carrossage": (-4.0, -4.0, -3.2, -3.2),
        "pincement": (-0.15, -0.15, 0.0, 0.0),
        "ressort": (220000, 220000, 179000, 179000),
        "taux_butee": (1500, 1500, 500, 500),
        "butee_lente": (10, 10, 8, 8),
        "detente_lente": (25, 25, 20, 20),
    }
    for key, vals in garage.items():
        assert [round(s.get(key, w), 3) for w in a.WHEELS] == pytest.approx(vals, abs=1e-3), key
    for key, v in {
        "arb_av": 42500,
        "arb_ar": 15000,
        "repartition": 57,
        "couple_frein": 100,
        "precharge": 80,
        "direction": 17,
        "tc": 3,
        "abs": 5,
        "hauteur_av": 54,
        "hauteur_ar": 72,
        "aileron": 5,
        "carburant": 30,
    }.items():
        assert s.get(key) == pytest.approx(v, abs=1e-3), key
    rows = {r["key"]: r for r in a.table(s)}
    assert rows["pression"]["wheels"] == ["26,0 psi", "26,0 psi", "25,5 psi", "25,5 psi"]
    assert rows["arb_av"]["value"] == "42500 N/m" and rows["aileron"]["value"] == "5°"


def test_copie_ne_change_que_les_reglages_voulus(tmp_path):
    s = a.CarSetup(VRAI)
    out = tmp_path / "APEX Brands Hatch Course.carsetup"
    s.write_copy(out, {"arb_av": 40000, "pression.RL": 25.0})
    new, old = out.read_bytes(), VRAI.read_bytes()
    assert len(new) == len(old)
    diff = [i for i in range(len(old)) if new[i] != old[i]]
    assert len(diff) <= 8 and all(any(at <= i < at + 4 for at in (s.where["arb_av"], s.where["pression.RL"])) for i in diff)
    c = a.CarSetup(out)
    assert c.get("arb_av") == 40000 and c.get("pression", "RL") == 25.0 and c.get("pression", "RR") == pytest.approx(25.5, abs=1e-4)
    assert c.get("arb_ar") == 15000  # le 2e nombre de la même liste n'a pas bougé


def test_jamais_par_dessus_un_setup_du_joueur(tmp_path):
    s = a.CarSetup(VRAI)
    mine = tmp_path / "Mon setup.carsetup"
    mine.write_bytes(b"\x0a\x00")
    with pytest.raises(FileExistsError):
        s.write_copy(mine, {"tc": 4})
    assert mine.read_bytes() == b"\x0a\x00"
    apex = tmp_path / "APEX Brands Hatch Course.carsetup"
    s.write_copy(apex, {"tc": 4})
    with pytest.raises(FileExistsError):
        s.write_copy(apex, {"tc": 5})  # sans overwrite : jamais remplacé
    s.write_copy(apex, {"tc": 5}, overwrite=True)  # le fichier APEX est à nous : mis à jour
    assert a.CarSetup(apex).get("tc") == 5
    a.CarSetup(apex).write_copy(apex, {"tc": 6}, overwrite=True)  # même en partant de lui
    assert a.CarSetup(apex).get("tc") == 6
    with pytest.raises(FileExistsError):
        s.write_copy(mine, {"tc": 4}, overwrite=True)  # un setup du joueur, jamais
    with pytest.raises(KeyError):
        s.patched({"inconnu": 1})


def test_dossier_de_la_voiture_et_du_circuit(tmp_path):
    base = tmp_path / "Car Setups"
    (base / "BMW M4 GT3 Evo" / "Brands Hatch").mkdir(parents=True)
    (base / "BMW M4 GT3 Evo" / "Monza").mkdir()
    (base / "Ford Mustang GT3" / "Brands Hatch").mkdir(parents=True)
    assert a.folder("BMW M4 GT3 Evo", "Brands Hatch Indy (AC EVO)", base) == base / "BMW M4 GT3 Evo" / "Brands Hatch"
    assert a.folder("BMW M4 GT3 Evo", "Monza (AC EVO)", base) == base / "BMW M4 GT3 Evo" / "Monza"
    assert a.folder("Porsche 911 GT3 R", "Monza (AC EVO)", base) is None
    assert a.folder("BMW M4 GT3 Evo", "Spa (AC EVO)", base) is None
    assert a.apex_name("Brands Hatch Indy (AC EVO)") == "APEX Brands Hatch Indy Course.carsetup"
    assert a.apex_name("Monza (AC EVO)", "Qualif") == "APEX Monza Qualif.carsetup"


def test_conseils_comme_l_atelier_lmu():
    s = a.CarSetup(VRAI)
    under = [{"kind": "sous-virage", "where": "milieu", "corner": 0, "text": "sous-virage au milieu des virages", "fast": False}]
    ch = a.propose(s, under, [])
    assert [(c["id"], c["to"]) for c in ch] == [("arb_av", 40000)]  # barre avant plus souple
    over_exit = [{"kind": "survirage", "where": "sortie", "corner": 3, "text": "survirage en sortie du virage 3"}] * 2
    assert a.propose(s, over_exit, [])[0]["id"] == "tc"
    fast_under = [{"kind": "sous-virage", "where": "milieu", "corner": 2, "text": "x", "fast": True}]
    assert a.propose(s, fast_under, [])[0]["id"] == "aileron"
    # aileron déjà changé : l'arrière un peu plus haut (assiette), et pour le survirage rapide l'avant plus haut
    assert [(c["id"], c["to"]) for c in a.propose(s, fast_under, [], done={"aileron": 1})] == [("hauteur_ar", 73)]
    fast_over = [{"kind": "survirage", "where": "milieu", "corner": 2, "text": "x", "fast": True}]
    assert [(c["id"], c["to"]) for c in a.propose(s, fast_over, [], done={"aileron": 1})] == [("hauteur_av", 55)]
    tyres = a.propose(s, [], [("pressure_down", 0), ("camber_less", 2)])
    assert [(c["id"], c["to"]) for c in tyres] == [("pression.FL", 25.5), ("carrossage.RL", -3.0)]
    assert tyres[0]["from_disp"] == "26,0 psi" and tyres[0]["to_disp"] == "25,5 psi"
    # la barre arrière est au plus bas (15 000) : jamais sous zéro, et les crans négatifs sont refusés
    assert a._step(s, "tc", None, -10) is None


def test_atelier_choisir_puis_creer(evo):
    w, d = evo
    st = w.state()
    assert st["files"] == ["test pour apex radio.carsetup"] and st["current"] is None and st["values"] == []
    w.select("test pour apex radio.carsetup")
    before = hashlib.md5((d / "test pour apex radio.carsetup").read_bytes()).hexdigest()
    issues = [{"kind": "sous-virage", "where": "milieu", "corner": 0, "text": "sous-virage au milieu des virages"}]
    st = w.state(issues, [("pressure_up", 1)])
    assert {c["id"] for c in st["changes"]} == {"arb_av", "pression.FR"} and len(st["values"]) == 19
    assert st["wheels"] == ["AVG", "AVD", "ARG", "ARD"]  # les noms des roues du tableau, dans la langue d'Apex
    r = w.create(["arb_av"], issues, [("pressure_up", 1)])
    assert {k: r[k] for k in ("ok", "file", "n")} == {"ok": True, "file": "APEX Brands Hatch Indy Course.carsetup", "n": 1}
    assert r["changes"][0]["id"] == "arb_av" and r["changes"][0]["from"] == 42500 and r["changes"][0]["to"] == 40000
    assert hashlib.md5((d / "test pour apex radio.carsetup").read_bytes()).hexdigest() == before  # ton setup n'a pas bougé
    apex = a.CarSetup(d / r["file"])
    assert apex.get("arb_av") == 40000 and apex.get("pression", "FR") == pytest.approx(26.0, abs=1e-4)  # pas coché
    assert w.current() == r["file"]  # le prochain conseil part de la version APEX
    assert w.share_file() == d / r["file"]
    assert w.create([], issues)["ok"] is False
    # 2e tour d'atelier : on repart du fichier APEX, il est mis à jour (et l'ancienne version gardée)
    r2 = w.create(["arb_av"], issues)
    assert r2["ok"] and r2["file"] == r["file"] and a.CarSetup(d / r["file"]).get("arb_av") == 37500
    assert a.CarSetup(next(a.BACKUPS.rglob("v1.carsetup"))).get("arb_av") == 40000
    assert hashlib.md5((d / "test pour apex radio.carsetup").read_bytes()).hexdigest() == before
    # un fichier « APEX … » qu'Apex n'a pas créé (Qualif ici) : on n'y touche pas
    (d / "APEX Brands Hatch Indy Qualif.carsetup").write_bytes(b"\x0a\x00")
    assert w.create(["arb_av"], issues, mode="Qualif")["ok"] is False
    assert (d / "APEX Brands Hatch Indy Qualif.carsetup").read_bytes() == b"\x0a\x00"
    with pytest.raises(FileNotFoundError):
        w.select("../../ailleurs.carsetup")


def test_atelier_sans_setup_enregistre(tmp_path, monkeypatch):
    monkeypatch.setattr(a, "STATE", tmp_path / "s.json")
    w = a.Workshop(tmp_path / "Car Setups")
    w.car, w.track = "BMW M4 GT3 Evo", "Brands Hatch Indy (AC EVO)"
    st = w.state()
    assert "enregistre ton setup" in st["error"] and st["files"] == []
    w.car = ""
    assert "Va en piste" in w.state()["error"]


def test_partage_discord_et_site(evo, monkeypatch):
    import share
    import siteapex

    w, d = evo
    w.select("test pour apex radio.carsetup")
    f, text = share.setup_file(None, "Brands Hatch Indy (AC EVO)", w)
    assert f == d / "test pour apex radio.carsetup" and "Brands Hatch Indy (AC EVO) · BMW M4 GT3 Evo" in text
    assert share.setup_file(None, "Brands Hatch Indy (AC EVO)", None) == (None, "")
    sent = {}
    monkeypatch.setattr(siteapex, "_load", lambda: {"jeton": "j" * 30})
    monkeypatch.setattr(siteapex, "_call", lambda m, path, body, tok, timeout=10: (sent.update(body), (200, {"ok": True, "id": "abc"}))[1])
    r = siteapex.share_setup(f, "Brands Hatch Indy (AC EVO)", "BMW M4 GT3 Evo", "Course stable")
    assert r["ok"] and sent["jeu"] == "acevo" and sent["nom_fichier"].endswith(".carsetup")
    import base64

    assert base64.b64decode(sent["contenu_b64"]) == VRAI.read_bytes() and "contenu" not in sent


def test_sauvegardes_des_versions_apex(tmp_path, monkeypatch):
    monkeypatch.setattr(a, "BACKUPS", tmp_path / "b")
    f = tmp_path / "APEX Brands Hatch Indy Course.carsetup"
    for i in range(1, 25):
        f.write_bytes(bytes([10, i]))
        a._backup(f, "BMW M4 GT3 Evo|Brands Hatch Indy", keep=20)
    files = sorted((tmp_path / "b").rglob("*.carsetup"), key=lambda p: int(p.stem[1:]))
    assert len(files) == 20 and files[0].stem == "v5" and files[-1].read_bytes() == bytes([10, 24])  # les 20 dernières


def test_limites_des_reglages(evo):
    """26/12 (Brands Hatch) : barre arrière à 12 500 dans le fichier APEX, le garage restait à 15 000 (son minimum)."""
    w, d = evo
    s = a.CarSetup(VRAI)
    over_mid = [{"kind": "survirage", "where": "milieu", "corner": 2, "text": "survirage au milieu du virage 2", "fast": False}] * 3
    ch = a.propose(s, over_mid, [])
    assert ch[0]["id"] != "arb_ar"  # déjà au minimum connu sur la BMW : le conseil suivant (ressorts arrière)
    assert ch[0]["id"] == "ressort.RL"
    # une limite apprise au garage (« pas pris ») : la barre avant ne monte plus
    w.select("test pour apex radio.carsetup")
    under_mid = [{"kind": "sous-virage", "where": "milieu", "corner": 0, "text": "x"}]
    r = w.create(["arb_av"], under_mid)
    assert w.limit_hit("arb_av", 42500, 40000)["ok"]
    assert a.limits("ks_bmw_m4_gt3")["arb_av"] == {"min": 42500}
    assert a.CarSetup(d / r["file"]).get("arb_av") == 42500  # remis à la valeur que le jeu garde
    assert a.propose(a.CarSetup(d / r["file"]), under_mid, [])[0]["id"] != "arb_av"
