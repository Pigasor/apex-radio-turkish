"""Portraits des ingés dans le choix de la voix (24/12)."""

import voice


def test_portrait_seulement_pour_une_vraie_voix():
    assert voice.portrait("george") is not None
    for bad in ("../app", "..\\app", "George", "george.webp", "", "pocket-fr"):
        assert voice.portrait(bad) is None


def test_chaque_portrait_va_avec_une_voix_et_reste_leger():
    files = sorted(voice.PORTRAITS.glob("*"))
    assert len(files) >= 21  # 25/12 : Marius, Javert et Stuart retirées
    for f in files:
        assert f.suffix == ".webp" and f.stem in voice.VOICES, f.name
        assert f.stat().st_size < 60_000, f.name


def test_le_menu_dit_qui_a_un_portrait():
    menu = {o["id"]: o for o in voice.catalog("fr")}
    assert menu["george"]["portrait"] and menu["eponine"]["portrait"]
    assert all("portrait" in o for o in menu.values())


def test_toutes_les_voix_francaises_ont_leur_portrait():
    fr = [k for k, v in voice.VOICES.items() if v[0] == "fr"]
    assert len(fr) >= 18
    assert [k for k in fr if voice.portrait(k) is None] == []
