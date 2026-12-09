"""P4 : test d'intégration de bout en bout de l'API.

Vérifie que les modules s'emboîtent : api (P3) -> visage (P1) / voix (P2) -> décision (P2)
-> RBAC, anti-rejeu, chiffrement, stockage, audit (P3).

Les modèles biométriques (dlib, ECAPA) sont remplacés par des modèles simulés : un fichier
« visage:s1 » ou « voix:s1 » représente un échantillon de la personne s1. On teste ainsi
le branchement des modules, pas la qualité des modèles (voir evaluation/ pour FAR/FRR/EER).

Les actions d'administration exigent un jeton : des comptes « enroleur » et « auditeur » sont
créés pour les tests.
"""

import pytest
from fastapi.testclient import TestClient

from app.biometrics.face import embedder as face_embedder
from app.biometrics.face import matcher as face_matcher
from app.biometrics.face.detector import FaceError
from app.biometrics.voice import embedder as voice_embedder
from app.biometrics.voice import matcher as voice_matcher
from app.biometrics.voice.quality import AcquisitionError
from app.config import settings
from app.main import app
from app.security import anti_replay, auth
from app.security.passwords import hasher_password
from app.storage.db import ajouter_employe, init_db


# ---------------------------------------------------------------- modèles simulés
def _identite(chemin: str, prefixe: str) -> str:
    with open(chemin, "rb") as f:
        contenu = f.read().decode()
    if not contenu.startswith(prefixe):
        raise ValueError(contenu)
    return contenu.removeprefix(prefixe)


def _vecteur(identite: str) -> list[float]:
    return [float(ord(c)) for c in identite.ljust(8)]


def _faux_extraire_visage(chemin):
    try:
        return _vecteur(_identite(chemin, "visage:"))
    except ValueError:
        return None


def _faux_verifier_visage(chemin, encoding_stocke):
    try:
        candidat = _vecteur(_identite(chemin, "visage:"))
    except ValueError as exc:
        raise FaceError("aucun visage") from exc
    return {"score": 0.95 if candidat == encoding_stocke else 0.10}


def _faux_extraire_voix(chemin):
    try:
        return _vecteur(_identite(chemin, "voix:"))
    except ValueError:
        return None


def _faux_verifier_voix(chemin, empreinte_stockee):
    try:
        candidat = _vecteur(_identite(chemin, "voix:"))
    except ValueError as exc:
        raise AcquisitionError("audio_trop_court") from exc
    return {"score": 0.90 if candidat == empreinte_stockee else 0.05}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", tmp_path / "bio.db")
    init_db()
    monkeypatch.setattr(face_embedder, "extraire_encoding", _faux_extraire_visage)
    monkeypatch.setattr(face_matcher, "verifier_visage", _faux_verifier_visage)
    monkeypatch.setattr(voice_embedder, "extraire_voix", _faux_extraire_voix)
    monkeypatch.setattr(voice_matcher, "verifier_voix", _faux_verifier_voix)
    ajouter_employe("enrol1", "Enrôleur", "enroleur", password_hash=hasher_password("mdp-enrol"))
    ajouter_employe("audit1", "Auditeur", "auditeur", password_hash=hasher_password("mdp-audit"))
    c = TestClient(app)
    c.enroleur = _entete(c, "enrol1", "mdp-enrol")
    c.auditeur = _entete(c, "audit1", "mdp-audit")
    return c


