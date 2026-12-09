"""P1 : modalité visage, conforme au contrat biometrics/interfaces.py.

    from app.biometrics.face import face_modality as visage

    resultat = visage.check_quality(image_bytes)        # QualityResult(ok, raison)
    reference = visage.extract(image_bytes)             # np.ndarray float32 (128,)
    s = visage.score(reference, visage.extract(autre))  # dans [0, 1]
"""

from __future__ import annotations

from typing import Any

import numpy as np

from app.biometrics.face import embedder, matcher, quality
from app.biometrics.face.detector import FaceError
from app.biometrics.interfaces import QualityResult


class FaceModality:
    """Implémentation de BiometricModality pour le visage."""

    nom = "visage"  # clé utilisée par decision/fusion.py et decision/policy.py

    def check_quality(self, echantillon: Any) -> QualityResult:
        return quality.check_quality(echantillon)

    def extract(self, echantillon: Any) -> np.ndarray:
        return embedder.extract(echantillon)

    def score(self, reference: np.ndarray, candidat: np.ndarray) -> float:
        return matcher.score(reference, candidat)


face_modality = FaceModality()

__all__ = ["FaceError", "FaceModality", "face_modality"]
