"""P3 : chiffrement Fernet des descripteurs au repos."""

import json

from cryptography.fernet import Fernet

from app.config import settings


def _charger_ou_creer_cle() -> Fernet:
    chemin_cle = settings.key_path
    chemin_cle.parent.mkdir(parents=True, exist_ok=True)

    if chemin_cle.exists():
        with open(chemin_cle, "rb") as f:
            cle = f.read()
    else:
        cle = Fernet.generate_key()
        with open(chemin_cle, "wb") as f:
            f.write(cle)
    return Fernet(cle)


_fernet = _charger_ou_creer_cle()


def chiffrer_vecteur(vecteur: list) -> str:
    data = json.dumps(vecteur).encode("utf-8")
    return _fernet.encrypt(data).decode("utf-8")


def dechiffrer_vecteur(token: str) -> list:
    data = _fernet.decrypt(token.encode("utf-8"))
    return json.loads(data.decode("utf-8"))
