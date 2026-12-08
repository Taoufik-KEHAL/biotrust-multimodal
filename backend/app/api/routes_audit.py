"""P3 : consultation du journal et suppression (droit à l'effacement)."""

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import EvenementAudit
from app.audit.logger import log_evenement
from app.storage.db import get_employe, get_logs, revoquer_employe

router = APIRouter(tags=["audit"])


@router.get("/logs", response_model=list[EvenementAudit])
def logs() -> list[EvenementAudit]:
    raw_logs = get_logs()
    return [
        EvenementAudit(
            horodatage=log["timestamp"],
            evenement=log["action"],
            acteur=log["employe_id"],
            resultat=log["resultat"],
        )
        for log in raw_logs
    ]


@router.delete("/employe/{employe_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_employe(employe_id: str) -> None:
    if get_employe(employe_id) is None:
        raise HTTPException(status_code=404, detail="Employé inconnu")
    revoquer_employe(employe_id)
    log_evenement(employe_id, "revocation", None, "succes", "templates supprimés")
