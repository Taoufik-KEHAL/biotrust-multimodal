"""Tests de l'extraction du vecteur 128D (P1).

Les tests sur photo demandent les fixtures locales et les modèles dlib
(python scripts/download_face_models.py) ; ils sont ignorés sinon (CI).
"""

from pathlib import Path

import numpy as np
import pytest

from app.biometrics.face import embedder
from app.biometrics.face.detector import FaceError
from app.config import settings

PHOTO = Path(__file__).resolve().parents[1] / "fixtures" / "visage" / "sujet_01" / "1.jpg"
MODELES_OK = all(
    (settings.visage_modeles_dir / nom).is_file() for nom in (embedder.PREDICTEUR, embedder.RESNET)
)
avec_photo = pytest.mark.skipif(
    not (PHOTO.is_file() and MODELES_OK), reason="fixture visage ou modèles dlib absents"
)


def test_image_sans_visage():
    with pytest.raises(FaceError, match="Aucun visage"):
        embedder.extract(np.full((300, 300, 3), 128, np.uint8))


def test_adaptateur_api_renvoie_none():
    assert embedder.extraire_encoding(b"pas une image") is None


def test_modeles_absents_message_clair(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "visage_modeles_dir", tmp_path)
    embedder._modeles.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="download_face_models"):
            embedder._modeles()
    finally:
        embedder._modeles.cache_clear()


@avec_photo
def test_vecteur_128d():
    vecteur = embedder.extract(PHOTO)
    assert vecteur.shape == (embedder.DIMENSION,) and vecteur.dtype == np.float32
    assert np.allclose(embedder.extract(PHOTO.read_bytes()), vecteur, atol=1e-6)


@avec_photo
def test_adaptateur_api_liste_json():
    encoding = embedder.extraire_encoding(str(PHOTO))
    assert isinstance(encoding, list) and len(encoding) == embedder.DIMENSION
    assert all(isinstance(x, float) for x in encoding)
