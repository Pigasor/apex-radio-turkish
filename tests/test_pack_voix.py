"""Pack de voix Pocket (24/12) : 15 voix libres en plus d'Estelle et Paul, même modèle français."""

import re
from pathlib import Path

import voice

ROOT = Path(__file__).resolve().parent.parent


def test_pack_complet_et_coherent():
    pack = {k: voice.VOICES[k] for k in voice.PACK}
    assert len(pack) == 15
    assert all(v[0] == "fr" and v[2] == voice.POCKET and v[1] == voice.POCKET_MODEL for v in pack.values())
    assert sum(v[5] for v in pack.values()) == 10  # 10 femmes, 5 hommes
    fr_names = [v[4] for v in voice.VOICES.values() if v[0] == "fr"]
    assert len(fr_names) == len(set(fr_names))  # pas deux voix françaises du même nom
    assert voice.VOICES["michael_fr"][3] == "michael"  # fichier michael.npz, id différent de la voix Kokoro
    assert "estelle" not in voice.PACK and "paul" not in voice.PACK


def test_le_workflow_fabrique_exactement_les_voix_du_pack():
    yml = (ROOT / ".github/workflows/voix-pocket-pack.yml").read_text(encoding="utf-8")
    listed = set(re.findall(r'"([a-z_]+)"', yml.split("voix = [", 1)[1].split("]", 1)[0]))
    assert listed == {voice.VOICES[k][3] for k in voice.PACK}
    assert "cosette" not in yml.split("voix = [", 1)[1].split("]", 1)[0] and '"jean"' not in yml


def test_auteurs_cites():
    lic = (ROOT / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
    block = lic.split("Voice pack (French, Pocket)", 1)[1].split("\n  ", 12)[0:12]
    text = " ".join(block)
    for k in voice.PACK:
        assert voice.VOICES[k][4] in text, voice.VOICES[k][4]
    assert "Alba MacKenna" in text


def test_taille_a_telecharger(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "MODELS", tmp_path)
    assert voice._size_mb("alba") == 170  # rien n'est là : le modèle d'abord
    d = tmp_path / voice.POCKET_MODEL
    d.mkdir()
    for f in voice.POCKET_FILES:
        (d / f).write_bytes(b"x")
    assert voice._size_mb("alba") == 3  # le modèle est là (Estelle ou Paul) : seulement l'état de la voix
    menu = {o["id"]: o for o in voice.catalog("fr")}
    assert menu["alba"]["pack"] and not menu["estelle"]["pack"] and not menu["siwis"]["pack"]
    assert menu["alba"]["mb"] == 3 and not menu["alba"]["ready"]
    (d / "voix").mkdir()
    (d / "voix" / "alba.npz").write_bytes(b"x")
    assert {o["id"]: o for o in voice.catalog("fr")}["alba"]["ready"]


def test_voix_retiree_choisie_avant(monkeypatch):
    # Marius, Javert et Stuart retirées le 25/12 : si l'une était choisie, l'ingé reprend la voix par défaut
    monkeypatch.setitem(voice.CHOICE, "fr", "javert")
    assert voice.current_id("fr") == voice.DEFAULT["fr"]
    assert not {"marius", "javert", "stuart_bell"} & set(voice.VOICES)
