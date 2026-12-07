"""Fusion des scores biométriques.

Point de départ : somme pondérée de scores normalisés dans [0, 1].
Le groupe pourra comparer d'autres stratégies (règle du max, vote, fusion de décisions)
et justifier son choix avec les métriques FAR / FRR / EER.
"""


def fusion_ponderee(scores: dict[str, float], poids: dict[str, float]) -> float:
    """Retourne le score fusionné, dans [0, 1].

    scores : score normalisé par modalité, ex. {"visage": 0.82, "voix": 0.64}
    poids  : poids par modalité, mêmes clés que scores
    """
    if not scores:
        raise ValueError("Aucun score à fusionner")
    if set(scores) != set(poids):
        raise ValueError("Les modalités des scores et des poids ne correspondent pas")
    for modalite, score in scores.items():
        if not 0.0 <= score <= 1.0:
            raise ValueError(f"Score hors de [0, 1] pour {modalite}")

    total = sum(poids.values())
    if total <= 0:
        raise ValueError("La somme des poids doit être positive")
    return sum(scores[m] * poids[m] for m in scores) / total


def decider(score: float, seuil: float) -> bool:
    """Accepte si le score fusionné atteint le seuil."""
    return score >= seuil
