"""P3 : authentification des actions d'administration (jeton JWT signé HS256).

Rôles d'administration, séparés des rôles d'accès aux zones (decision/policy.py) :
    enroleur : enrôler et révoquer des employés (POST /enroll, DELETE /employe/{id})
    auditeur : consulter le journal (GET /logs)

Un administrateur s'authentifie par identifiant et mot de passe (bcrypt) sur POST /auth/login
et reçoit un jeton signé, valable settings.jwt_ttl_seconds. Chaque requête protégée vérifie
la signature, l'expiration, le rôle, et que le compte est toujours actif : un administrateur
révoqué perd ses droits immédiatement, même avec un jeton encore valide.

Séparation des pouvoirs : un compte d'administration n'a accès à aucune zone (ses rôles ne
figurent pas dans policy.ZONES), et un enrôleur ne peut pas consulter le journal.
"""

import secrets
import time
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.storage.db import get_employe

ROLE_ENROLEUR = "enroleur"
ROLE_AUDITEUR = "auditeur"
ROLES_ADMIN = frozenset({ROLE_ENROLEUR, ROLE_AUDITEUR})
ALGORITHME = "HS256"

_bearer = HTTPBearer(auto_error=False)


def _charger_ou_creer_cle() -> bytes:
    chemin = settings.jwt_key_path
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.exists():
        return chemin.read_bytes()
    cle = secrets.token_bytes(32)
    chemin.write_bytes(cle)
    chemin.chmod(0o600)
    return cle


_cle = _charger_ou_creer_cle()


@dataclass(frozen=True)
class Administrateur:
    id: str
    role: str


def creer_jeton(admin_id: str, role: str) -> tuple[str, int]:
    """Renvoie (jeton, durée de validité en secondes)."""
    maintenant = int(time.time())
    charge = {"sub": admin_id, "role": role, "iat": maintenant,
              "exp": maintenant + settings.jwt_ttl_seconds}
    return jwt.encode(charge, _cle, algorithm=ALGORITHME), settings.jwt_ttl_seconds


def _non_authentifie(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail,
                         headers={"WWW-Authenticate": "Bearer"})


def administrateur_courant(
    identifiants: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> Administrateur:
    if identifiants is None:
        raise _non_authentifie("Authentification requise")
    try:
        charge = jwt.decode(identifiants.credentials, _cle, algorithms=[ALGORITHME],
                            options={"require": ["sub", "role", "exp"]})
    except jwt.ExpiredSignatureError as exc:
        raise _non_authentifie("Jeton expiré") from exc
    except jwt.InvalidTokenError as exc:
        raise _non_authentifie("Jeton invalide") from exc

    compte = get_employe(charge["sub"])
    if compte is None or not compte["actif"] or compte["role"] != charge["role"]:
        raise _non_authentifie("Compte inactif ou modifié")
    return Administrateur(charge["sub"], charge["role"])


def exiger_role(*roles: str):
    """Dépendance FastAPI : l'administrateur doit avoir l'un des rôles donnés."""

    def verification(admin: Administrateur = Depends(administrateur_courant)) -> Administrateur:
        if admin.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Rôle insuffisant pour cette action")
        return admin

    return verification
