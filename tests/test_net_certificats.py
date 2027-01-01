"""29/12 (journaux de phili et Kinou) : « certificate has expired » avec l'heure juste ; 2e essai avec certifi."""

import ssl
import urllib.error

import net


def test_second_essai_avec_certifi(monkeypatch):
    appels = []

    def faux(req, timeout=30, context=None):
        appels.append(context)
        if context is None:
            raise urllib.error.URLError(ssl.SSLCertVerificationError(1, "certificate verify failed: certificate has expired"))
        return "ok"

    monkeypatch.setattr(net.urllib.request, "urlopen", faux)
    assert net.urlopen("https://exemple.test") == "ok"
    assert appels[0] is None and isinstance(appels[1], ssl.SSLContext)


def test_autre_erreur_pas_de_second_essai(monkeypatch):
    appels = []

    def faux(req, timeout=30, context=None):
        appels.append(context)
        raise urllib.error.URLError("pas de réseau")

    monkeypatch.setattr(net.urllib.request, "urlopen", faux)
    try:
        net.urlopen("https://exemple.test")
    except urllib.error.URLError:
        pass
    assert appels == [None]
