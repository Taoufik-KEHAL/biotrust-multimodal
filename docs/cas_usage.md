# Cas d'usage : contrôle d'accès biométrique dans un laboratoire pharmaceutique

> **Statut : aligné sur le code** (`backend/app/decision/policy.py`, source unique des zones,
> rôles et facteurs). Toute modification des zones ou des rôles se fait d'abord dans ce fichier.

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

Deux zones, définies dans `decision/policy.py` (`ZONES`) :

| Zone | Ressource protégée | Sensibilité | Authentification exigée | Seuil |
|------|--------------------|-------------|-------------------------|-------|
| **A — Magasin** | Stock de matières premières et de produits finis | Élevée | Visage + mot de passe (2 facteurs) | 0,5 sur le score visage |
| **B — Laboratoire** | Contrôle qualité, R&D : échantillons, formules, résultats | Très élevée | Visage + voix (fusion 0,6 / 0,4) | 0,5 sur le score fusionné |

**Principe :** chaque zone exige deux facteurs indépendants. En zone A, un facteur biométrique et
un facteur de connaissance ; en zone B, deux modalités biométriques fusionnées.

Les seuils sont **provisoires** : ils seront fixés à partir des résultats FAR / FRR / EER de
`evaluation/eval_face.py`, `eval_voice.py` et `eval_fusion.py`.

## 3. Acteurs

| Acteur | Description | Rôle (`policy.py`) | Zone A | Zone B |
|--------|-------------|--------------------|--------|--------|
| Magasinier | Gère le stock | `magasinier` | ✅ | ❌ |
| Chimiste | Analyses, contrôle qualité, R&D | `chimiste` | ❌ | ✅ |
| Responsable | Pharmacien responsable de la conformité | `responsable` | ✅ | ✅ |
| Agent d'enrôlement | Enrôle et révoque les identités | `enroleur` | ❌ | ❌ |
| Auditeur | Consulte le journal d'audit | `auditeur` | ❌ | ❌ |

Le RBAC s'applique à deux niveaux :
- **zones** (`decision/policy.py`) : un rôle non autorisé est refusé même avec une biométrie
  valide (`role_non_autorise`) ;
- **actions d'administration** (`security/auth.py`) : enrôler et révoquer exigent le rôle
  `enroleur`, consulter le journal exige `auditeur`, avec un jeton signé obtenu par connexion.

**Séparation des pouvoirs :** l'enrôleur ne lit pas le journal, l'auditeur n'enrôle pas, et les
comptes d'administration n'ont accès à aucune zone.

## 4. Justification du recours à la biométrie

### Alternatives non biométriques et leurs limites

| Solution | Limite dans ce contexte |
|----------|-------------------------|
| Badge seul | Prêt, perte, vol, clonage : on authentifie le badge, pas la personne |
| Code / mot de passe | Partage entre collègues, observation, oubli |
| Badge + code | Meilleur, mais reste transmissible volontairement |
| Gardien humain | Coûteux, non continu, erreurs, traçabilité limitée |

### Pourquoi la biométrie dans les zones A et B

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

- La biométrie est **limitée aux zones sensibles** (magasin et laboratoire).
- **Vérification 1:1 uniquement** : l'employé déclare son identité, le système compare avec sa
  seule référence. Pas d'identification 1:N, qui reviendrait à chercher n'importe qui dans la base.
- **Aucune image ni aucun enregistrement conservé** : seuls les descripteurs, chiffrés, sont stockés.
- **Le prototype n'acquiert aucune donnée en direct** (ni caméra ni micro) : il utilise
  uniquement des jeux de données publiés pour la recherche (LFW, LibriSpeech).

## 5. Cycle de vie de l'identité numérique

| Étape | Déclencheur | Acteur | Effet sur les données |
|-------|-------------|--------|-----------------------|
| **Enrôlement** | Arrivée de l'employé, après information écrite | Agent d'enrôlement | Capture visage + voix, contrôle qualité, extraction, **suppression immédiate des données brutes**, stockage chiffré des descripteurs |
| **Authentification** | Demande d'accès à une zone | Employé | Comparaison 1:1, score, fusion, décision |
| **Autorisation** | Après authentification réussie | Système | Vérification rôle x zone (RBAC) |
| **Mise à jour** | Changement d'apparence, échecs répétés | Agent d'enrôlement | Révocation puis nouvel enrôlement |
| **Révocation** | Départ de l'employé, demande d'effacement | Agent d'enrôlement | Compte désactivé et **descripteurs supprimés** (`DELETE /employe/{id}`) |

Chaque étape est enregistrée dans le journal d'audit.

## 6. Scénarios

### Scénarios normaux

1. **Enrôlement :** l'agent d'enrôlement crée l'employé, capture le visage et la voix. Le contrôle
   qualité est validé, les descripteurs sont chiffrés puis stockés, et l'événement est journalisé.
2. **Accès au laboratoire (zone B) :** un chimiste demande l'accès. Le système délivre un nonce,
   compare le visage et la voix à ses références, fusionne les scores et vérifie le rôle :
   accès accordé et journalisé.
3. **Accès au magasin (zone A) :** un magasinier présente son visage et saisit son mot de passe.
4. **Audit :** consultation du journal des enrôlements, tentatives et révocations.

