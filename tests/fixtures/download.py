"""Télécharge les jeux de données de recherche et construit les sujets virtuels de test.

Usage (depuis la racine du dépôt) :
    pip install scikit-learn soundfile
    python tests/fixtures/download.py --personnes 10 --echantillons 5

Résultat (exclu de Git) :
    tests/fixtures/visage/sujet_01/1.jpg ... 5.jpg
    tests/fixtures/voix/sujet_01/1.wav ... 5.wav
    tests/fixtures/sujets.csv   (correspondance sujet virtuel -> sources)

Sources :
    Visage : Labeled Faces in the Wild (LFW), version alignée « funneled », via scikit-learn.
             Usage réservé à la recherche. http://vis-www.cs.umass.edu/lfw/
    Voix   : Mini LibriSpeech, dev-clean-2 (OpenSLR 31), licence CC BY 4.0.
             https://www.openslr.org/31/

Sujets virtuels (chimériques) : le visage du sujet N vient d'une personne de LFW et sa voix d'un
locuteur de LibriSpeech. Il n'existe pas de jeu libre avec le visage et la voix des mêmes
personnes. Cette limite doit être mentionnée dans le rapport d'évaluation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import tarfile
import urllib.request
from pathlib import Path

ICI = Path(__file__).resolve().parent
CACHE = ICI / ".cache"

LIBRISPEECH_MIROIRS = [
    "https://openslr.elda.org/resources/31/",
    "https://openslr.trmal.net/resources/31/",
]
LIBRISPEECH_ARCHIVE = "dev-clean-2.tar.gz"


# ---------------------------------------------------------------- visage (LFW)
def telecharger_lfw(min_par_personne: int) -> Path:
    """Télécharge LFW via scikit-learn et renvoie le dossier des images alignées."""
    from sklearn.datasets import fetch_lfw_people

    fetch_lfw_people(data_home=CACHE, min_faces_per_person=min_par_personne,
                     funneled=True, download_if_missing=True)
    return CACHE / "lfw_home" / "lfw_funneled"


def choisir_identites(racine: Path, extension: str, n_personnes: int,
                      n_echantillons: int) -> list[tuple[str, list[Path]]]:
    """Sélection déterministe : identités triées ayant au moins n_echantillons fichiers."""
    choix = []
    for dossier in sorted(p for p in racine.iterdir() if p.is_dir()):
        fichiers = sorted(dossier.rglob(f"*{extension}"))
        if len(fichiers) >= n_echantillons:
            choix.append((dossier.name, fichiers[:n_echantillons]))
        if len(choix) == n_personnes:
            break
    if len(choix) < n_personnes:
        raise SystemExit(f"Seulement {len(choix)} identités avec {n_echantillons} "
                         f"échantillons dans {racine}.")
    return choix


# ---------------------------------------------------------------- voix (LibriSpeech)
def _md5(fichier: Path) -> str:
    h = hashlib.md5()  # noqa: S324 (contrôle d'intégrité du téléchargement, pas de sécurité)
    with fichier.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def telecharger_librispeech() -> Path:
    """Télécharge et décompresse Mini LibriSpeech dev-clean-2, avec contrôle MD5."""
    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / LIBRISPEECH_ARCHIVE
    dossier = CACHE / "LibriSpeech" / "dev-clean-2"
    if dossier.exists():
        return dossier

    derniere_erreur = None
    for miroir in LIBRISPEECH_MIROIRS:
        try:
            if not archive.exists():
                print(f"Téléchargement de {miroir}{LIBRISPEECH_ARCHIVE} (environ 126 Mo)...")
                urllib.request.urlretrieve(miroir + LIBRISPEECH_ARCHIVE, archive)
            with urllib.request.urlopen(miroir + "md5sum.txt", timeout=30) as r:
                sommes = dict(
                    reversed(ligne.split()) for ligne in r.read().decode().splitlines() if ligne
                )
            if sommes.get(LIBRISPEECH_ARCHIVE) != _md5(archive):
                archive.unlink()
                raise ValueError("somme MD5 incorrecte")
            break
        except Exception as exc:  # noqa: BLE001 (on essaie le miroir suivant)
            derniere_erreur = exc
            print(f"Échec avec {miroir} : {exc}")
    else:
        raise SystemExit(f"Téléchargement impossible : {derniere_erreur}")

    with tarfile.open(archive) as tar:
        tar.extractall(CACHE, filter="data")
    return dossier


def convertir_en_wav(source: Path, destination: Path) -> None:
    """FLAC 16 kHz (LibriSpeech) vers WAV 16 kHz mono, format attendu par voice/preprocess.py."""
    import soundfile as sf

    donnees, frequence = sf.read(source)
    sf.write(destination, donnees, frequence, subtype="PCM_16")


# ---------------------------------------------------------------- sujets virtuels
def construire(n_personnes: int, n_echantillons: int) -> None:
    visages = choisir_identites(telecharger_lfw(n_echantillons), ".jpg",
                                n_personnes, n_echantillons)
    voix = choisir_identites(telecharger_librispeech(), ".flac", n_personnes, n_echantillons)

    for sous_dossier in ("visage", "voix"):
        shutil.rmtree(ICI / sous_dossier, ignore_errors=True)

    lignes = []
    paires = zip(visages, voix, strict=True)
    for i, ((personne, images), (locuteur, audios)) in enumerate(paires, 1):
        sujet = f"sujet_{i:02d}"
        (ICI / "visage" / sujet).mkdir(parents=True)
        (ICI / "voix" / sujet).mkdir(parents=True)
        for j, image in enumerate(images, 1):
            shutil.copy(image, ICI / "visage" / sujet / f"{j}.jpg")
        for j, audio in enumerate(audios, 1):
            convertir_en_wav(audio, ICI / "voix" / sujet / f"{j}.wav")
        lignes.append({"sujet": sujet, "visage_lfw": personne, "voix_librispeech": locuteur})

    with (ICI / "sujets.csv").open("w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=["sujet", "visage_lfw", "voix_librispeech"])
        ecrivain.writeheader()
        ecrivain.writerows(lignes)

    print(f"{n_personnes} sujets virtuels x {n_echantillons} échantillons créés dans {ICI}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--personnes", type=int, default=10)
    parser.add_argument("--echantillons", type=int, default=5)
    args = parser.parse_args()
    construire(args.personnes, args.echantillons)


if __name__ == "__main__":
    main()
