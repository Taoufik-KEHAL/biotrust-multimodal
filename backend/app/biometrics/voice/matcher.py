import numpy as np

from .embedder import extract as _extract
from .preprocess import load_audio
from .quality import check_quality_result


def compare(probe, reference):
    p = np.asarray(probe, dtype=float)
    r = np.asarray(reference, dtype=float)
    cos = float(np.dot(p, r) / (np.linalg.norm(p) * np.linalg.norm(r)))
    return float(np.clip(cos, 0.0, 1.0))


def build_template(embeddings):
    m = np.mean(np.stack(embeddings), axis=0)
    return (m / np.linalg.norm(m)).astype("float32")


class VoiceModality:
    """Modalité voix conforme à BiometricModality (interfaces.py)."""

    nom = "voix"

    def check_quality(self, echantillon: bytes):
        return check_quality_result(load_audio(echantillon))

    def extract(self, echantillon: bytes) -> np.ndarray:
        return _extract(echantillon)

    def score(self, reference: np.ndarray, candidat: np.ndarray) -> float:
        return compare(candidat, reference)


def verifier_voix(chemin_audio, empreinte_stockee):
    """Adaptateur pour api/routes_access.py (P3).

    empreinte_stockee : vecteur déchiffré (liste JSON). Lève AcquisitionError si l'audio
    est inexploitable.
    """
    candidat = _extract(chemin_audio)
    return {"score": compare(candidat, empreinte_stockee)}
