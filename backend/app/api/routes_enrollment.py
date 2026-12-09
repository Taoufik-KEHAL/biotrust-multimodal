"""P3 : enrôlement et délivrance du défi anti-rejeu."""

import os
import shutil
import tempfile
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.schemas import ChallengeReponse
from app.audit.logger import log_evenement
from app.config import settings
from app.security.anti_replay import generer_nonce
from app.security.auth import ROLE_ENROLEUR, Administrateur, exiger_role
from app.security.crypto import chiffrer_vecteur
from app.security.passwords import hasher_password
from app.security.rbac import ROLES
from app.storage.db import ajouter_employe, get_employe

router = APIRouter(tags=["enrolement"])


def _sauvegarder_fichier_temporaire(upload: UploadFile, suffix: str) -> str:
    fd, chemin = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        shutil.copyfileobj(upload.file, f)
    return chemin


@router.post("/challenge", response_model=ChallengeReponse)
def challenge(id: str = Form(...), zone: str = Form(...)) -> ChallengeReponse:
    """Délivre un nonce à usage unique, lié à l'employé et à la zone demandés."""
    nonce = generer_nonce(id, zone)
    expire_le = datetime.now() + timedelta(seconds=settings.nonce_ttl_seconds)
    return ChallengeReponse(nonce=nonce, expire_le=expire_le)


@router.post("/enroll")
def enroll(
    id: str = Form(...),
    nom: str = Form(...),
    role: str = Form(...),
    password: str = Form(...),
    image: UploadFile = File(...),
    audio: UploadFile = File(...),
    admin: Administrateur = Depends(exiger_role(ROLE_ENROLEUR)),
) -> None:
    """Enrôlement d'un employé avec ses données biométriques (rôle enroleur)."""
    if role not in ROLES:
        raise HTTPException(status_code=400, detail=f"Rôle inconnu : {role}")
    if get_employe(id) is not None:
        raise HTTPException(status_code=400, detail="Cet ID existe déjà")

    chemin_image = _sauvegarder_fichier_temporaire(image, ".jpg")
    chemin_audio = _sauvegarder_fichier_temporaire(audio, ".wav")

    try:
        from app.biometrics.face.embedder import extraire_encoding
        from app.biometrics.voice.embedder import extraire_voix

        encoding_visage = extraire_encoding(chemin_image)
        if encoding_visage is None:
            log_evenement(id, "enrolement", None, "refus", f"visage_inexploitable par={admin.id}")
            raise HTTPException(status_code=400, detail="Aucun visage exploitable détecté")

        empreinte_voix = extraire_voix(chemin_audio)
        if empreinte_voix is None:
            log_evenement(id, "enrolement", None, "refus", f"audio_inexploitable par={admin.id}")
            raise HTTPException(
                status_code=400, detail="Audio inexploitable (trop court, trop faible ou saturé)"
            )

        enc_chiffre = chiffrer_vecteur(encoding_visage)
        voix_chiffre = chiffrer_vecteur(empreinte_voix)
        pwd_hash = hasher_password(password)

        ajouter_employe(id, nom, role, enc_chiffre, voix_chiffre, pwd_hash)
        log_evenement(id, "enrolement", None, "succes", f"role={role} par={admin.id}")
    finally:
        os.remove(chemin_image)
        os.remove(chemin_audio)
