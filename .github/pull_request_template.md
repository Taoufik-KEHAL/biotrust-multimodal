## Description

<!-- Qu'est-ce que cette PR ajoute ou corrige ? -->

## Module concerné

- [ ] biometrics/face (P1)
- [ ] biometrics/voice (P2)
- [ ] decision (P2)
- [ ] evaluation (P1, P2)
- [ ] api (P3)
- [ ] security (P3)
- [ ] storage (P3)
- [ ] audit (P3)
- [ ] frontend (P4)
- [ ] tests (P4)
- [ ] docs (P4)
- [ ] CI / configuration (P4)

## Exigence du sujet couverte

<!-- Ex. : §4 Protection anti-rejeu, §5 Chiffrement des descripteurs au repos -->

## Comment tester

<!-- Commandes ou étapes pour vérifier le changement -->

## Vérifications

- [ ] `pytest tests/unit` passe en local
- [ ] `ruff check .` ne signale rien
- [ ] Aucune donnée biométrique, clé ou secret commité
- [ ] Le contrat `interfaces.py` est respecté (score entre 0 et 1)
- [ ] La doc est à jour si nécessaire

## Impact sécurité / vie privée

<!-- Données personnelles traitées, nouveaux risques, contre-mesures -->x