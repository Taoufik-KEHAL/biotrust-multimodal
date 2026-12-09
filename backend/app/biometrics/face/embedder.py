"""P1 : extraction du descripteur facial, vecteur 128D (réseau ResNet de dlib).

Le visage est d'abord aligné grâce à 5 repères faciaux (yeux, nez), puis le réseau calcule
un vecteur de 128 valeurs. Seul ce vecteur est conservé : l'image n'est jamais stockée.
Les modèles se téléchargent avec : python scripts/download_face_models.py
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import dlib
import numpy as np

from app.biometrics.face.detector import FaceError, detect_single_face, load_image
from app.config import settings

DIMENSION = 128
PREDICTEUR = "shape_predictor_5_face_landmarks.dat"
RESNET = "dlib_face_recognition_resnet_model_v1.dat"


@lru_cache(maxsize=1)
def _modeles() -> tuple[Any, Any]:
    """Charge les deux modèles au premier appel (les tests sans photo n'en ont pas besoin)."""
    dossier = settings.visage_modeles_dir
    manquants = [nom for nom in (PREDICTEUR, RESNET) if not (dossier / nom).is_file()]
    if manquants:
        raise RuntimeError(
            f"Modèles dlib absents de {dossier} : {', '.join(manquants)}. "
            "Lancer : python scripts/download_face_models.py"
        )
    return (
        dlib.shape_predictor(str(dossier / PREDICTEUR)),
        dlib.face_recognition_model_v1(str(dossier / RESNET)),
    )


def extract(echantillon: Any) -> np.ndarray:
    """Vecteur 128D (float32) du visage unique de l'image. Lève FaceError sinon."""
    rgb = load_image(echantillon)
    haut, droite, bas, gauche = detect_single_face(rgb)
    predicteur, resnet = _modeles()
    reperes = predicteur(rgb, dlib.rectangle(gauche, haut, droite, bas))
    vecteur = resnet.compute_face_descriptor(rgb, reperes, settings.visage_jitters)
    return np.asarray(vecteur, dtype=np.float32)


def extraire_encoding(chemin_image: Any) -> list[float] | None:
    """Adaptateur pour api/routes_enrollment.py (P3).

    Renvoie le vecteur sous forme de liste (sérialisable en JSON avant le chiffrement
    Fernet de security/crypto.py), ou None si l'image est inexploitable.
    """
    try:
        return extract(chemin_image).tolist()
    except FaceError:
        return None
