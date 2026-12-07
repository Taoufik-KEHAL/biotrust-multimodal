"""P3 : modèles Pydantic des requêtes et réponses."""

from datetime import datetime

from pydantic import BaseModel


class ChallengeReponse(BaseModel):
    nonce: str
    expire_le: datetime


class VerifyReponse(BaseModel):
    acces_accorde: bool
    score_visage: float | None = None
    score_voix: float | None = None
    score_fusionne: float | None = None
    motif: str | None = None  # motif du refus, sans détail exploitable par un attaquant


class EvenementAudit(BaseModel):
    horodatage: datetime
    evenement: str  # enrolement, tentative, decision, admin, revocation
    acteur: str  # identifiant pseudonymisé
    resultat: str
