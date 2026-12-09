"""P1 : chargement de l'image et détection du visage (détecteur HOG de dlib).

L'alignement est fait dans embedder.py à partir de 5 repères faciaux, juste avant le calcul
du vecteur 128D. Ici, on ne renvoie que la boîte du visage.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import dlib
import numpy as np

from app.config import settings

Boite = tuple[int, int, int, int]  # (haut, droite, bas, gauche)


class FaceError(ValueError):
    """Capture inexploitable. Le message est en français et peut être renvoyé tel quel (422)."""


def load_image(echantillon: Any) -> np.ndarray:
    """Renvoie une image RGB uint8 à partir d'octets, d'un chemin ou d'un tableau numpy.

    - bytes : contenu d'un fichier JPEG ou PNG (UploadFile.read() côté API) ;
    - str ou Path : chemin d'un fichier image (fichier temporaire de l'API) ;
    - np.ndarray : image déjà chargée, RGB, RGBA ou niveaux de gris.
    L'image n'est jamais écrite sur disque : elle ne vit qu'en mémoire.
    """
    if isinstance(echantillon, np.ndarray):
        img = echantillon
        if img.ndim == 2:
            img = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_GRAY2RGB)
        elif img.ndim == 3 and img.shape[2] == 4:
            img = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGBA2RGB)
        elif img.ndim != 3 or img.shape[2] != 3:
            raise FaceError("Format d'image non reconnu.")
        img = img.astype(np.uint8, copy=False)
    else:
        if isinstance(echantillon, (str, os.PathLike)):
            chemin = Path(echantillon)
            if not chemin.is_file():
                raise FaceError("Fichier image introuvable.")
            tampon = np.fromfile(str(chemin), dtype=np.uint8)  # gère les accents sous Windows
        elif isinstance(echantillon, (bytes, bytearray, memoryview)):
            tampon = np.frombuffer(bytes(echantillon), dtype=np.uint8)
        else:
            raise FaceError(f"Type de donnée non supporté : {type(echantillon).__name__}.")
        bgr = cv2.imdecode(tampon, cv2.IMREAD_COLOR) if tampon.size else None
        if bgr is None:
            raise FaceError("Impossible de décoder l'image (JPEG ou PNG attendu).")
        img = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    cote_max = settings.visage_cote_max_image
    h, w = img.shape[:2]
    if max(h, w) > cote_max:
        echelle = cote_max / max(h, w)
        taille = (int(w * echelle), int(h * echelle))
        img = cv2.resize(img, taille, interpolation=cv2.INTER_AREA)
    return np.ascontiguousarray(img)


@lru_cache(maxsize=1)
def _detecteur() -> Any:
    return dlib.get_frontal_face_detector()


def detect_faces(rgb: np.ndarray) -> list[Boite]:
    """Boîtes des visages détectés avec une confiance suffisante, bornées à l'image.

    Les détections de faible confiance (score dlib < visage_score_detection_min) sont
    ignorées : sinon un faux positif (motif, arrière-plan) fait refuser une photo valide
    pour « plusieurs visages ».
    """
    h, w = rgb.shape[:2]
    rects, scores, _ = _detecteur().run(rgb, settings.visage_surechantillonnage, 0.0)
    return [
        (max(r.top(), 0), min(r.right(), w), min(r.bottom(), h), max(r.left(), 0))
        for r, score in zip(rects, scores, strict=True)
        if score >= settings.visage_score_detection_min
    ]


def detect_single_face(rgb: np.ndarray) -> Boite:
    """La boîte du visage unique. Lève FaceError s'il y a zéro ou plusieurs visages."""
    boites = detect_faces(rgb)
    if not boites:
        raise FaceError("Aucun visage détecté. Placez-vous face à la caméra.")
    if len(boites) > 1:
        raise FaceError(f"{len(boites)} visages détectés : une seule personne doit être visible.")
    return boites[0]


def crop_face(rgb: np.ndarray, boite: Boite, marge: float = 0.2) -> np.ndarray:
    """Recadre le visage avec une marge (proportion de la taille de la boîte)."""
    haut, droite, bas, gauche = boite
    mh, mw = int((bas - haut) * marge), int((droite - gauche) * marge)
    h, w = rgb.shape[:2]
    return rgb[max(0, haut - mh):min(h, bas + mh), max(0, gauche - mw):min(w, droite + mw)].copy()
