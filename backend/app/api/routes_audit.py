"""P3 : consultation du journal et suppression (droit à l'effacement)."""

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import EvenementAudit

router = APIRouter(tags=["audit"])


@router.get("/logs", response_model=list[EvenementAudit])
def logs() -> list[EvenementAudit]:
    """Réservé au rôle auditeur (security/rbac.py)."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Non implémenté")


@router.delete("/employe/{employe_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_employe(employe_id: str) -> None:
    """Révocation : suppression des descripteurs + trace dans le journal."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Non implémenté")
