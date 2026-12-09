"""P3 : consultation du journal (auditeur) et révocation, droit à l'effacement (enrôleur)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.schemas import EvenementAudit
from app.audit.logger import log_evenement
from app.security.auth import ROLE_AUDITEUR, ROLE_ENROLEUR, Administrateur, exiger_role
from app.storage.db import get_employe, get_logs, revoquer_employe

router = APIRouter(tags=["audit"])


@router.get("/logs", response_model=list[EvenementAudit])
def logs(
    admin: Administrateur = Depends(exiger_role(ROLE_AUDITEUR)),
) -> list[EvenementAudit]:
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
def supprimer_employe(
    employe_id: str,
    admin: Administrateur = Depends(exiger_role(ROLE_ENROLEUR)),
) -> None:
    if employe_id == admin.id:
        raise HTTPException(status_code=400, detail="Un administrateur ne peut pas se révoquer")
    if get_employe(employe_id) is None:
        raise HTTPException(status_code=404, detail="Employé inconnu")
    revoquer_employe(employe_id)
    log_evenement(employe_id, "revocation", None, "succes", f"templates supprimés par={admin.id}")