### Scénarios dégradés

| Situation | Réponse du système |
|-----------|--------------------|
| Échantillon inexploitable (aucun visage, plusieurs visages, flou, audio trop court ou saturé) | Refus (400), nouvelle capture demandée, tentative journalisée |
| Score sous le seuil | Accès refusé (`score_insuffisant`), tentative journalisée |
| Rôle non autorisé pour la zone | Accès refusé même si la biométrie est valide (`role_non_autorise`) |
| Mot de passe faux (zone A) | Accès refusé (`mot_de_passe_invalide`) |
| Nonce inventé, expiré, déjà utilisé ou demandé pour une autre personne ou zone | Requête rejetée (403, tentative de rejeu), journalisée |
| Biométrie impossible (blessure, extinction de voix, refus) | Procédure manuelle sous le contrôle du responsable (méthode alternative à implémenter, voir section 10) |
| Panne du système | Procédure manuelle sous contrôle humain, consignée hors système |

## 7. Risques

| Risque | Exemple | Contre-mesure (module) |
|--------|---------|------------------------|
| Attaque par présentation | Photo, vidéo ou enregistrement de la voix | Deux modalités, contrôle qualité ; détection du vivant mentionnée comme limite |
| Usurpation d'identité | Un employé tente de passer pour un autre | Vérification 1:1, seuils par zone, journalisation |
| Rejeu | Réutilisation d'une requête capturée | Nonce délivré par le serveur, à usage unique, lié à l'employé et à la zone, valable 60 s (`security/anti_replay.py`) |
| Vol de la base | Accès à `bio.db` | Descripteurs chiffrés (Fernet), pseudonymisation, clé séparée |
| Élévation de privilèges | Accès à une zone ou à une action non autorisée | RBAC des zones (`policy.py`) et des actions (jeton JWT, `auth.py`) |
| Biais | Taux d'erreur plus élevés pour certains groupes (âge, genre, accent, teint) | Évaluation par sous-groupes si les données le permettent ; limite documentée |
| Détournement de finalité | Utiliser les accès pour surveiller la présence | Finalité unique écrite ; journal réservé au rôle `auditeur` |

Détail complet : `docs/analyse_risques.md`.

## 8. Données personnelles traitées

| Catégorie | Exemples | Localisation | Conservation |
|-----------|----------|--------------|--------------|
| Identification | Identifiant, nom, rôle | Base SQLite (`bio.db`), table `employes` | Durée du contrat |
| Données biométriques brutes | Photo du visage, enregistrement vocal | Fichier temporaire pendant l'extraction | **Aucune conservation** : supprimé dès l'extraction terminée (`finally`) |
| Descripteurs biométriques | Vecteur visage 128D (dlib), empreinte vocale ECAPA | Base SQLite, **chiffrés (Fernet)** | Jusqu'à la révocation, **supprimés au départ** de l'employé |
| Authentifiant | Mot de passe (zone A, comptes d'administration) | Base SQLite, **haché (bcrypt)** | Durée du contrat |
| Journal d'audit | Horodatage, identifiant, zone, résultat, motif | Base SQLite, table `logs` | 6 mois, puis suppression (à automatiser) |

Les données ne quittent pas le serveur du laboratoire : aucun transfert vers un tiers ni à l'étranger.

## 9. Contraintes légales et éthiques

### Loi marocaine n° 09-08 et CNDP

- Les données biométriques sont des données personnelles **particulièrement sensibles**. Leur
  traitement nécessite une **autorisation préalable de la CNDP**, à demander avant tout déploiement réel.
- **Finalité déterminée et légitime** : contrôle d'accès aux zones sensibles (section 1).
- **Proportionnalité et minimisation** : biométrie limitée aux zones sensibles, vérification 1:1,
  aucune donnée brute conservée (sections 4 et 8).
- **Information des personnes** : notice écrite remise avant l'enrôlement (finalité, données,
  durée de conservation, droits).
- **Droits des personnes** : accès, rectification et opposition. Le droit à l'effacement est
  assuré par la révocation ; le droit d'opposition suppose une méthode alternative non
  biométrique, encore à implémenter.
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

## 10. Décisions prises et points ouverts

Décidé (dans le code) :

- [x] Deux zones : A (visage + mot de passe) et B (visage + voix), dans `decision/policy.py`
- [x] Trois rôles : `magasinier`, `chimiste`, `responsable`
- [x] Fusion pondérée 0,6 visage / 0,4 voix
- [x] Vérification 1:1 uniquement, descripteurs chiffrés, données brutes supprimées après extraction
- [x] Anti-rejeu : nonce délivré par le serveur, usage unique, lié à l'employé et à la zone
- [x] Authentification (JWT) et RBAC des actions d'administration : rôles `enroleur` et `auditeur`

Ouvert :

- [ ] Seuils définitifs par zone, à partir de FAR / FRR / EER (P1, P2)
- [ ] Blocage temporaire après plusieurs échecs (connexion et vérification)
- [ ] Méthode alternative non biométrique pour les personnes qui ne peuvent pas ou ne veulent pas utiliser la biométrie
- [ ] Purge automatique du journal après 6 mois
