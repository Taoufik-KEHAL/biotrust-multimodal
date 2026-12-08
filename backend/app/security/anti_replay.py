"""P3 : nonce à usage unique et durée limitée."""

import secrets
import time
from app.config import settings

_nonces_utilises = {}

def generer_nonce() -> str:
    """Génère un nonce aléatoire à usage unique."""
    return secrets.token_urlsafe(32)

def verifier_nonce(nonce: str, ttl: int = None) -> bool:
    """Vérifie et consomme le nonce. Retourne True si valide, False si déjà utilisé ou expiré."""
    if ttl is None:
        ttl = settings.nonce_ttl_seconds
        
    maintenant = time.time()
    
    # Nettoyage des nonces expirés
    expires = [n for n, t in _nonces_utilises.items() if maintenant - t > ttl]
    for n in expires:
        del _nonces_utilises[n]
    
    if nonce in _nonces_utilises:
        return False
    
    _nonces_utilises[nonce] = maintenant
    return True