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


settings = Settings()
