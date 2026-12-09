"""P3 : connexion des administrateurs (enrôleur, auditeur)."""

from fastapi import APIRouter, Form, HTTPException, status
from pydantic import BaseModel

from app.audit.logger import log_evenement
from app.security.auth import ROLES_ADMIN, creer_jeton
from app.security.passwords import verifier_password
from app.storage.db import get_employe

router = APIRouter(prefix="/auth", tags=["authentification"])


class JetonReponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (type de jeton OAuth2, pas un secret)
    role: str
    expire_dans: int


@router.post("/login", response_model=JetonReponse)
def login(id: str = Form(...), password: str = Form(...)) -> JetonReponse:
    compte = get_employe(id)
    valide = (
        compte is not None
        and compte["actif"]
        and compte["role"] in ROLES_ADMIN
        and compte["password_hash"] is not None
        and verifier_password(password, compte["password_hash"])
    )
    if not valide:
        log_evenement(id, "connexion", None, "refus", "identifiants_invalides")
        # Message identique dans tous les cas : ne révèle pas si le compte existe.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants invalides")

    jeton, duree = creer_jeton(id, compte["role"])
    log_evenement(id, "connexion", None, "succes", f"role={compte['role']}")
    return JetonReponse(access_token=jeton, role=compte["role"], expire_dans=duree)
