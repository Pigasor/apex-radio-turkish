"""23/12 (Laurent) : « les voix sont beaucoup mieux sans l'effet radio » : coupé par défaut, à cocher si on l'aime."""

from pathlib import Path

import voice

ROOT = Path(__file__).resolve().parent.parent


def test_effet_radio_coupe_par_defaut():
    assert voice.RADIO_EFFECT is False
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'cfg.get("radio_fx", False)' in src  # sans choix enregistré : coupé
