"""P1 : contrôle qualité de la capture (un seul visage, taille, netteté, luminosité).

Refuse un échantillon inexploitable avant toute extraction (situation dégradée) et donne
une raison en français, affichable telle quelle à l'utilisateur.
"""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from app.biometrics.face.detector import FaceError, crop_face, detect_faces, load_image
from app.biometrics.interfaces import QualityResult
from app.config import settings


def sharpness(gris: np.ndarray) -> float:
    """Variance du Laplacien : une valeur faible signifie une image floue."""
    return float(cv2.Laplacian(gris, cv2.CV_64F).var())


def brightness(gris: np.ndarray) -> float:
    """Moyenne des niveaux de gris (0 = noir, 255 = blanc)."""
    return float(gris.mean())


def measure(echantillon: Any) -> dict[str, float]:
    """Mesures brutes, utiles pour le rapport et pour régler les seuils."""
    rgb = load_image(echantillon)
    boites = detect_faces(rgb)
    mesures: dict[str, float] = {"n_visages": len(boites)}
    if len(boites) == 1:
        haut, droite, bas, gauche = boites[0]
        visage = crop_face(rgb, boites[0], marge=0.0)
        # Taille fixe pour que la netteté soit comparable d'une image à l'autre
        visage = cv2.resize(visage, (160, 160), interpolation=cv2.INTER_AREA)
        gris = cv2.cvtColor(visage, cv2.COLOR_RGB2GRAY)
        mesures.update(
            taille=float(min(bas - haut, droite - gauche)),
            nettete=sharpness(gris),
            luminosite=brightness(gris),
        )
    return mesures


def check_quality(echantillon: Any) -> QualityResult:
    """QualityResult(ok=True) si la photo est exploitable, sinon ok=False et la raison."""
    try:
        m = measure(echantillon)
    except FaceError as exc:
        return QualityResult(ok=False, raison=str(exc))

    if m["n_visages"] == 0:
        return QualityResult(False, "Aucun visage détecté. Placez-vous face à la caméra.")
    if m["n_visages"] > 1:
        n = int(m["n_visages"])
        return QualityResult(False, f"{n} visages détectés : une seule personne doit être visible.")
    if m["taille"] < settings.visage_taille_min:
        return QualityResult(
            False, f"Visage trop petit ({m['taille']:.0f} px). Rapprochez-vous de la caméra."
        )
    if m["nettete"] < settings.visage_nettete_min:
        return QualityResult(False, f"Image floue (netteté {m['nettete']:.0f}). Restez immobile.")
    if m["luminosite"] < settings.visage_luminosite_min:
        return QualityResult(False, f"Image trop sombre (luminosité {m['luminosite']:.0f}).")
    if m["luminosite"] > settings.visage_luminosite_max:
        return QualityResult(False, f"Image trop claire (luminosité {m['luminosite']:.0f}).")
    return QualityResult(ok=True)
