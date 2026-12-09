"""Télécharge les deux modèles dlib du module visage (P1) dans backend/models/.

Usage (depuis la racine du dépôt) :
    python scripts/download_face_models.py

Les fichiers .dat (environ 100 Mo décompressés) sont exclus de Git par le .gitignore.
Source : dépôt officiel de l'auteur de dlib (github.com/davisking/dlib-models).
L'intégrité de chaque fichier est vérifiée par SHA-256 avant d'être utilisé.
"""

from __future__ import annotations

import argparse
import bz2
import hashlib
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SOURCE = "https://raw.githubusercontent.com/davisking/dlib-models/master/"

# nom du fichier -> SHA-256 du fichier décompressé
MODELES = {
    "shape_predictor_5_face_landmarks.dat":
        "c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888",
    "dlib_face_recognition_resnet_model_v1.dat":
        "55533b28a95800a551ba546ba62fe69625c7e95a7061c338adffead08719da30",
}


def _sha256(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def telecharger(dossier: Path) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, empreinte in MODELES.items():
        cible = dossier / nom
        if cible.is_file() and _sha256(cible.read_bytes()) == empreinte:
            print(f"Déjà présent : {cible}")
            continue
        url = f"{SOURCE}{nom}.bz2"
        print(f"Téléchargement de {url} ...")
        # URL https fixe (constante ci-dessus) ; le contenu est vérifié par SHA-256.
        with urllib.request.urlopen(url, timeout=120) as reponse:  # noqa: S310
            donnees = bz2.decompress(reponse.read())
        if _sha256(donnees) != empreinte:
            raise SystemExit(f"Empreinte SHA-256 incorrecte pour {nom} : fichier refusé.")
        cible.write_bytes(donnees)
        print(f"OK : {cible}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dossier", type=Path, default=RACINE / "backend" / "models")
    telecharger(parser.parse_args().dossier)


if __name__ == "__main__":
    main()
