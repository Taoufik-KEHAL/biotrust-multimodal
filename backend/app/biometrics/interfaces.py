"""Contrat commun aux modalités biométriques (P1 visage, P2 voix).

Les deux modalités exposent la même interface : P2 (décision) et P3 (API) n'ont pas
besoin de savoir s'il s'agit d'un visage ou d'une voix.
"""

from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class QualityResult:
    ok: bool
    raison: str | None = None  # ex. "aucun visage détecté", "audio trop court"


class BiometricModality(Protocol):
    nom: str  # "visage" ou "voix"

    def check_quality(self, echantillon: bytes) -> QualityResult:
        """Refuse un échantillon inexploitable avant toute extraction (situation dégradée)."""
        ...

    def extract(self, echantillon: bytes) -> np.ndarray:
        """Retourne le descripteur (vecteur). Ne conserve jamais l'échantillon brut."""
        ...

    def score(self, reference: np.ndarray, candidat: np.ndarray) -> float:
        """Score de similarité normalisé dans [0, 1] (1 = identique)."""
        ...
