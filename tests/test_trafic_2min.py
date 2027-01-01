"""29/12 (Laurent) : les voitures plus lentes devant étaient annoncées au plus toutes les 4 minutes, trop rare."""

import alerts


def test_trafic_devant_toutes_les_2_minutes():
    assert alerts.SLOWER_EVERY == 120.0
