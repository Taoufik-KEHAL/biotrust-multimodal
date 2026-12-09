"""Crée un compte d'administration (enrôleur ou auditeur).

Usage (depuis la racine du dépôt) :
    python scripts/creer_admin.py --id admin_enrol --role enroleur
    python scripts/creer_admin.py --id admin_audit --role auditeur

Le mot de passe est demandé au clavier (jamais en argument, pour qu'il n'apparaisse pas dans
l'historique du terminal) et stocké haché avec bcrypt. Le compte n'a aucune donnée biométrique
et n'a accès à aucune zone : il sert uniquement aux actions d'administration.
"""

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.security.auth import ROLES_ADMIN  # noqa: E402
from app.security.passwords import hasher_password  # noqa: E402
from app.storage.db import ajouter_employe, get_employe, init_db  # noqa: E402

LONGUEUR_MIN = 12


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--id", required=True)
    parser.add_argument("--role", required=True, choices=sorted(ROLES_ADMIN))
    parser.add_argument("--nom", default=None)
    args = parser.parse_args()

    init_db()
    if get_employe(args.id) is not None:
        sys.exit(f"Le compte {args.id} existe déjà.")

    mot_de_passe = getpass.getpass("Mot de passe : ")
    if len(mot_de_passe) < LONGUEUR_MIN:
        sys.exit(f"Mot de passe trop court ({LONGUEUR_MIN} caractères minimum).")
    if getpass.getpass("Confirmation : ") != mot_de_passe:
        sys.exit("Les deux saisies ne correspondent pas.")

    ajouter_employe(args.id, args.nom or args.id, args.role,
                    password_hash=hasher_password(mot_de_passe))
    print(f"Compte {args.id} ({args.role}) créé.")


if __name__ == "__main__":
    main()
