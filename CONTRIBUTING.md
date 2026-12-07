# Règles de contribution

## Équipe

| Rôle | Membre | GitHub | Périmètre |
|------|--------|--------|-----------|
| P1 | Zoubeir AOUCHAR | `@zoubeiraouchar13-creator` | Modalité visage, évaluation visage |
| P2 | Sara S'BIKA | `@sbikasara-cloud` | Modalité voix, fusion et décision, évaluation voix et fusion |
| P3 | Kawtar OUBRAIMI | `@oubraimikawtar` | API REST, sécurité, stockage, audit |
| P4 | Taoufik Kehal | `@Taoufik-KEHAL` | Dépôt GitHub, CI, frontend, tests, documentation |

Détail des tâches : [docs/ROLES.md](docs/ROLES.md). Branches et commandes par membre : [docs/BRANCHES.md](docs/BRANCHES.md).

## Protection de `main`

GitHub refuse automatiquement :

- tout push direct sur `main` ;
- toute fusion sans l'approbation du relecteur désigné (CODEOWNERS) ;
- toute fusion si la CI n'est pas verte ;
- toute fusion si des discussions de relecture ne sont pas résolues ;
- le force push et la suppression de `main`.

Une approbation est annulée si de nouveaux commits sont poussés après la relecture.

## Branches

Toujours partir de `main` à jour :

```bash
git checkout main
git pull
git checkout -b feat/face-detector
```

| Préfixe | Usage | Exemple |
|---------|-------|---------|
| `feat/` | nouvelle fonctionnalité | `feat/voice-matcher` |
| `fix/` | correction de bug | `fix/seuil-voix` |
| `docs/` | documentation, rapport | `docs/matrice-conformite` |
| `test/` | tests | `test/scenario-demo` |
| `chore/` | configuration, CI, dépendances | `chore/codeowners` |

Une branche = une tâche. Après la fusion, la branche est supprimée.

## Commits

Format : `type(module): description au présent`

```
feat(face): extraction du vecteur 128D
fix(security): rejet des nonces expirés
docs: analyse STRIDE et contre-mesures
```

## Pull requests

### Qui relit qui (automatique via `.github/CODEOWNERS`)

| Auteur | Relecteur obligatoire | Zones |
|--------|-----------------------|-------|
| Zoubeir (P1) | Sara | `biometrics/face/`, `evaluation/eval_face.py` |
| Sara (P2) | Zoubeir | `biometrics/voice/`, `decision/`, `evaluation/eval_voice.py`, `evaluation/eval_fusion.py` |
| Zoubeir ou Sara | l'un des deux | `biometrics/interfaces.py` |
| Kawtar (P3) | Taoufik | `api/`, `security/`, `storage/`, `audit/` |
| Taoufik (P4) | Kawtar | `.github/`, `frontend/`, `tests/`, `docs/`, `README.md`, `CONTRIBUTING.md` |

Le relecteur est ajouté automatiquement à l'ouverture de la PR. Une PR qui touche plusieurs zones
demande l'approbation de chaque relecteur concerné : gardez les PR petites.

### Côté auteur

1. Vérifier en local : `pytest tests/unit` et `ruff check .`
2. Pousser : `git push -u origin <branche>`
3. Sur GitHub : **Compare & pull request**, remplir le modèle (ce qui change, exigence du sujet couverte, comment tester).
4. Traiter chaque commentaire : corriger et pousser sur la même branche, ou répondre en expliquant le choix.
5. Une fois la PR approuvée **et** la CI verte : **Squash and merge**, puis **Delete branch**.

Taille visée : une seule tâche, idéalement moins de 300 lignes.

### Côté relecteur

Dans la PR, onglet **Files changed** :

- [ ] La CI est verte.
- [ ] Le contrat `biometrics/interfaces.py` est respecté (score entre 0 et 1, aucune donnée brute conservée).
- [ ] Aucun secret, aucune image, aucun audio commité.
- [ ] Les cas d'erreur sont gérés (mauvaise qualité, refus d'accès, nonce expiré).
- [ ] J'ai compris le code. Sinon, je pose la question en commentaire.

Puis **Review changes** :

- **Approve** : tout est bon ;
- **Request changes** : un vrai problème à corriger ;
- **Comment** : une simple question.

### Règles d'équipe

- Relire dans les **24 heures** pour ne bloquer personne.
- Critiquer le code, jamais la personne : « ce seuil n'est pas justifié » plutôt que « c'est faux ».
- Ne jamais approuver un code qu'on n'a pas compris : chaque membre doit pouvoir justifier tous les choix du groupe.

## Interdits

- Commiter des données biométriques (photos, enregistrements, descripteurs), la base `bio.db`,
  la clé `secret.key`, le fichier `.env`, un mot de passe ou un jeton. La CI bloque les `.jpg`,
  `.png`, `.wav`, `.mp3`, `.db` et `.key`.
- Désactiver un test ou une vérification de sécurité pour faire passer la CI.
