# Cas d'usage : contrôle d'accès biométrique dans un laboratoire pharmaceutique

> **Statut : proposition à valider en groupe.** Les choix marqués **[À valider]** sont des
> propositions de P4 : à confirmer ou modifier avant que les modules en dépendent.

## 1. Contexte et finalité

Un laboratoire pharmaceutique (fabrication et contrôle qualité de médicaments) doit restreindre
l'accès à certaines zones aux seules personnes habilitées. Les Bonnes Pratiques de Fabrication
exigent que l'accès aux zones de production, de contrôle qualité et de stockage soit limité au
personnel autorisé, et que ces accès soient traçables.

**Finalité unique du traitement :** autoriser ou refuser l'accès physique d'un employé à une zone
du laboratoire, et tracer ces accès.

Le système ne sert **pas** à contrôler le temps de travail, la présence ou la productivité.
Toute réutilisation des données biométriques pour une autre finalité est exclue.

## 2. Ressources protégées et niveaux de sensibilité

**[À valider]** : 4 zones, du moins au plus sensible.

| Zone | Ressource protégée | Sensibilité | Authentification exigée |
|------|--------------------|-------------|-------------------------|
| Z1 Bureaux | Espaces administratifs | Faible | Méthode non biométrique (identifiant + mot de passe) |
| Z2 Production | Lignes de fabrication | Moyenne | Visage (1 modalité) |
| Z3 Contrôle qualité / R&D | Échantillons, formules, résultats d'analyses | Élevée | Visage + voix (fusion) |
| Z4 Stock sensible | Substances à usage réglementé, matières premières critiques | Très élevée | Visage + voix (fusion, seuil renforcé) + rôle explicitement habilité |

**Principe :** l'exigence d'authentification croît avec la sensibilité. La biométrie n'est
utilisée que là où elle est justifiée (Z2 à Z4). Z1 n'en a pas besoin.

**[À valider]** : seuils de fusion par zone, à calibrer avec les résultats FAR / FRR / EER de P1 et P2.

| Zone | Seuil de décision | Objectif |
|------|-------------------|----------|
| Z2 | seuil standard | équilibre FAR / FRR |
| Z3 | seuil élevé | réduire le FAR |
| Z4 | seuil le plus élevé | FAR minimal, quitte à augmenter le FRR (repli sur méthode alternative + contrôle humain) |

## 3. Acteurs

| Acteur | Description | Rôle RBAC |
|--------|-------------|-----------|
| Employé administratif | Accède aux bureaux | `administratif` |
| Opérateur de production | Accède à la production | `operateur` |
| Technicien / analyste qualité | Accède au contrôle qualité | `technicien` |
| Pharmacien responsable | Responsable de la conformité pharmaceutique, accès à toutes les zones | `pharmacien` |
| Agent d'enrôlement (RH / sécurité) | Enrôle, met à jour, suspend, révoque les identités | `enroleur` |
| Administrateur système | Gère la plateforme, **sans accès aux descripteurs ni aux zones** | `admin` |
| Auditeur / DPO | Consulte le journal d'audit, en lecture seule | `auditeur` |

**[À valider]** : matrice rôles x zones (implémentée par P3 dans `security/rbac.py`).

| Rôle | Z1 | Z2 | Z3 | Z4 |
|------|----|----|----|----|
| `administratif` | ✅ | ❌ | ❌ | ❌ |
| `operateur` | ✅ | ✅ | ❌ | ❌ |
| `technicien` | ✅ | ✅ | ✅ | ❌ |
| `pharmacien` | ✅ | ✅ | ✅ | ✅ |
| `enroleur`, `admin`, `auditeur` | ✅ | ❌ | ❌ | ❌ |

Séparation des pouvoirs : celui qui enrôle n'est pas celui qui audite, et l'administrateur
technique n'a pas accès aux zones sensibles.

## 4. Justification du recours à la biométrie

### Alternatives non biométriques et leurs limites

| Solution | Limite dans ce contexte |
|----------|-------------------------|
| Badge seul | Prêt, perte, vol, clonage : on authentifie le badge, pas la personne |
| Code / mot de passe | Partage entre collègues, observation, oubli |
| Badge + code | Meilleur, mais reste transmissible volontairement |
| Gardien humain | Coûteux, non continu, erreurs, traçabilité limitée |

