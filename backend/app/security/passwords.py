"""P3 : hachage bcrypt (méthode alternative non biométrique)."""

import bcrypt


def hasher_password(password: str) -> str:
    sel = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), sel).decode("utf-8")


def verifier_password(password: str, hash_stocke: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_stocke.encode("utf-8"))
    except Exception:
        return False
