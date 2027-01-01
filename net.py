"""
Ouvrir une adresse https en tolérant un magasin de certificats Windows abîmé (29/12/2026).

Chez deux joueurs (phili le 28/12, Kinou le 29/12), heure du PC juste, le téléchargement des voix et la vérification des
mises à jour échouaient : « certificate verify failed: certificate has expired ». La reconnaissance vocale, elle, se
téléchargeait bien : elle vérifie avec la liste de certificats fournie avec Apex (certifi), pas avec celle de Windows.
On fait pareil, mais seulement en second essai : la vérification reste complète, avec une autre liste de confiance.
"""

from __future__ import annotations

import ssl
import urllib.error
import urllib.request

_CTX = None


def _certifi_context():
    global _CTX
    if _CTX is None:
        import certifi

        _CTX = ssl.create_default_context(cafile=certifi.where())
    return _CTX


def _cert_problem(e: BaseException) -> bool:
    r = getattr(e, "reason", e)
    return isinstance(r, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(r)


def urlopen(req, timeout: float = 30):
    """Comme urllib.request.urlopen ; si Windows refuse le certificat, un 2e essai avec la liste d'Apex (certifi)."""
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as e:
        if not _cert_problem(e):
            raise
        try:
            ctx = _certifi_context()
        except Exception:
            raise e from None  # certifi absent : on garde l'erreur d'origine
        print("  Certificat refusé par Windows : nouvel essai avec la liste de certificats d'Apex")
        return urllib.request.urlopen(req, timeout=timeout, context=ctx)
