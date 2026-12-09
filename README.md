# biotrust-multimodal

Système de contrôle d'accès biométrique multimodal (**visage + voix**) pour un laboratoire
pharmaceutique. Projet final du module **Confiance Numérique et Accès Biométrique**,
Master SDIA, ENSET Mohammedia.

## Architecture

```
backend/app/
  api/          P3   routes REST : /auth/login, /challenge, /enroll, /verify, /logs, /employe/{id}
  biometrics/   P1+P2 interfaces.py (contrat commun), face/ (P1), voice/ (P2)
  decision/     P2   fusion des scores (0.6 visage + 0.4 voix), zones A/B et rôles (source unique)
  security/     P3   Fernet, bcrypt, anti-rejeu, RBAC, authentification JWT
  storage/      P3   SQLite (2 tables)
  audit/        P3   journal des événements
evaluation/     P1+P2 FAR / FRR / EER par modalité et fusion
frontend/       P4   Streamlit (Enrôlement, Accès, Audit)
tests/          P4   tests unitaires et d'intégration (CI) + scénario de démo
docs/           P4   cas d'usage, architecture, risques, conformité, AIPD, conservation
```

## Installation

Prérequis : Python 3.11+

```bash
git clone https://github.com/Taoufik-KEHAL/biotrust-multimodal.git
cd biotrust-multimodal
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt -r frontend/requirements.txt

# Modèles biométriques (non versionnés)
pip install -r backend/requirements-models.txt   # voix : torch + speechbrain (ECAPA)
python scripts/download_face_models.py           # visage : modèles dlib
python tests/fixtures/download.py                # jeux de test LFW + LibriSpeech
```

Le modèle vocal ECAPA est téléchargé automatiquement à la première utilisation.

Créer les comptes d'administration (mot de passe demandé au clavier, 12 caractères minimum) :

```bash
python scripts/creer_admin.py --id admin_enrol --role enroleur   # enrôler, révoquer
python scripts/creer_admin.py --id admin_audit --role auditeur   # consulter le journal
```

Dans le frontend, connectez-vous dans la barre latérale avant d'enrôler ou de consulter le journal.
Pour une démonstration sans modèles, activez le **mode démo** dans le frontend (scores simulés).

## Exécution

```bash
# Backend
cd backend && uvicorn app.main:app --reload     # http://127.0.0.1:8000/docs

# Frontend (autre terminal, à la racine)
streamlit run frontend/app.py
```

La base `backend/data/bio.db` et les clés `backend/secrets/secret.key` (Fernet) et `jwt.key` sont créées
automatiquement au premier lancement. Elles sont exclues de Git.

## Tests et qualité

À lancer depuis la racine :

```bash
pytest tests/unit        # tests unitaires
ruff check .             # lint
bandit -r backend/app    # analyse de sécurité
python tests/scenario_demo.py   # scénario de démo (fixtures locales requises)
```

La CI (GitHub Actions) exécute ces contrôles à chaque pull request et refuse tout
fichier `.db`, `.key`, image ou audio commité.

## Règles de travail

Voir [CONTRIBUTING.md](CONTRIBUTING.md) : jamais de push direct sur `main`, une branche par
tâche, une pull request relue par au moins un membre.

## Équipe

| Rôle | Membre | Périmètre |
|------|--------|-----------|
| P1 | Zoubeir AOUCHAR| Modalité visage, évaluation visage |
| P2 | Sara S'BIKA | Modalité voix, fusion et décision, évaluation voix et fusion |
| P3 | Kawtar OUBRAIMI| API REST, sécurité, stockage, audit |
| P4 | Taoufik Kehal | Dépôt GitHub, CI, frontend, tests, documentation |

Détail : [docs/ROLES.md](docs/ROLES.md).
