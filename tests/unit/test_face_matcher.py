"""Tests du score visage et du respect du contrat interfaces.py (P1)."""

from pathlib import Path

import numpy as np
import pytest

from app.biometrics.face import embedder, face_modality, matcher
from app.biometrics.interfaces import BiometricModality
from app.config import settings

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "visage"
A1 = FIXTURES / "sujet_01" / "1.jpg"
A2 = FIXTURES / "sujet_01" / "2.jpg"
B1 = FIXTURES / "sujet_02" / "1.jpg"
MODELES_OK = all(
    (settings.visage_modeles_dir / nom).is_file() for nom in (embedder.PREDICTEUR, embedder.RESNET)
)


def avec(*photos):
    presentes = MODELES_OK and all(p.is_file() for p in photos)
    return pytest.mark.skipif(not presentes, reason="fixtures visage ou modèles dlib absents")


def test_respecte_le_contrat():
    assert face_modality.nom == "visage"
    for methode in ("check_quality", "extract", "score"):
        assert callable(getattr(face_modality, methode))
    assert set(BiometricModality.__annotations__) == {"nom"}


def test_score_dans_0_1():
    rng = np.random.default_rng(0)
    a = rng.normal(size=128).astype(np.float32)
    assert face_modality.score(a, a) == pytest.approx(1.0)
    for _ in range(20):
        assert 0.0 <= face_modality.score(a, rng.normal(size=128).astype(np.float32)) <= 1.0


def test_echelle_de_distance():
    assert matcher.distance_to_score(0.0) == 1.0
    assert matcher.distance_to_score(0.6) == pytest.approx(0.5)
    assert matcher.distance_to_score(5.0) == 0.0


def test_accepte_une_liste_json():
    v = np.ones(128, np.float32)
    assert matcher.score(v.tolist(), v) == pytest.approx(1.0)


def test_dimensions_differentes():
    with pytest.raises(ValueError):
        matcher.distance(np.zeros(128), np.zeros(192))


@avec(A1, A2)
def test_meme_personne_acceptee():
    accepte, s = matcher.decide(face_modality.extract(A1), face_modality.extract(A2))
    assert accepte, s


@avec(A1, B1)
def test_personnes_differentes_refusees():
    accepte, s = matcher.decide(face_modality.extract(A1), face_modality.extract(B1))
    assert not accepte, s


@avec(A1, A2)
def test_adaptateur_api_verifier_visage():
    resultat = matcher.verifier_visage(str(A2), embedder.extraire_encoding(str(A1)))
    assert 0.0 <= resultat["score"] <= 1.0 and resultat["accepte"]
