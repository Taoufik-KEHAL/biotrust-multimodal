"""Tests du contrôle qualité visage (P1). Les tests sur photo sont ignorés sans fixtures."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.biometrics.face import quality
from app.biometrics.interfaces import QualityResult

PHOTO = Path(__file__).resolve().parents[1] / "fixtures" / "visage" / "sujet_01" / "1.jpg"
avec_photo = pytest.mark.skipif(not PHOTO.is_file(), reason="fixture visage absente")


def _photo_modifiee(transformation) -> bytes:
    img = transformation(cv2.imread(str(PHOTO)))
    return cv2.imencode(".jpg", img)[1].tobytes()


def test_image_sans_visage():
    resultat = quality.check_quality(np.full((300, 300, 3), 128, np.uint8))
    assert isinstance(resultat, QualityResult)
    assert not resultat.ok and "Aucun visage" in resultat.raison


def test_octets_invalides():
    resultat = quality.check_quality(b"pas une image")
    assert not resultat.ok and resultat.raison


def test_mesures_de_base():
    gris = np.zeros((10, 10), np.uint8)
    assert quality.sharpness(gris) == 0.0
    assert quality.brightness(gris + 100) == pytest.approx(100.0)


@avec_photo
def test_photo_correcte_acceptee():
    resultat = quality.check_quality(PHOTO)
    assert resultat.ok, resultat.raison
    assert resultat.raison is None


@avec_photo
def test_photo_floue_refusee():
    resultat = quality.check_quality(_photo_modifiee(lambda i: cv2.GaussianBlur(i, (0, 0), 8)))
    assert not resultat.ok and "floue" in resultat.raison


@avec_photo
def test_photo_sombre_refusee():
    resultat = quality.check_quality(_photo_modifiee(lambda i: (i * 0.2).astype(np.uint8)))
    assert not resultat.ok


@avec_photo
def test_deux_visages_refuses():
    resultat = quality.check_quality(_photo_modifiee(lambda i: np.hstack([i, i])))
    assert not resultat.ok and "2 visages" in resultat.raison
