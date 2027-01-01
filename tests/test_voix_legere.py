"""28/12 (plusieurs joueurs, Ryzen 7 5700X + Paul) : chutes d'images/s quand l'ingé parle."""

from pathlib import Path

import pytest

import voice


def test_pocket_sur_un_seul_coeur():
    pytest.importorskip("onnxruntime")
    so = voice.light_options(voice.POCKET_THREADS)
    assert voice.POCKET_THREADS == 1 and so.intra_op_num_threads == 1 and so.inter_op_num_threads == 1


def test_piper_garde_deux_coeurs():
    pytest.importorskip("onnxruntime")
    assert voice.light_options().intra_op_num_threads == 2


def test_fil_de_la_voix_en_priorite_basse():
    src = Path(voice.__file__).read_text(encoding="utf-8")
    assert "sess_options=light_options(POCKET_THREADS)" in src
    i = src.index("def _worker(self)")
    assert "lower_this_thread()" in src[i : i + 200]
    assert voice.lower_this_thread() in (True, False)  # hors Windows : rien, sans erreur
