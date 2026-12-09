"""Tests du client frontend en mode démo (sans réseau)."""

import sys
from pathlib import Path

# En fin de chemin : sinon frontend/app.py masquerait le paquet « app » du backend.
sys.path.append(str(Path(__file__).resolve().parents[2] / "frontend"))

from api_client import ZONES_DEMO, ApiClient  # noqa: E402

from app.decision.policy import ZONES  # noqa: E402


def _client_avec_employe(role="chimiste", password="bon"):
    c = ApiClient("http://test", demo=True)
    assert c.connexion("enroleur", "x").ok
    assert c.enroler("E1", "Test", role, password, b"img", b"wav").ok
    return c


def _nonce(c, zone="B"):
    return c.challenge("E1", zone).donnees["nonce"]


def test_mode_demo_aligne_sur_la_politique_du_backend():
    assert set(ZONES_DEMO) == set(ZONES)
    for zone, politique in ZONES.items():
        assert ZONES_DEMO[zone]["roles"] == set(politique.roles)
        assert ZONES_DEMO[zone]["poids"] == politique.poids
        assert ZONES_DEMO[zone]["mot_de_passe"] == politique.mot_de_passe


def test_role_inconnu_refuse_a_l_enrolement():
    c = ApiClient("http://test", demo=True)
    c.connexion("enroleur", "x")
    assert c.enroler("E1", "Test", "directeur", "x", b"img", b"wav").statut == 400


def test_zone_b_accordee_si_role_autorise():
    c = _client_avec_employe("chimiste")
    r = c.verifier(_nonce(c), "E1", "B", b"img", b"wav")
    assert r.donnees["acces_accorde"] is True


def test_zone_b_refusee_si_role_non_autorise():
    c = _client_avec_employe("magasinier")
    r = c.verifier(_nonce(c), "E1", "B", b"img", b"wav")
    assert r.donnees["motif"] == "role_non_autorise"


def test_zone_a_mot_de_passe():
    c = _client_avec_employe("magasinier", password="bon")
    assert c.verifier(_nonce(c, "A"), "E1", "A", b"img", None, "bon").donnees["acces_accorde"]
    r = c.verifier(_nonce(c, "A"), "E1", "A", b"img", None, "faux")
    assert r.donnees["motif"] == "mot_de_passe_invalide"


def test_rejeu_refuse():
    c = _client_avec_employe()
    nonce = _nonce(c)
    c.verifier(nonce, "E1", "B", b"img", b"wav")
    assert c.verifier(nonce, "E1", "B", b"img", b"wav").statut == 403


def test_nonce_d_une_autre_zone_refuse():
    c = _client_avec_employe()
    assert c.verifier(_nonce(c, "A"), "E1", "B", b"img", b"wav").statut == 403


def test_actions_d_administration_exigent_le_bon_role():
    c = ApiClient("http://test", demo=True)
    assert c.enroler("E1", "Test", "chimiste", "x", b"img", b"wav").statut == 401
    assert c.journal().statut == 401
    c.connexion("auditeur", "x")
    assert c.enroler("E1", "Test", "chimiste", "x", b"img", b"wav").statut == 403
    assert c.revoquer("E1").statut == 403
    assert c.journal().ok
    assert c.connexion("inconnu", "x").statut == 401


def test_revocation_puis_acces_refuse():
    c = _client_avec_employe()
    assert c.revoquer("E1").ok
    assert c.verifier(_nonce(c), "E1", "B", b"img", b"wav").statut == 404


def test_journal_trace_les_evenements():
    c = _client_avec_employe()
    c.connexion("auditeur", "x")
    evenements = {e["evenement"] for e in c.journal().donnees}
    assert "enrolement" in evenements
