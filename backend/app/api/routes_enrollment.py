"""P3 : enrôlement et délivrance du défi anti-rejeu."""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
import tempfile, os, shutil
from datetime import datetime, timedelta

from app.api.schemas import ChallengeReponse
from app.storage.db import get_employe, ajouter_employe
from app.security.crypto import chiffrer_vecteur
from app.security.passwords import hasher_password
from app.security.anti_replay import generer_nonce
from app.audit.logger import log_evenement

router = APIRouter(tags=["enrolement"])

def _sauvegarder_fichier_temporaire(upload: UploadFile, suffix: str) -> str:
    fd, chemin = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        shutil.copyfileobj(upload.file, f)
    return chemin

@router.post("/challenge", response_model=ChallengeReponse)
def challenge(id: str = Form(...), zone: str = Form(...)) -> ChallengeReponse:
    """Délivre un nonce à usage unique."""
    nonce = generer_nonce()
    expire_le = datetime.now() + timedelta(minutes=5)
    return ChallengeReponse(nonce=nonce, expire_le=expire_le)

@router.post("/enroll")
def enroll(
    id: str = Form(...), nom: str = Form(...), role: str = Form(...), password: str = Form(...),
    image: UploadFile = File(...), audio: UploadFile = File(...),
) -> None:
    """Enrôlement d'un employé avec ses données biométriques."""
    if get_employe(id) is not None:
        raise HTTPException(status_code=400, detail="Cet ID existe déjà")
    
    chemin_image = _sauvegarder_fichier_temporaire(image, ".jpg")
    chemin_audio = _sauvegarder_fichier_temporaire(audio, ".wav")
    
    try:
        from app.biometrics.face.embedder import extraire_encoding
        from app.biometrics.voice.embedder import extraire_mfcc
        
        encoding_visage = extraire_encoding(chemin_image)
        if encoding_visage is None:
            raise HTTPException(status_code=400, detail="Aucun visage détecté")
        
        mfcc_voix = extraire_mfcc(chemin_audio)
        if mfcc_voix is None:
            raise HTTPException(status_code=400, detail="Audio invalide")
        
        enc_chiffre = chiffrer_vecteur(encoding_visage)
        mfcc_chiffre = chiffrer_vecteur(mfcc_voix)
        pwd_hash = hasher_password(password)
        
        ajouter_employe(id, nom, role, enc_chiffre, mfcc_chiffre, pwd_hash)
        log_evenement(id, "enrolement", None, "succes", f"role={role}")
    finally:
        os.remove(chemin_image)
        os.remove(chemin_audio)