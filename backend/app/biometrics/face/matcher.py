"""P1 : comparaison de deux vecteurs 128D, distance euclidienne -> score dans [0, 1]."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.biometrics.face.embedder import extract
from app.config import settings


def distance(reference: Any, candidat: Any) -> float:
    """Distance euclidienne entre deux vecteurs 128D (dlib : moins de 0.6 = même personne)."""
    ref = np.asarray(reference, dtype=np.float32).reshape(-1)
    cand = np.asarray(candidat, dtype=np.float32).reshape(-1)
    if ref.shape != cand.shape:
        raise ValueError(f"Dimensions différentes : {ref.shape} et {cand.shape}")
    return float(np.linalg.norm(ref - cand))


def distance_to_score(d: float) -> float:
    """score = 1 - d / visage_echelle_distance, borné à [0, 1]."""
    return float(min(1.0, max(0.0, 1.0 - d / settings.visage_echelle_distance)))


def score(reference: Any, candidat: Any) -> float:
    """Score de similarité normalisé dans [0, 1] (1 = identique), contrat interfaces.py."""
    return distance_to_score(distance(reference, candidat))


def decide(reference: Any, candidat: Any) -> tuple[bool, float]:
    """(accepté, score) avec le seuil visage seul. Dans l'application, la décision finale
    est prise par decision/policy.py (P2), à partir du score."""
    s = score(reference, candidat)
    return s >= settings.visage_seuil, s


def verifier_visage(chemin_image: Any, encoding_stocke: list[float]) -> dict[str, Any]:
    """Adaptateur pour api/routes_access.py (P3).

    encoding_stocke : vecteur déchiffré (liste JSON). Lève FaceError si la photo est
    inexploitable (aucun visage, plusieurs visages, fichier illisible).
    """
    candidat = extract(chemin_image)
    d = distance(encoding_stocke, candidat)
    s = distance_to_score(d)
    return {"score": s, "distance": d, "accepte": s >= settings.visage_seuil}
