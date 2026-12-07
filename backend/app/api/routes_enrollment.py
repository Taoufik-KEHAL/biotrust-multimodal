"""P3 : enrôlement et délivrance du défi anti-rejeu."""

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import ChallengeReponse

router = APIRouter(tags=["enrolement"])


@router.post("/challenge", response_model=ChallengeReponse)
def challenge() -> ChallengeReponse:
    """Délivre un nonce à usage unique (security/anti_replay.py)."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Non implémenté")


@router.post("/enroll")
def enroll() -> None:
    """Visage + voix -> qualité -> descripteurs -> chiffrement -> stockage -> audit."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Non implémenté")
