"""Politique de décision : zone + rôle + facteurs."""

from dataclasses import dataclass, field

from .fusion import decider, fusion_ponderee


@dataclass(frozen=True)
class ZonePolicy:
    roles: frozenset[str]
    poids: dict[str, float]  # modalités exigées et leurs poids
    seuil: float  # seuil provisoire, à fixer avec eval_fusion.py
    mot_de_passe: bool = False


@dataclass(frozen=True)
class AccessDecision:
    granted: bool
    reason: str
    fused_score: float | None = None
    scores: dict[str, float] = field(default_factory=dict)


ZONES: dict[str, ZonePolicy] = {
    "A": ZonePolicy(
        roles=frozenset({"magasinier", "responsable"}),
        poids={"visage": 1.0},
        seuil=0.5,
        mot_de_passe=True,
    ),
    "B": ZonePolicy(
        roles=frozenset({"chimiste", "responsable"}),
        poids={"visage": 0.6, "voix": 0.4},
        seuil=0.5,
    ),
}


def decide(
    role: str,
    statut: str,
    zone: str,
    scores: dict[str, float],
    password_ok: bool | None = None,
    zones: dict[str, ZonePolicy] | None = None,
) -> AccessDecision:
    """Accès accordé seulement si compte actif, rôle autorisé et facteurs valides."""
    politique = (zones or ZONES).get(zone)
    if politique is None:
        return AccessDecision(False, "zone_inconnue")
    if statut != "actif":
        raison = "compte_suspendu" if statut == "suspendu" else "compte_inactif"
        return AccessDecision(False, raison)
    if role not in politique.roles:
        return AccessDecision(False, "role_non_autorise")
    if set(scores) < set(politique.poids):
        return AccessDecision(False, "score_manquant", scores=dict(scores))
    if politique.mot_de_passe and password_ok is not True:
        return AccessDecision(False, "mot_de_passe_invalide", scores=dict(scores))

    utiles = {m: scores[m] for m in politique.poids}
    fusionne = fusion_ponderee(utiles, politique.poids)
    if not decider(fusionne, politique.seuil):
        return AccessDecision(False, "score_insuffisant", fusionne, utiles)
    return AccessDecision(True, "ok", fusionne, utiles)