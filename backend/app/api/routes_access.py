"""P3 : vérification d'accès à une zone."""

import os
import shutil
import tempfile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.api.schemas import VerifyReponse
from app.audit.logger import log_evenement
from app.security.anti_replay import verifier_nonce
from app.security.crypto import dechiffrer_vecteur
from app.security.passwords import verifier_password
from app.security.rbac import get_niveau_auth
from app.storage.db import get_employe

router = APIRouter(tags=["acces"])


def _sauvegarder_fichier_temporaire(upload: UploadFile, suffix: str) -> str:
    fd, chemin = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        shutil.copyfileobj(upload.file, f)
    return chemin


@router.post("/verify", response_model=VerifyReponse)
def verify(
    id: str = Form(...),
    zone: str = Form(...),
    nonce: str = Form(...),
    image: UploadFile = File(...),
    audio: UploadFile = File(None),
    password: str = Form(None),
) -> VerifyReponse:
    """Vérifie l'identité et prend la décision d'accès."""

    # 1. Anti-rejeu
    if not verifier_nonce(nonce):
        log_evenement(id, "tentative", zone, "refus", "nonce_invalide")
        raise HTTPException(status_code=403, detail="Requête rejouée ou nonce expiré")

    # 2. Récupération employé
    employe = get_employe(id)
    if employe is None or not employe["actif"]:
        log_evenement(id, "tentative", zone, "refus", "employe_inconnu_ou_inactif")
        raise HTTPException(status_code=404, detail="Employé inconnu ou inactif")

    facteurs = get_niveau_auth(zone)
    scores = {}

    # 3. Vérification Visage (P1)
    chemin_image = _sauvegarder_fichier_temporaire(image, ".jpg")
    try:
        from app.biometrics.face.matcher import verifier_visage

        encoding_stocke = dechiffrer_vecteur(employe["encoding_visage_chiffre"])
        res_visage = verifier_visage(chemin_image, encoding_stocke)
        scores["visage"] = res_visage["score"]
    finally:
        os.remove(chemin_image)

    # 4. Vérification Voix (P2)
    if "voix" in facteurs:
        if audio is None:
            raise HTTPException(status_code=400, detail="Audio requis pour cette zone")
        chemin_audio = _sauvegarder_fichier_temporaire(audio, ".wav")
        try:
            from app.biometrics.voice.matcher import verifier_voix

            mfcc_stocke = dechiffrer_vecteur(employe["mfcc_voix_chiffre"])
            res_voix = verifier_voix(chemin_audio, mfcc_stocke)
            scores["voix"] = res_voix["score"]
        finally:
            os.remove(chemin_audio)

    # 5. Vérification Mot de passe (Zone A)
    password_ok = None
    if "mot_de_passe" in facteurs:
        if password is None:
            raise HTTPException(status_code=400, detail="Mot de passe requis")
        password_ok = verifier_password(password, employe["password_hash"])

    # 6. Décision (P2)
    from app.decision.policy import decide

    decision = decide(
        role=employe["role"],
        status="actif",
        zone=zone,
        scores=scores,
        liveness_ok=True,
        password_ok=password_ok,
    )

    # 7. Log
    resultat = "succes" if decision.granted else "refus"
    log_evenement(id, "tentative", zone, resultat, decision.reason)

    # 8. Retour au format de P4
    return VerifyReponse(
        acces_accorde=decision.granted,
        score_visage=scores.get("visage"),
        score_voix=scores.get("voix"),
        score_fusionne=decision.fused_score,
        motif=decision.reason if not decision.granted else None,
    )