### Pourquoi la biométrie dans les zones Z2 à Z4

- Elle lie l'accès à **la personne**, pas à un objet ou un secret transmissible.
- Le risque de **délégation volontaire** (prêter son badge à un collègue) est réel et grave
  dans les zones où se trouvent des substances réglementées.
- La traçabilité devient **nominative et fiable**, comme l'exigent les bonnes pratiques pharmaceutiques.

### Pourquoi deux modalités (visage + voix)

- Une seule modalité est plus facile à usurper (photo, enregistrement).
- La fusion réduit le FAR et permet d'ajuster l'exigence selon la zone.
- Le visage et la voix sont acquis sans contact : c'est important dans un environnement où les
  employés portent gants et équipements, ce qui exclut l'empreinte digitale.

### Nécessité et proportionnalité

- La biométrie est **limitée aux zones sensibles**. Z1 reste non biométrique.
- **Vérification 1:1 uniquement** : l'employé déclare son identité, le système compare avec sa
  seule référence. Pas d'identification 1:N, qui reviendrait à chercher n'importe qui dans la base.
- **Aucune image ni aucun enregistrement conservé** : seuls les descripteurs, chiffrés, sont stockés.
- **Méthode alternative non biométrique toujours disponible** (voir section 6).

## 5. Cycle de vie de l'identité numérique

| Étape | Déclencheur | Acteur | Effet sur les données |
|-------|-------------|--------|-----------------------|
| **Enrôlement** | Arrivée de l'employé, après information écrite | `enroleur` | Capture visage + voix, contrôle qualité, extraction, **suppression immédiate des données brutes**, stockage chiffré des descripteurs |
| **Authentification** | Demande d'accès à une zone | Employé | Comparaison 1:1, score, fusion, décision |
| **Autorisation** | Après authentification réussie | Système | Vérification rôle x zone (RBAC) |
| **Mise à jour** | Changement d'apparence, échecs répétés | `enroleur` | Nouvel enrôlement, l'ancienne référence est supprimée |
| **Suspension** | Absence longue, enquête interne | `enroleur` | Accès bloqué, descripteurs conservés |
| **Révocation** | Départ de l'employé, demande d'effacement | `enroleur` | **Suppression définitive** des descripteurs (`DELETE /employe/{id}`) |

Chaque étape est enregistrée dans le journal d'audit.

## 6. Scénarios

### Scénarios normaux

1. **Enrôlement :** l'agent d'enrôlement crée l'employé, capture le visage et la voix. Le contrôle
   qualité est validé, les descripteurs sont chiffrés puis stockés, et l'événement est journalisé.
2. **Accès autorisé :** un technicien demande l'accès à Z3. Le système délivre un nonce, capture le
   visage et la voix, calcule la fusion au-dessus du seuil de Z3 et vérifie le rôle : accès accordé
   et journalisé.
3. **Audit :** l'auditeur consulte le journal des accès à Z4 sur une période.

### Scénarios dégradés

| Situation | Réponse du système |
|-----------|--------------------|
| Échantillon de mauvaise qualité (flou, bruit, visage absent) | Refus d'extraction, nouvelle capture demandée (3 essais max **[À valider]**) |
| Score sous le seuil | Accès refusé, motif générique affiché, tentative journalisée |
| Rôle non autorisé pour la zone | Accès refusé même si la biométrie est valide |
| Nonce expiré ou déjà utilisé | Requête rejetée (tentative de rejeu), journalisée |
| Échecs répétés | Blocage temporaire du compte et alerte **[À valider : seuil]** |
| Biométrie impossible (blessure, extinction de voix, refus) | **Méthode alternative** : identifiant + mot de passe, puis validation par le pharmacien responsable pour Z3 et Z4 |
| Panne du système | Procédure manuelle sous contrôle humain, consignée hors système |

## 7. Risques

