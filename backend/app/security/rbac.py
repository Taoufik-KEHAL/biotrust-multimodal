"""P3 : matrice rôles x zones.

Source unique : decision/policy.py (ZONES). Le RBAC et la décision d'accès ne peuvent donc
pas diverger (même noms de zones, mêmes rôles, mêmes facteurs exigés).
"""

from app.decision.policy import ZONES

ROLES: frozenset[str] = frozenset().union(*(p.roles for p in ZONES.values()))


def verifier_acces(role: str, zone: str) -> bool:
    politique = ZONES.get(zone)
    return politique is not None and role in politique.roles


def get_niveau_auth(zone: str) -> list[str]:
    """Facteurs exigés pour la zone : modalités biométriques, puis mot de passe éventuel."""
    politique = ZONES.get(zone)
    if politique is None:
        return []
    facteurs = list(politique.poids)
    if politique.mot_de_passe:
        facteurs.append("mot_de_passe")
    return facteurs
