"""P3 : journalisation des événements de sécurité."""

from app.storage.db import ajouter_log


def log_evenement(
    employe_id: str, action: str, zone: str | None, resultat: str, details: str | None = None
):
    """Enregistre un événement dans le journal."""
    ajouter_log(employe_id, action, zone, resultat, details)