| Risque | Exemple | Contre-mesure (module) |
|--------|---------|------------------------|
| Attaque par présentation | Photo, vidéo ou enregistrement de la voix | Deux modalités, contrôle qualité ; détection du vivant mentionnée comme limite |
| Usurpation d'identité | Un employé tente de passer pour un autre | Vérification 1:1, seuils par zone, journalisation |
| Rejeu | Réutilisation d'une requête capturée | Nonce à usage unique et durée limitée (`security/anti_replay.py`) |
| Vol de la base | Accès à `bio.db` | Descripteurs chiffrés (Fernet), pseudonymisation, clé séparée |
| Élévation de privilèges | Accès à une zone non autorisée | RBAC, séparation des pouvoirs |
| Biais | Taux d'erreur plus élevés pour certains groupes (âge, genre, accent, teint) | Évaluation par sous-groupes si les données le permettent ; limite documentée |
| Détournement de finalité | Utiliser les accès pour surveiller la présence | Finalité unique écrite, accès au journal limité à l'auditeur |

Détail complet : `docs/analyse_risques.md`.

## 8. Données personnelles traitées

| Catégorie | Exemples | Localisation | Conservation **[À valider]** |
|-----------|----------|--------------|------------------------------|
| Identification | Identifiant pseudonymisé, nom, rôle | Base SQLite (`bio.db`) | Durée du contrat |
| Données biométriques brutes | Photo du visage, enregistrement vocal | Mémoire uniquement, pendant l'extraction | **Aucune conservation** : supprimées après extraction |
| Descripteurs biométriques | Vecteur visage 128D, vecteur MFCC | Base SQLite, **chiffrés** | Jusqu'à la révocation, **suppression au départ** de l'employé |
| Authentifiant alternatif | Mot de passe | Base SQLite, **haché (bcrypt)** | Durée du contrat |
| Journal d'audit | Horodatage, identifiant pseudonymisé, zone, décision | Base SQLite | 6 mois, puis suppression |

Les données ne quittent pas le serveur du laboratoire : aucun transfert vers un tiers ni à l'étranger.

## 9. Contraintes légales et éthiques

### Loi marocaine n° 09-08 et CNDP

- Les données biométriques sont des données personnelles **particulièrement sensibles**. Leur
  traitement nécessite une **autorisation préalable de la CNDP**, à demander avant tout déploiement réel.
- **Finalité déterminée et légitime** : contrôle d'accès aux zones sensibles (section 1).
- **Proportionnalité et minimisation** : biométrie limitée à Z2 à Z4, vérification 1:1,
  aucune donnée brute conservée (sections 4 et 8).
- **Information des personnes** : notice écrite remise avant l'enrôlement (finalité, données,
  durée de conservation, droits).
- **Droits des personnes** : accès, rectification et opposition. Le droit d'opposition est
  rendu effectif par la méthode alternative non biométrique.
- **Sécurité** : chiffrement, contrôle d'accès, journalisation (section 7).
- **Durées de conservation limitées** (section 8).

### Réglementation pharmaceutique

Le cadre pharmaceutique marocain (loi 17-04 portant Code du médicament et de la pharmacie) et
les Bonnes Pratiques de Fabrication justifient la restriction et la traçabilité des accès aux
zones de production, de contrôle et de stockage.

### RGPD

Il ne s'applique pas directement, puisque le laboratoire et les données sont au Maroc. Il est
cité comme **référence de bonnes pratiques** : l'article 9 sur les données biométriques, et
l'analyse d'impact (AIPD, voir `docs/aipd.md`). Il deviendrait applicable si le laboratoire
traitait des données de personnes situées dans l'Union européenne.

### Éthique

- **Consentement dans un contexte de travail** : le lien de subordination limite la liberté du
  consentement. D'où l'obligation d'offrir une alternative sans pénalité.
- **Biais** : un taux de refus plus élevé pour certains groupes serait discriminatoire. Il doit
  être mesuré et documenté.
- **Pas de surveillance** : le journal sert à la sécurité, jamais à l'évaluation des employés.

## 10. Décisions à prendre en groupe

- [ ] Les 4 zones et leurs exigences d'authentification (section 2)
- [ ] La matrice rôles x zones (section 3) : P3 l'implémente dans `rbac.py`
- [ ] Les seuils par zone (section 2) : P1 et P2 les calibrent avec FAR / FRR / EER
- [ ] Le nombre d'essais et le seuil de blocage (section 6)
- [ ] Les durées de conservation (section 8)
- [ ] La méthode alternative : mot de passe seul, ou mot de passe + validation humaine pour Z3 et Z4 (section 6)
