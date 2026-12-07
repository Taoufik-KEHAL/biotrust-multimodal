"""P3 : vérification d'accès à une zone."""

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import VerifyReponse

router = APIRouter(tags=["acces"])


@router.post("/verify", response_model=VerifyReponse)
def verify() -> VerifyReponse:
    """Nonce -> qualité -> scores visage/voix -> fusion -> policy (zone + rôle) -> audit."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Non implémenté")
