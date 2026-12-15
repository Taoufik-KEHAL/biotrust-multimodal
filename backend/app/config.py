"""Paramètres de l'application : seuils, poids de fusion, chemins.

Les valeurs peuvent être surchargées par variables d'environnement ou par le fichier .env.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR.parent / ".env", extra="ignore")

    app_env: str = "dev"

    # Chemins (exclus de Git, créés automatiquement)
    db_path: Path = BACKEND_DIR / "data" / "bio.db"
    key_path: Path = BACKEND_DIR / "secrets" / "secret.key"

    # Fusion (P2)
    poids_visage: float = 0.6
    poids_voix: float = 0.4
    seuil_fusion: float = 0.7

    # Anti-rejeu (P3)
    nonce_ttl_seconds: int = 60

    # Authentification des actions d'administration (P3) : jeton JWT HS256
    jwt_key_path: Path = BACKEND_DIR / "secrets" / "jwt.key"  # créée automatiquement
    jwt_ttl_seconds: int = 900  # 15 minutes

    # Visage (P1) : seuils provisoires, à confirmer avec evaluation/eval_face.py
    visage_seuil: float = 0.5  # score >= seuil -> même personne (visage seul)
    visage_echelle_distance: float = 1.2  # score = 1 - distance / 1.2 ; distance 0.6 -> 0.5
    visage_surechantillonnage: int = 1  # détecteur HOG : 1 = visages de 40 px et plus
    visage_score_detection_min: float = 0.5  # confiance HOG minimale (écarte les faux positifs)
    visage_cote_max_image: int = 1280  # les grandes photos sont réduites avant détection
    visage_taille_min: int = 80  # côté minimal du visage, en pixels
    visage_nettete_min: float = 20.0  # variance du Laplacien, calibré sur LFW (eval_face.py)
    visage_luminosite_min: float = 60.0  # moyenne des niveaux de gris (0-255)
    visage_luminosite_max: float = 200.0
    visage_jitters: int = 1  # ré-échantillonnages pour le vecteur 128D (1 = rapide)
    visage_modeles_dir: Path = BACKEND_DIR / "models"  # fichiers .dat de dlib, hors Git


settings = Settings()
