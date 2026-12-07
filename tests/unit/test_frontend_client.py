"""Tests du client frontend en mode démo (sans réseau)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "frontend"))

from api_client import ApiClient  # noqa: E402


def _client_avec_employe(role="technicien"):
    c = ApiClient("http://test", demo=True)
    nonce = c.challenge().donnees["nonce"]
    assert c.enroler(nonce, "E1", "Test", role, b"img", b"wav").ok
    return c


def test_acces_accorde_si_role_autorise():
    c = _client_avec_employe("pharmacien")
    nonce = c.challenge().donnees["nonce"]
    r = c.verifier(nonce, "E1", "Z2", b"img", b"wav")
    assert r.donnees["acces_accorde"] is True


def test_acces_refuse_si_role_non_autorise():
    c = _client_avec_employe("operateur")
    nonce = c.challenge().donnees["nonce"]
    r = c.verifier(nonce, "E1", "Z4", b"img", b"wav")
    assert r.donnees["acces_accorde"] is False


def test_rejeu_refuse():
    c = _client_avec_employe("pharmacien")
    nonce = c.challenge().donnees["nonce"]
    c.verifier(nonce, "E1", "Z2", b"img", b"wav")
    r = c.verifier(nonce, "E1", "Z2", b"img", b"wav")
    assert r.donnees["acces_accorde"] is False


def test_revocation_puis_acces_refuse():
    c = _client_avec_employe("pharmacien")
    assert c.revoquer("E1").ok
    nonce = c.challenge().donnees["nonce"]
    assert c.verifier(nonce, "E1", "Z2", b"img", b"wav").donnees["acces_accorde"] is False


def test_journal_trace_les_evenements():
    c = _client_avec_employe()
    evenements = {e["evenement"] for e in c.journal().donnees}
    assert "enrolement" in evenements
