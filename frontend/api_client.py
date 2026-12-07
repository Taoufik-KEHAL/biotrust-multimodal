"""P4 : client de l'API backend, avec un mode démo qui simule les réponses.

Le mode démo permet de développer et de présenter le frontend avant que les routes de P3
soient implémentées. Il ne stocke aucune donnée biométrique : il renvoie des réponses fictives.

Contrat d'API supposé (à aligner avec P3, voir docs/architecture.md) :
    POST   /challenge            -> {"nonce": str, "expire_le": str}
    POST   /enroll   (multipart) nonce, employe_id, nom, role, visage, voix -> 201
    POST   /verify   (multipart) nonce, employe_id, zone, visage, voix
                                 -> {"acces_accorde": bool, "score_visage": float,
                                     "score_voix": float, "score_fusionne": float, "motif": str}
    GET    /logs                 -> [{"horodatage", "evenement", "acteur", "resultat"}]
    DELETE /employe/{id}         -> 204
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import requests

TIMEOUT_S = 15

# Matrice rôles x zones de docs/cas_usage.md (utilisée seulement par le mode démo).
ZONES_PAR_ROLE = {
    "operateur": {"Z1", "Z2"},
    "technicien": {"Z1", "Z2", "Z3"},
    "pharmacien": {"Z1", "Z2", "Z3", "Z4"},
    "securite": {"Z1"},
}
SEUILS_DEMO = {"Z1": 0.0, "Z2": 0.60, "Z3": 0.70, "Z4": 0.80}


@dataclass
class Reponse:
    ok: bool
    statut: int
    donnees: dict | list | None = None
    erreur: str | None = None


class ApiClient:
    def __init__(self, base_url: str, demo: bool, jeton: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.demo = demo
        self.jeton = jeton
        self._demo_employes: dict[str, dict] = {}
        self._demo_journal: list[dict] = []
        self._demo_nonces: set[str] = set()

    # ------------------------------------------------------------------ outils
    def _entetes(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.jeton}"} if self.jeton else {}

    def _appel(self, methode: str, chemin: str, **kwargs) -> Reponse:
        try:
            r = requests.request(
                methode, f"{self.base_url}{chemin}", headers=self._entetes(),
                timeout=TIMEOUT_S, **kwargs,
            )
        except requests.RequestException as exc:
            return Reponse(False, 0, erreur=f"API injoignable : {exc}")
        if r.status_code == 501:
            return Reponse(False, 501, erreur="Route pas encore implémentée côté backend (501).")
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

    # ------------------------------------------------------------------ routes
    def sante(self) -> Reponse:
        if self.demo:
            return Reponse(True, 200, {"status": "ok (démo)"})
        return self._appel("GET", "/health")

    def challenge(self) -> Reponse:
        if self.demo:
            nonce = uuid.uuid4().hex
            self._demo_nonces.add(nonce)
            expire = datetime.now(timezone.utc) + timedelta(seconds=60)
            return Reponse(True, 200, {"nonce": nonce, "expire_le": expire.isoformat()})
        return self._appel("POST", "/challenge")

    def _consommer_nonce_demo(self, nonce: str) -> bool:
        if nonce in self._demo_nonces:
            self._demo_nonces.remove(nonce)
            return True
        return False

    def enroler(self, nonce: str, employe_id: str, nom: str, role: str,
                visage: bytes, voix: bytes) -> Reponse:
        if self.demo:
            if not self._consommer_nonce_demo(nonce):
                self._journaliser_demo("enrolement", employe_id, "refus (nonce)")
                return Reponse(False, 401, erreur="Nonce invalide ou déjà utilisé.")
            self._demo_employes[employe_id] = {"role": role}
            self._journaliser_demo("enrolement", employe_id, "succes")
            return Reponse(True, 201, {"employe_id": employe_id})
        fichiers = {
            "visage": ("visage.jpg", visage, "image/jpeg"),
            "voix": ("voix.wav", voix, "audio/wav"),
        }
        donnees = {"nonce": nonce, "employe_id": employe_id, "nom": nom, "role": role}
        return self._appel("POST", "/enroll", data=donnees, files=fichiers)

    def verifier(self, nonce: str, employe_id: str, zone: str,
                 visage: bytes | None, voix: bytes | None) -> Reponse:
        if self.demo:
            return self._verifier_demo(nonce, employe_id, zone)
        fichiers = {}
        if visage:
            fichiers["visage"] = ("visage.jpg", visage, "image/jpeg")
        if voix:
            fichiers["voix"] = ("voix.wav", voix, "audio/wav")
        donnees = {"nonce": nonce, "employe_id": employe_id, "zone": zone}
        return self._appel("POST", "/verify", data=donnees, files=fichiers)

    def _verifier_demo(self, nonce: str, employe_id: str, zone: str) -> Reponse:
        if not self._consommer_nonce_demo(nonce):
            self._journaliser_demo("tentative", employe_id, "refus (rejeu)")
            return Reponse(True, 200, {"acces_accorde": False, "motif": "Accès refusé."})
        employe = self._demo_employes.get(employe_id)
        if employe is None:
            self._journaliser_demo("tentative", employe_id, "refus (inconnu)")
            return Reponse(True, 200, {"acces_accorde": False, "motif": "Accès refusé."})
        # Scores fictifs : l'enrôlé obtient des scores élevés.
        sv = round(random.uniform(0.75, 0.95), 3)  # noqa: S311  # nosec B311 (simulation)
        sx = round(random.uniform(0.65, 0.90), 3)  # noqa: S311  # nosec B311
        fusion = round(0.6 * sv + 0.4 * sx, 3)
        role_ok = zone in ZONES_PAR_ROLE.get(employe["role"], set())
        accorde = role_ok and fusion >= SEUILS_DEMO[zone]
        self._journaliser_demo("decision", employe_id,
                               f"{'succes' if accorde else 'refus'} ({zone})")
        return Reponse(True, 200, {
            "acces_accorde": accorde, "score_visage": sv, "score_voix": sx,
            "score_fusionne": fusion, "motif": None if accorde else "Accès refusé.",
        })

    def journal(self) -> Reponse:
        if self.demo:
            return Reponse(True, 200, list(reversed(self._demo_journal)))
        return self._appel("GET", "/logs")

    def revoquer(self, employe_id: str) -> Reponse:
        if self.demo:
            existait = self._demo_employes.pop(employe_id, None) is not None
            self._journaliser_demo("revocation", employe_id, "succes" if existait else "inconnu")
            if not existait:
                return Reponse(False, 404, erreur="Employé inconnu.")
            return Reponse(True, 204)
        return self._appel("DELETE", f"/employe/{employe_id}")
