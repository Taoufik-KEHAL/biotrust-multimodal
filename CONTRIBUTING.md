# Règles de contribution

## Branches

La branche `main` est protégée : pas de push direct, pas de force push, pas de suppression.

Créer une branche par tâche, à partir de `main` à jour :

```bash
git checkout main
git pull
git checkout -b feat/enrolement-visage
```

Préfixes :

| Préfixe | Usage | Exemple |
|---------|-------|---------|
| `feat/` | nouvelle fonctionnalité | `feat/fusion-scores` |
| `fix/` | correction de bug | `fix/seuil-voix` |
| `docs/` | documentation, rapport | `docs/matrice-conformite` |
| `test/` | tests | `test/anti-rejeu` |
| `chore/` | configuration, CI, dépendances | `chore/ci-bandit` |

## Commits

Messages courts et explicites, au présent :

```
feat(biometrie): ajout de l'extraction des descripteurs visage
fix(securite): rejet des nonces expirés
```

## Pull requests

1. Pousser la branche : `git push -u origin feat/ma-branche`
2. Ouvrir une pull request vers `main` et remplir le modèle.
3. La CI (tests, lint, bandit) doit passer.
4. Au moins **une** relecture approuvée par un autre membre.
5. Toutes les discussions résolues avant le merge.

## Interdits

- Commiter des données biométriques réelles, des clés, des mots de passe ou le fichier `.env`.
- Désactiver un test ou une vérification de sécurité pour faire passer la CI.
