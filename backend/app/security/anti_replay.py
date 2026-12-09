"""P3 : nonce à usage unique, durée limitée, lié à l'employé et à la zone.

Principe (défi-réponse) :
1. POST /challenge : le serveur tire un nonce aléatoire (256 bits) et l'enregistre avec
   l'employé, la zone et son heure d'expiration.
2. POST /verify : le nonce n'est accepté que s'il a été délivré par le serveur, pour ce même
   employé et cette même zone, avant expiration, et une seule fois (il est consommé).

Un nonce inventé, déjà utilisé, expiré ou demandé pour une autre personne ou une autre zone
est refusé. Les nonces sont gardés en mémoire : un redémarrage du serveur les invalide tous,
ce qui est sûr (aucun nonce ancien ne redevient valide).
"""

import secrets
import threading
import time
from dataclasses import dataclass

from app.config import settings


@dataclass(frozen=True)
class _NonceDelivre:
    employe_id: str | None
    zone: str | None
    expire_a: float


_nonces_delivres: dict[str, _NonceDelivre] = {}
_verrou = threading.Lock()


def _purger_expires(maintenant: float) -> None:
    for nonce in [n for n, d in _nonces_delivres.items() if d.expire_a < maintenant]:
        del _nonces_delivres[nonce]


def generer_nonce(employe_id: str | None = None, zone: str | None = None,
                  ttl: int | None = None) -> str:
    """Délivre un nonce aléatoire, enregistré pour (employé, zone) jusqu'à son expiration."""
    duree = settings.nonce_ttl_seconds if ttl is None else ttl
    nonce = secrets.token_urlsafe(32)
    with _verrou:
        maintenant = time.time()
        _purger_expires(maintenant)
        _nonces_delivres[nonce] = _NonceDelivre(employe_id, zone, maintenant + duree)
    return nonce


def verifier_nonce(nonce: str, employe_id: str | None = None, zone: str | None = None) -> bool:
    """Consomme le nonce. True seulement s'il a été délivré, n'a pas expiré, n'a jamais servi,
    et correspond à l'employé et à la zone pour lesquels il a été demandé."""
    with _verrou:
        maintenant = time.time()
        delivre = _nonces_delivres.pop(nonce, None)  # consommé, même en cas d'échec
        _purger_expires(maintenant)
    if delivre is None or delivre.expire_a < maintenant:
        return False
    if delivre.employe_id is not None and delivre.employe_id != employe_id:
        return False
    return delivre.zone is None or delivre.zone == zone
