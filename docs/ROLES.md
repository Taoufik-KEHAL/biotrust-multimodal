# Répartition des rôles

Cas d'usage : contrôle d'accès biométrique (visage + voix) aux zones d'un laboratoire pharmaceutique.

## P1 : Modalité visage

- `backend/app/biometrics/face/` : `detector.py`, `quality.py`, `embedder.py` (128D), `matcher.py`
- `evaluation/eval_face.py` : FAR / FRR / EER visage
- Respecte le contrat `biometrics/interfaces.py` (score normalisé dans [0, 1])

## P2 : Modalité voix, fusion et décision

- `backend/app/biometrics/voice/` : `preprocess.py` (16 kHz), `quality.py`, `embedder.py` (empreinte ECAPA), `matcher.py` (cosinus)
- `backend/app/decision/fusion.py` (0.6 visage + 0.4 voix) et `policy.py` (zones A et B, rôles, facteurs : **source unique des règles**)
- `evaluation/eval_voice.py`, `evaluation/eval_fusion.py` : apport de la fusion vs modalités seules

## P3 : API, sécurité, stockage, audit

- `backend/app/api/` : `/challenge`, `/enroll`, `/verify`, `/logs`, `DELETE /employe/{id}`, `schemas.py`
- `backend/app/security/` : `crypto.py` (Fernet), `passwords.py` (bcrypt), `anti_replay.py` (nonce), `rbac.py` (rôles x zones)
- `backend/app/storage/` : `db.py`, `models.py` (SQLite, 2 tables)
- `backend/app/audit/logger.py`

## P4 : Dépôt, CI, frontend, tests, documentation (Taoufik Kehal)

- Dépôt GitHub, protection de `main`, revue des pull requests, CI
- `frontend/app.py` : Streamlit, 3 onglets (Enrôlement, Accès, Audit)
- `tests/` : tests unitaires (CI) + `scenario_demo.py` (démo de bout en bout + FAR/FRR)
- `docs/` : cas d'usage, architecture, analyse des risques, matrice de conformité, AIPD, politique de conservation
- Assemblage du rapport final et du zip `projet_final_GroupeNUM_v1.0.0.zip`

## Contrats entre rôles

| Producteur | Consommateur | Contrat |
|------------|--------------|---------|
| P1, P2 | P2 (fusion), P3 (API) | `BiometricModality` : `check_quality`, `extract`, `score -> [0, 1]` |
| P2 | P3 | `fusion_ponderee(scores, poids)`, `decider(score, seuil)`, politique zone + rôle |
| P3 | P1, P2 | stockage des descripteurs, chiffrement transparent |
| P3 | P4 | API REST documentée dans Swagger (`/docs`) |
