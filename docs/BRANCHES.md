# Branches et commandes par membre

## Cycle à répéter pour CHAQUE fonctionnalité

Remplacer `<branche>` et `<message>` par les valeurs des tableaux plus bas.

```bash
# 1. Partir de main à jour
git checkout main
git pull

# 2. Créer la branche de la fonctionnalité
git checkout -b <branche>

# 3. Coder, puis vérifier en local
pytest tests/unit
ruff check .

# 4. Commiter et pousser
git add .
git commit -m "<message>"
git push -u origin <branche>

# 5. Sur GitHub : Compare & pull request -> remplir le modèle (relecteur ajouté automatiquement)
# 6. Après approbation + CI verte : Squash and merge -> Delete branch

# 7. Nettoyer en local
git checkout main
git pull
git branch -d <branche>
```

Corrections demandées pendant la relecture : rester sur la même branche, corriger, puis
`git add . && git commit -m "fix: <correction>" && git push`. La PR se met à jour toute seule.

Si `main` a avancé pendant votre travail : `git checkout <branche> && git pull origin main`, résoudre
les conflits éventuels, puis `git push`.

---

## P1 Zoubeir AOUCHAR : Visage (relecteur : Sara)

| # | Branche | Message de commit | Fichiers |
|---|---------|-------------------|----------|
| 1 | `feat/face-detector` | `feat(face): détection et alignement du visage` | `biometrics/face/detector.py` |
| 2 | `feat/face-quality` | `feat(face): contrôle qualité (netteté, luminosité, 1 visage)` | `biometrics/face/quality.py` |
| 3 | `feat/face-embedder` | `feat(face): extraction du vecteur 128D` | `biometrics/face/embedder.py` |
| 4 | `feat/face-matcher` | `feat(face): score de similarité normalisé [0, 1]` | `biometrics/face/matcher.py` |
| 5 | `feat/eval-face` | `feat(eval): FAR / FRR / EER visage` | `evaluation/eval_face.py` |

Exemple complet pour la première :
```bash
git checkout main && git pull
git checkout -b feat/face-detector
# ... coder detector.py ...
pytest tests/unit && ruff check .
git add . && git commit -m "feat(face): détection et alignement du visage"
git push -u origin feat/face-detector
```

---

## P2 Sara S'BIKA : Voix, fusion, décision (relecteur : Zoubeir)

| # | Branche | Message de commit | Fichiers |
|---|---------|-------------------|----------|
| 1 | `feat/voice-preprocess` | `feat(voice): rééchantillonnage 16 kHz et normalisation` | `biometrics/voice/preprocess.py` |
| 2 | `feat/voice-quality` | `feat(voice): contrôle qualité (durée, bruit)` | `biometrics/voice/quality.py` |
| 3 | `feat/voice-embedder` | `feat(voice): extraction MFCC` | `biometrics/voice/embedder.py` |
| 4 | `feat/voice-matcher` | `feat(voice): similarité cosinus normalisée [0, 1]` | `biometrics/voice/matcher.py` |
| 5 | `feat/decision-policy` | `feat(decision): politique zone + rôle + facteurs` | `decision/policy.py` |
| 6 | `feat/eval-voice` | `feat(eval): FAR / FRR / EER voix` | `evaluation/eval_voice.py` |
| 7 | `feat/eval-fusion` | `feat(eval): comparaison fusion vs modalités seules` | `evaluation/eval_fusion.py` |

`decision/fusion.py` est déjà codé et testé. Toute modification passe par `fix/` ou `feat/fusion-...`.

---

## P3 Kawtar OUBRAIMI : Stockage, sécurité, audit, API (relecteur : Taoufik)

Ordre conseillé : le stockage et la sécurité d'abord, l'API en dernier car elle assemble tout.

| # | Branche | Message de commit | Fichiers |
|---|---------|-------------------|----------|
| 1 | `feat/storage-db` | `feat(storage): schéma SQLite (2 tables) et CRUD` | `storage/models.py`, `storage/db.py` |
| 2 | `feat/security-crypto` | `feat(security): chiffrement Fernet des descripteurs` | `security/crypto.py` |
| 3 | `feat/security-passwords` | `feat(security): hachage bcrypt (méthode alternative)` | `security/passwords.py` |
| 4 | `feat/security-anti-replay` | `feat(security): nonce à usage unique et expiration` | `security/anti_replay.py` |
| 5 | `feat/security-rbac` | `feat(security): matrice rôles x zones` | `security/rbac.py` |
| 6 | `feat/audit-logger` | `feat(audit): journalisation des événements` | `audit/logger.py` |
| 7 | `feat/api-enrollment` | `feat(api): POST /challenge et POST /enroll` | `api/routes_enrollment.py`, `api/schemas.py` |
| 8 | `feat/api-access` | `feat(api): POST /verify` | `api/routes_access.py` |
| 9 | `feat/api-audit` | `feat(api): GET /logs et DELETE /employe/{id}` | `api/routes_audit.py` |

---

## P4 Taoufik Kehal : Dépôt, frontend, tests, documentation (relecteur : Kawtar)

| # | Branche | Message de commit | Fichiers |
|---|---------|-------------------|----------|
| 0 | `chore/codeowners` | `chore: CODEOWNERS (relectures automatiques par module)` | `.github/CODEOWNERS` |
| 1 | `docs/cas-usage` | `docs: cas d'usage et justification CNDP` | `docs/cas_usage.md` |
| 2 | `docs/contributing-pr` | `docs: guide des PR, relectures et branches` | `CONTRIBUTING.md`, `docs/BRANCHES.md` |
| 3 | `docs/architecture` | `docs: architecture et flux de données` | `docs/architecture.md` |
| 4 | `feat/frontend-enrollment` | `feat(frontend): onglet Enrôlement` | `frontend/app.py` |
| 5 | `feat/frontend-access` | `feat(frontend): onglet Accès` | `frontend/app.py` |
| 6 | `feat/frontend-audit` | `feat(frontend): onglet Audit` | `frontend/app.py` |
| 7 | `test/scenario-demo` | `test: scénario de démonstration de bout en bout` | `tests/scenario_demo.py` |
| 8 | `docs/analyse-risques` | `docs: analyse STRIDE et contre-mesures` | `docs/analyse_risques.md` |
| 9 | `docs/aipd-conservation` | `docs: AIPD simplifiée et politique de conservation` | `docs/aipd.md`, `docs/politique_conservation.md` |
| 10 | `docs/matrice-conformite` | `docs: matrice exigences / contrôles / preuves` | `docs/matrice_conformite.md` |

Version finale (une fois tout fusionné) :
```bash
git checkout main && git pull
git tag -a v1.0.0 -m "Version finale du projet"
git push origin v1.0.0
git archive --format=zip --prefix=biotrust-multimodal/ -o projet_final_GroupeNUM_v1.0.0.zip v1.0.0
```

---

## Dépendances entre membres

- P1 et P2 peuvent commencer tout de suite : ils n'ont besoin que de `biometrics/interfaces.py`.
- `feat/api-enrollment` et `feat/api-access` (P3) attendent les matchers de P1 et P2 et la policy de P2.
- Le frontend (P4) peut commencer dès que les routes existent : elles renvoient 501 en attendant.
- `test/scenario-demo` (P4) arrive en dernier : il teste toute la chaîne.
