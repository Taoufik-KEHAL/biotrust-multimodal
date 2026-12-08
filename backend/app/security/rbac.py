"""P3 : matrice rôles x zones."""

PERMISSIONS = {
    "magasinier": ["zone_A"],
    "chimiste": ["zone_A", "zone_B"],
    "responsable": ["zone_A", "zone_B"],
}

NIVEAUX_AUTH = {
    "zone_A": ["visage", "mot_de_passe"],
    "zone_B": ["visage", "voix"],
}


def verifier_acces(role: str, zone: str) -> bool:
    return zone in PERMISSIONS.get(role, [])


def get_niveau_auth(zone: str) -> list[str]:
    return NIVEAUX_AUTH.get(zone, [])
