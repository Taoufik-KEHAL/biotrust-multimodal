"""P4 : client de l'API backend, avec un mode démo qui simule les réponses.

Le mode démo permet de présenter le frontend sans lancer le backend ni installer les modèles
biométriques. Il ne compare pas réellement les échantillons : il renvoie des scores fictifs.

Contrat de l'API (backend/app/api/, P3) :
    POST   /auth/login (form) id, password       -> {"access_token", "role", "expire_dans"}
    POST   /challenge (form) id, zone                         -> {"nonce", "expire_le"}
    POST   /enroll    (multipart) id, nom, role, password, image, audio   -> 200   [enroleur]
    POST   /verify    (multipart) id, zone, nonce, image, [audio], [password]
                      -> {"acces_accorde", "score_visage", "score_voix", "score_fusionne", "motif"}
                      403 nonce invalide ou rejoué, 404 employé inconnu, 400 échantillon
    GET    /logs  [auditeur]          -> [{"horodatage", "evenement", "acteur", "resultat"}]
    DELETE /employe/{id}                                      -> 204   [enroleur]

[rôle] : en-tête « Authorization: Bearer <jeton> » obtenu par /auth/login.
401 sans jeton ou jeton invalide, 403 si le rôle ne permet pas l'action.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import requests

TIMEOUT_S = 60  # la première requête charge les modèles biométriques

# Copie de backend/app/decision/policy.py (ZONES), utilisée seulement par le mode démo.
ZONES_DEMO = {
    "A": {"roles": {"magasinier", "responsable"}, "poids": {"visage": 1.0},
          "seuil": 0.5, "mot_de_passe": True},
    "B": {"roles": {"chimiste", "responsable"}, "poids": {"visage": 0.6, "voix": 0.4},
          "seuil": 0.5, "mot_de_passe": False},
}


@dataclass
class Reponse:
    ok: bool
    statut: int
    donnees: dict | list | None = None
    erreur: str | None = None


class ApiClient:
    def __init__(self, base_url: str, demo: bool) -> None:
        self.base_url = base_url.rstrip("/")
        self.demo = demo
        self._demo_employes: dict[str, dict] = {}
        self._demo_journal: list[dict] = []
        self._demo_nonces: dict[str, tuple[str, str]] = {}
        self.jeton: str | None = None
        self.role: str | None = None

    # ------------------------------------------------------------------ outils
    def _appel(self, methode: str, chemin: str, **kwargs) -> Reponse:
        entetes = {"Authorization": f"Bearer {self.jeton}"} if self.jeton else {}
        try:
            r = requests.request(methode, f"{self.base_url}{chemin}", headers=entetes,
                                 timeout=TIMEOUT_S, **kwargs)
        except requests.RequestException as exc:
            return Reponse(False, 0, erreur=f"API injoignable : {exc}")
        try:
            donnees = r.json() if r.content else None
        except ValueError:
            donnees = None
        if not r.ok:
            detail = donnees.get("detail") if isinstance(donnees, dict) else r.text
            return Reponse(False, r.status_code, erreur=str(detail))
        return Reponse(True, r.status_code, donnees)

    def _journaliser_demo(self, evenement: str, acteur: str, resultat: str) -> None:
        self._demo_journal.append({
            "horodatage": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "evenement": evenement,
            "acteur": acteur,
            "resultat": resultat,
        })

    @staticmethod
    def _fichiers(image: bytes | None, audio: bytes | None) -> dict:
        fichiers = {}
        if image:
            fichiers["image"] = ("visage.jpg", image, "image/jpeg")
        if audio:
            fichiers["audio"] = ("voix.wav", audio, "audio/wav")
        return fichiers

    def _demo_exiger(self, role: str) -> Reponse | None:
        if self.role is None:
            return Reponse(False, 401, erreur="Authentification requise")
        if self.role != role:
            return Reponse(False, 403, erreur="Rôle insuffisant pour cette action")
        return None

    # ------------------------------------------------------------------ authentification
    def connexion(self, id: str, password: str) -> Reponse:
        if self.demo:
            role = next((r for r in ("enroleur", "auditeur") if id.startswith(r[:5])), None)
            if role is None or not password:
                return Reponse(False, 401, erreur="Identifiants invalides")
            r = Reponse(True, 200, {"access_token": "demo", "role": role, "expire_dans": 900})
        else:
            self.deconnexion()
            r = self._appel("POST", "/auth/login", data={"id": id, "password": password})
        if r.ok:
            self.jeton, self.role = r.donnees["access_token"], r.donnees["role"]
        return r

    def deconnexion(self) -> None:
        self.jeton = self.role = None

    # ------------------------------------------------------------------ routes
    def sante(self) -> Reponse:
        if self.demo:
            return Reponse(True, 200, {"status": "ok (démo)"})
        return self._appel("GET", "/health")

    def challenge(self, id: str, zone: str) -> Reponse:
        if self.demo:
            nonce = uuid.uuid4().hex
            self._demo_nonces[nonce] = (id, zone)
            expire = datetime.now(timezone.utc) + timedelta(seconds=60)
            return Reponse(True, 200, {"nonce": nonce, "expire_le": expire.isoformat()})
        return self._appel("POST", "/challenge", data={"id": id, "zone": zone})

    def enroler(self, id: str, nom: str, role: str, password: str,
                image: bytes, audio: bytes) -> Reponse:
        if self.demo:
            if refus := self._demo_exiger("enroleur"):
                return refus
            roles = set().union(*(z["roles"] for z in ZONES_DEMO.values()))
            if role not in roles:
                return Reponse(False, 400, erreur=f"Rôle inconnu : {role}")
            if id in self._demo_employes:
                return Reponse(False, 400, erreur="Cet ID existe déjà")
            self._demo_employes[id] = {"role": role, "password": password}
            self._journaliser_demo("enrolement", id, "succes")
            return Reponse(True, 200)
        donnees = {"id": id, "nom": nom, "role": role, "password": password}
        return self._appel("POST", "/enroll", data=donnees, files=self._fichiers(image, audio))

    def verifier(self, nonce: str, id: str, zone: str, image: bytes | None,
                 audio: bytes | None, password: str | None = None) -> Reponse:
        if self.demo:
            return self._verifier_demo(nonce, id, zone, audio, password)
        donnees = {"id": id, "zone": zone, "nonce": nonce}
        if password:
            donnees["password"] = password
        return self._appel("POST", "/verify", data=donnees, files=self._fichiers(image, audio))

    def _verifier_demo(self, nonce: str, id: str, zone: str, audio: bytes | None,
                       password: str | None) -> Reponse:
        if self._demo_nonces.pop(nonce, None) != (id, zone):
            self._journaliser_demo("tentative", id, "refus")
            return Reponse(False, 403, erreur="Requête rejouée ou nonce expiré")

        politique = ZONES_DEMO.get(zone)
        if politique is None:
            return Reponse(False, 400, erreur="Zone inconnue")
        employe = self._demo_employes.get(id)
        if employe is None:
            self._journaliser_demo("tentative", id, "refus")
            return Reponse(False, 404, erreur="Employé inconnu ou inactif")
        if "voix" in politique["poids"] and not audio:
            return Reponse(False, 400, erreur="Audio requis pour cette zone")
        if politique["mot_de_passe"] and not password:
            return Reponse(False, 400, erreur="Mot de passe requis")

        # Scores fictifs : le mode démo ne compare pas réellement les échantillons.
        scores = {"visage": round(random.uniform(0.75, 0.95), 3)}  # noqa: S311  # nosec B311
        if "voix" in politique["poids"]:
            scores["voix"] = round(random.uniform(0.65, 0.90), 3)  # noqa: S311  # nosec B311
        fusion = round(sum(scores[m] * p for m, p in politique["poids"].items()), 3)

        if employe["role"] not in politique["roles"]:
            motif = "role_non_autorise"
        elif politique["mot_de_passe"] and password != employe["password"]:
            motif = "mot_de_passe_invalide"
        elif fusion < politique["seuil"]:
            motif = "score_insuffisant"
        else:
            motif = None
        self._journaliser_demo("tentative", id, "refus" if motif else "succes")
        return Reponse(True, 200, {
            "acces_accorde": motif is None, "score_visage": scores["visage"],
            "score_voix": scores.get("voix"), "score_fusionne": fusion, "motif": motif,
        })

    def journal(self) -> Reponse:
        if self.demo:
            if refus := self._demo_exiger("auditeur"):
                return refus
            return Reponse(True, 200, list(reversed(self._demo_journal)))
        return self._appel("GET", "/logs")

    def revoquer(self, id: str) -> Reponse:
        if self.demo:
            if refus := self._demo_exiger("enroleur"):
                return refus
            if self._demo_employes.pop(id, None) is None:
                return Reponse(False, 404, erreur="Employé inconnu")
            self._journaliser_demo("revocation", id, "succes")
            return Reponse(True, 204)
        return self._appel("DELETE", f"/employe/{id}")
