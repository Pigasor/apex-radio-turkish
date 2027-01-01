"""24/12 : image des trophées à partager sur Discord (bouton de la page Trophées)."""

import base64
import json
import re

import pytest

import phrases
import trophees
from test_trophees import data  # noqa: F401  (même dossier de données de test)

PNG = base64.b64encode(
    bytes.fromhex(
        "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
        "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
    )
).decode()


@pytest.fixture
def image(tmp_path, monkeypatch):
    monkeypatch.setattr(trophees, "IMAGE", tmp_path / "Trophees Apex Radio.png")
    return tmp_path / "Trophees Apex Radio.png"


def test_seul_un_vrai_png_est_enregistre(image):
    assert trophees.save_image("data:image/png;base64," + PNG) == image
    assert image.read_bytes().startswith(b"\x89PNG")
    image.unlink()
    for bad in ("", "data:image/png;base64,pas du base64 !", "data:image/png;base64," + base64.b64encode(b"MZ...").decode(), 42, None):
        assert trophees.save_image(bad) is None
    assert not image.exists()


def test_la_page_a_le_bouton_et_des_donnees_sures(data, monkeypatch):  # noqa: F811
    monkeypatch.setattr(phrases, "DRIVER", "</script><b>Laurent")
    page = trophees.page()
    assert 'id="troshare"' in page and "/api/share/trophees" in page
    assert "</script><b>" not in page  # le prénom ne peut pas fermer le script
    m = re.search(r"const D = (\{.*?\});\n", page)
    d = json.loads(m.group(1))
    assert d["max"] == trophees.MAX and len(d["items"]) == len(trophees.TROPHIES)
    assert sum(d["medals"].values()) <= d["total"] + len(trophees.TROPHIES)
    assert "Laurent" in d["t"]["title"]
