"""Tests du détecteur de visage (P1). Les tests sur photo utilisent les fixtures locales
générées par tests/fixtures/download.py et sont ignorés si elles sont absentes (CI)."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.biometrics.face import detector
from app.biometrics.face.detector import FaceError

PHOTO = Path(__file__).resolve().parents[1] / "fixtures" / "visage" / "sujet_01" / "1.jpg"
avec_photo = pytest.mark.skipif(not PHOTO.is_file(), reason="fixture visage absente")


def _jpeg(img: np.ndarray) -> bytes:
    return cv2.imencode(".jpg", img)[1].tobytes()


def test_charge_octets_jpeg_en_rgb():
    bgr = np.zeros((50, 60, 3), np.uint8)
    bgr[:, :, 2] = 255  # rouge en BGR
    rgb = detector.load_image(_jpeg(bgr))
    assert rgb.shape == (50, 60, 3) and rgb.dtype == np.uint8
    assert rgb[..., 0].mean() > 200 and rgb[..., 2].mean() < 50


def test_charge_gris_et_rgba():
    assert detector.load_image(np.zeros((40, 40), np.uint8)).shape == (40, 40, 3)
    assert detector.load_image(np.zeros((40, 40, 4), np.uint8)).shape == (40, 40, 3)


def test_reduit_les_grandes_images():
    img = detector.load_image(np.zeros((3000, 1500, 3), np.uint8))
    assert max(img.shape[:2]) == 1280


@pytest.mark.parametrize("mauvais", [b"pas une image", b"", 42, np.zeros((4, 4, 2), np.uint8)])
def test_donnees_invalides_refusees(mauvais):
    with pytest.raises(FaceError):
        detector.load_image(mauvais)


def test_fichier_absent(tmp_path):
    with pytest.raises(FaceError, match="introuvable"):
        detector.load_image(tmp_path / "absent.jpg")


def test_aucun_visage():
    vide = np.full((300, 300, 3), 128, np.uint8)
    assert detector.detect_faces(vide) == []
    with pytest.raises(FaceError, match="Aucun visage"):
        detector.detect_single_face(vide)


def test_recadrage_reste_dans_l_image():
    img = np.zeros((100, 100, 3), np.uint8)
    assert detector.crop_face(img, (0, 50, 50, 0)).shape == (60, 60, 3)


@avec_photo
def test_un_visage_sur_la_photo():
    rgb = detector.load_image(PHOTO)
    haut, droite, bas, gauche = detector.detect_single_face(rgb)
    assert 0 <= haut < bas <= rgb.shape[0] and 0 <= gauche < droite <= rgb.shape[1]
    assert np.array_equal(detector.load_image(PHOTO.read_bytes()), rgb)


@avec_photo
def test_deux_visages_refuses():
    rgb = detector.load_image(PHOTO)
    double = np.hstack([rgb, rgb])
    with pytest.raises(FaceError, match="2 visages"):
        detector.detect_single_face(double)