def _entete(client, id, password):
    r = client.post("/auth/login", data={"id": id, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------------------------------------------------------------- outils
def _fichiers(visage: str, voix: str | None = None) -> dict:
    fichiers = {"image": ("v.jpg", f"visage:{visage}".encode(), "image/jpeg")}
    if voix is not None:
        fichiers["audio"] = ("v.wav", f"voix:{voix}".encode(), "audio/wav")
    return fichiers


def _enroler(client, id, role, password="secret", entete=None):
    return client.post(
        "/enroll",
        data={"id": id, "nom": f"Sujet {id}", "role": role, "password": password},
        files=_fichiers(id, id),
        headers=client.enroleur if entete is None else entete,
    )


def _nonce(client, id, zone):
    r = client.post("/challenge", data={"id": id, "zone": zone})
    assert r.status_code == 200
    return r.json()["nonce"]


def _verifier(client, id, zone, visage, voix=None, password=None, nonce=None):
    data = {"id": id, "zone": zone, "nonce": nonce or _nonce(client, id, zone)}
    if password is not None:
        data["password"] = password
    return client.post("/verify", data=data, files=_fichiers(visage, voix))


# ---------------------------------------------------------------- enrôlement
def test_enrolement(client):
    assert _enroler(client, "s1", "chimiste").status_code == 200
    assert _enroler(client, "s1", "chimiste").status_code == 400  # identifiant déjà pris
    assert _enroler(client, "s2", "directeur").status_code == 400  # rôle inconnu


def test_enrolement_visage_inexploitable(client):
    r = client.post(
        "/enroll",
        data={"id": "s1", "nom": "S1", "role": "chimiste", "password": "x"},
        files={"image": ("v.jpg", b"flou", "image/jpeg"), "audio": ("v.wav", b"voix:s1")},
        headers=client.enroleur,
    )
    assert r.status_code == 400


# ---------------------------------------------------------------- zone B : visage + voix
def test_zone_b_authentique_accorde(client):
    _enroler(client, "s1", "chimiste")
    r = _verifier(client, "s1", "B", visage="s1", voix="s1")
    assert r.status_code == 200
    corps = r.json()
    assert corps["acces_accorde"] is True
    assert corps["score_visage"] == pytest.approx(0.95)
    assert corps["score_voix"] == pytest.approx(0.90)
    assert corps["score_fusionne"] == pytest.approx(0.6 * 0.95 + 0.4 * 0.90)


def test_zone_b_imposteur_refuse(client):
    _enroler(client, "s1", "chimiste")
    _enroler(client, "s2", "chimiste")
    r = _verifier(client, "s1", "B", visage="s2", voix="s2")
    assert r.json()["acces_accorde"] is False
    assert r.json()["motif"] == "score_insuffisant"


def test_zone_b_role_non_autorise(client):
    _enroler(client, "m1", "magasinier")
    r = _verifier(client, "m1", "B", visage="m1", voix="m1")
    assert r.json()["acces_accorde"] is False
    assert r.json()["motif"] == "role_non_autorise"


def test_zone_b_audio_manquant_ou_inexploitable(client):
    _enroler(client, "s1", "chimiste")
    assert _verifier(client, "s1", "B", visage="s1").status_code == 400
    r = client.post(
        "/verify",
        data={"id": "s1", "zone": "B", "nonce": _nonce(client, "s1", "B")},
        files={"image": ("v.jpg", b"visage:s1"), "audio": ("v.wav", b"silence")},
    )
    assert r.status_code == 400


# ---------------------------------------------------------------- zone A : visage + mot de passe
def test_zone_a_mot_de_passe(client):
    _enroler(client, "m1", "magasinier", password="bon")
    assert _verifier(client, "m1", "A", visage="m1", password="bon").json()["acces_accorde"]
    refus = _verifier(client, "m1", "A", visage="m1", password="faux").json()
    assert refus["acces_accorde"] is False
    assert refus["motif"] == "mot_de_passe_invalide"
    assert _verifier(client, "m1", "A", visage="m1").status_code == 400  # mot de passe absent


# ---------------------------------------------------------------- refus divers
def test_rejeu_immediat_refuse(client):
    _enroler(client, "s1", "chimiste")
    nonce = _nonce(client, "s1", "B")
    assert _verifier(client, "s1", "B", "s1", "s1", nonce=nonce).status_code == 200
    assert _verifier(client, "s1", "B", "s1", "s1", nonce=nonce).status_code == 403


def test_zone_inconnue_et_visage_inexploitable(client):
    _enroler(client, "s1", "chimiste")
    assert _verifier(client, "s1", "Z9", visage="s1").status_code == 400
    r = client.post(
        "/verify",
        data={"id": "s1", "zone": "B", "nonce": _nonce(client, "s1", "B")},
        files={"image": ("v.jpg", b"flou"), "audio": ("v.wav", b"voix:s1")},
    )
    assert r.status_code == 400


# ---------------------------------------------------------------- audit et révocation
def test_journal_et_revocation(client):
    _enroler(client, "s1", "chimiste")
    _verifier(client, "s1", "B", visage="s1", voix="s1")

    evenements = {e["evenement"] for e in client.get("/logs", headers=client.auditeur).json()}
    assert {"connexion", "enrolement", "tentative"} <= evenements

    assert client.delete("/employe/s1", headers=client.enroleur).status_code == 204
    assert _verifier(client, "s1", "B", visage="s1", voix="s1").status_code == 404
    assert client.delete("/employe/inconnu", headers=client.enroleur).status_code == 404


# ---------------------------------------------------------------- anti-rejeu
def test_nonce_non_delivre_refuse():
    assert anti_replay.verifier_nonce("nonce-invente-par-un-attaquant") is False


def test_rejeu_apres_expiration_refuse(monkeypatch):
    nonce = anti_replay.generer_nonce("s1", "B")
    assert anti_replay.verifier_nonce(nonce, "s1", "B") is True
    maintenant = anti_replay.time.time()
    monkeypatch.setattr(anti_replay.time, "time", lambda: maintenant + 3600)
    assert anti_replay.verifier_nonce(nonce, "s1", "B") is False


def test_nonce_expire_non_utilise_refuse(monkeypatch):
    nonce = anti_replay.generer_nonce("s1", "B")
    maintenant = anti_replay.time.time()
    monkeypatch.setattr(anti_replay.time, "time", lambda: maintenant + 3600)
    assert anti_replay.verifier_nonce(nonce, "s1", "B") is False


def test_nonce_lie_a_l_employe_et_a_la_zone():
    assert anti_replay.verifier_nonce(anti_replay.generer_nonce("s1", "B"), "s2", "B") is False
    assert anti_replay.verifier_nonce(anti_replay.generer_nonce("s1", "B"), "s1", "A") is False


def test_nonce_d_un_autre_employe_refuse_par_l_api(client):
    _enroler(client, "s1", "chimiste")
    _enroler(client, "s2", "chimiste")
    nonce = _nonce(client, "s2", "B")
    assert _verifier(client, "s1", "B", "s1", "s1", nonce=nonce).status_code == 403


# ---------------------------------------------------------------- authentification
def test_logs_exige_authentification(client):
    assert client.get("/logs").status_code == 401


def test_revocation_exige_authentification(client):
    _enroler(client, "s1", "chimiste")
    assert client.delete("/employe/s1").status_code == 401


def test_enrolement_exige_authentification(client):
    r = client.post(
        "/enroll",
        data={"id": "s1", "nom": "S1", "role": "chimiste", "password": "x"},
        files=_fichiers("s1", "s1"),
    )
    assert r.status_code == 401


def test_separation_des_roles(client):
    assert _enroler(client, "s1", "chimiste", entete=client.auditeur).status_code == 403
    assert client.get("/logs", headers=client.enroleur).status_code == 403
    assert client.delete("/employe/s1", headers=client.auditeur).status_code == 403


def test_connexion_refusee(client):
    _enroler(client, "s1", "chimiste", password="mdp-employe")
    for id, password in [("enrol1", "faux"), ("inconnu", "x"), ("s1", "mdp-employe")]:
        r = client.post("/auth/login", data={"id": id, "password": password})
        assert r.status_code == 401  # un employé des zones n'est pas administrateur
        assert r.json()["detail"] == "Identifiants invalides"


def test_jeton_falsifie_ou_expire_refuse(client, monkeypatch):
    jeton = client.enroleur["Authorization"].removeprefix("Bearer ")
    falsifie = {"Authorization": f"Bearer {jeton[:-2]}xx"}
    assert client.get("/logs", headers=falsifie).status_code == 401

    maintenant = auth.time.time()
    monkeypatch.setattr(auth.time, "time", lambda: maintenant - 3600)
    jeton_ancien, _ = auth.creer_jeton("audit1", "auditeur")
    monkeypatch.undo()
    entete = {"Authorization": f"Bearer {jeton_ancien}"}
    assert client.get("/logs", headers=entete).status_code == 401


def test_administrateur_revoque_perd_ses_droits(client):
    ajouter_employe("audit2", "Auditeur 2", "auditeur", password_hash=hasher_password("mdp-2"))
    entete = _entete(client, "audit2", "mdp-2")
    assert client.get("/logs", headers=entete).status_code == 200
    assert client.delete("/employe/audit2", headers=client.enroleur).status_code == 204
    assert client.get("/logs", headers=entete).status_code == 401


def test_administrateur_sans_acces_aux_zones(client):
    r = client.post(
        "/verify",
        data={"id": "enrol1", "zone": "B", "nonce": _nonce(client, "enrol1", "B")},
        files=_fichiers("enrol1", "enrol1"),
    )
    assert r.status_code == 404
