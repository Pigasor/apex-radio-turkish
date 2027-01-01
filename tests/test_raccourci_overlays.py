"""Bouton du volant pour cacher / montrer tous les overlays (Laurent, 21/12)."""

import radio


def test_raccourci_overlays_connu():
    assert "overlays" in radio.SHORTCUTS


def test_raccourci_overlays_bascule():
    import app

    class Ov:
        hidden = False

        def toggle_hidden(self):
            self.hidden = not self.hidden

    st = app.State.__new__(app.State)
    st.ov = Ov()
    st.on_shortcut("overlays")
    assert st.ov.hidden
    st.on_shortcut("overlays")
    assert not st.ov.hidden
