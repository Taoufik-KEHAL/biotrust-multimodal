# Architecture et flux de données

> Les schémas sont écrits en Mermaid : GitHub les affiche directement sous forme de diagrammes.
> Les zones, rôles et seuils sont ceux de `docs/cas_usage.md`.

## 1. Vue d'ensemble

Le système suit une architecture **monolithe structuré** : une seule API FastAPI, découpée en
modules indépendants qui respectent la séparation exigée par le sujet (section 6) :
**biométrie, sécurité, stockage, décision**.

```mermaid
flowchart LR
    subgraph Client["Poste d'accès (frontend Streamlit)"]
        UI["Onglets : Enrôlement / Accès / Audit"]
    end

    subgraph API["Backend FastAPI (HTTPS)"]
        direction TB
        R["api/<br/>routes REST + schémas"]
        subgraph BIO["biometrics/"]
            F["face/<br/>détection, qualité,<br/>embedding 128D, matcher"]
            V["voice/<br/>16 kHz, qualité,<br/>ECAPA, cosinus"]
        end
        D["decision/<br/>fusion 0.6 / 0.4<br/>policy zone + rôle"]
        S["security/<br/>Fernet, bcrypt,<br/>nonce, RBAC zones"]
        ST["storage/<br/>SQLite, 2 tables"]
        A["audit/<br/>journal"]
    end

    DB[("bio.db<br/>descripteurs chiffrés<br/>+ journal")]
    K[["secret.key<br/>clé Fernet"]]

    UI -- "HTTPS + nonce" --> R
    R --> F & V
    F & V -- "scores [0, 1]" --> D
    R --> S
    D --> S
    R --> ST
    S -- "chiffre / déchiffre" --> ST
    S -. "lit" .-> K
    R --> A
    ST --> DB
    A --> DB
```

## 2. Modules et responsabilités

| Module | Responsabilité | Dépend de | Responsable |
|--------|----------------|-----------|-------------|
| `api/` | Points d'entrée REST, validation Pydantic, orchestration des appels | tous les autres | P3 Kawtar |
| `biometrics/interfaces.py` | Contrat commun des modalités : `check_quality`, `extract`, `score` | — | P1 + P2 |
| `biometrics/face/` | Pipeline visage | `interfaces.py` | P1 Zoubeir |
| `biometrics/voice/` | Pipeline voix | `interfaces.py` | P2 Sara |
| `decision/` | Fusion des scores, décision selon zone et rôle | `security/rbac.py` | P2 Sara |
| `security/` | Chiffrement, hachage, anti-rejeu, RBAC | `secret.key` | P3 Kawtar |
| `storage/` | Persistance SQLite, CRUD | `security/crypto.py` | P3 Kawtar |
| `audit/` | Écriture et lecture du journal | `storage/` | P3 Kawtar |
| `frontend/` | Démonstration fonctionnelle | API REST | P4 Taoufik |

**Règle de dépendance :** les modules biométriques ne connaissent ni la base ni la sécurité.
Ils reçoivent un échantillon et renvoient un descripteur ou un score. C'est `api/` qui orchestre.
On peut ainsi remplacer une modalité sans toucher au reste.

## 3. Flux d'enrôlement

```mermaid
sequenceDiagram
    autonumber
    actor E as Agent d'enrôlement
    participant UI as Frontend
    participant API as api/
    participant BIO as biometrics/
    participant SEC as security/
    participant ST as storage/
    participant AU as audit/

    E->>UI: connexion (identifiant, mot de passe)
    UI->>API: POST /auth/login
    API->>SEC: bcrypt + rôle d'administration ?
    SEC-->>UI: jeton JWT signé (15 min)
    E->>UI: identifiant, nom, rôle, mot de passe, photo, enregistrement vocal
    UI->>API: POST /enroll + en-tête Authorization: Bearer
    API->>SEC: jeton valide, rôle « enroleur », compte actif ?
    API->>SEC: rôle de l'employé connu ? (rbac.ROLES, issu de policy.ZONES)
    API->>BIO: extraire_encoding(image), extraire_voix(audio)
    alt échantillon inexploitable (aucun visage, audio trop court ou saturé)
        BIO-->>API: None
        API->>AU: enrôlement refusé (motif)
        API-->>UI: 400, nouvelle capture demandée
    else échantillons exploitables
        BIO-->>API: vecteur visage 128D, empreinte vocale ECAPA
        Note over API: fichiers temporaires supprimés (finally)
        API->>SEC: chiffrer_vecteur() avec Fernet, hasher_password() avec bcrypt
        API->>ST: ajouter_employe(id, nom, rôle, descripteurs chiffrés, hash)
        API->>AU: enrôlement réussi
        API-->>UI: 200
    end
```

## 4. Flux de vérification d'accès

```mermaid
sequenceDiagram
    autonumber
    actor U as Employé
    participant UI as Frontend
    participant API as api/
    participant SEC as security/
    participant ST as storage/
    participant BIO as biometrics/
    participant DEC as decision/
    participant AU as audit/

    U->>UI: identifiant + zone demandée
    UI->>API: POST /challenge (id, zone)
    API-->>UI: nonce
    UI->>API: POST /verify (id, zone, nonce, image, audio ou mot de passe)
    API->>SEC: verifier_nonce(nonce, id, zone)
    alt nonce inventé, expiré, déjà utilisé ou délivré pour un autre employé ou une autre zone
        API->>AU: refus (nonce_invalide)
        API-->>UI: 403
    else nonce accepté
        API->>SEC: facteurs exigés par la zone (get_niveau_auth)
        API->>ST: lire l'employé (inconnu ou révoqué : 404)
        API->>SEC: déchiffrer les descripteurs
        API->>BIO: verifier_visage(), verifier_voix() si zone B
        BIO-->>API: scores dans [0, 1] (400 si échantillon inexploitable)
        API->>SEC: verifier_password() si zone A
        API->>DEC: decide(rôle, zone, scores, mot de passe)
        DEC-->>API: accordé / refusé + motif + score fusionné
        API->>AU: tentative (zone, résultat, motif)
        API-->>UI: décision et scores
    end
```

**Anti-rejeu :** chaque nonce (256 bits aléatoires) est enregistré à sa délivrance avec
l'employé, la zone et son heure d'expiration (60 s). Il n'est accepté qu'une fois, avant
expiration, et seulement pour l'employé et la zone pour lesquels il a été demandé.

**Ordre des contrôles :** nonce, zone, employé, biométrie, mot de passe, puis décision
(statut du compte, rôle autorisé dans la zone, facteurs présents, score fusionné au-dessus du
seuil). Chaque refus est journalisé avec son motif.

**Source unique des règles :** les zones, rôles, poids de fusion, seuils et l'exigence de mot de
passe sont définis une seule fois dans `decision/policy.py` (`ZONES`). `security/rbac.py` en
dérive : le RBAC et la décision ne peuvent pas diverger.

## 5. Flux d'audit et de révocation

```mermaid
sequenceDiagram
    autonumber
    actor AU2 as Auditeur
    actor EN as Agent d'enrôlement
    participant API as api/
    participant SEC as security/
    participant ST as storage/
    participant AU as audit/

    AU2->>API: GET /logs + jeton
    API->>SEC: jeton valide, rôle « auditeur », compte actif ?
    API->>AU: lire le journal (100 derniers événements)
    AU-->>AU2: événements

    EN->>API: DELETE /employe/{id} + jeton
    API->>SEC: jeton valide, rôle « enroleur », compte actif ?
    API->>ST: désactiver le compte, effacer les descripteurs
    API->>AU: révocation (par qui)
    API-->>EN: 204 No Content
```

**Authentification des actions d'administration** (`security/auth.py`) : connexion par mot de
passe (bcrypt) sur `POST /auth/login`, qui délivre un jeton JWT signé HS256 avec une clé
aléatoire de 256 bits (`backend/secrets/jwt.key`, créée automatiquement, hors Git), valable
15 minutes. Chaque requête protégée vérifie la signature, l'expiration, le rôle et que le compte
est toujours actif : un administrateur révoqué perd ses droits immédiatement.

| Route | Rôle exigé |
|-------|------------|
| `POST /enroll`, `DELETE /employe/{id}` | `enroleur` |
| `GET /logs` | `auditeur` |
| `POST /challenge`, `POST /verify` | aucun (poste d'accès) : protégées par le nonce |

**Séparation des pouvoirs :** l'enrôleur ne lit pas le journal, l'auditeur n'enrôle pas et ne
révoque pas, et aucun compte d'administration n'a accès aux zones. Les comptes d'administration
se créent avec `scripts/creer_admin.py`.

## 6. Modèle de données (2 tables)

```mermaid
erDiagram
    EMPLOYES {
        text id PK "identifiant (sujet_XX dans le prototype)"
        text nom
        text role "magasinier, chimiste, responsable, enroleur, auditeur"
        text encoding_visage_chiffre "vecteur 128D chiffré (Fernet)"
        text mfcc_voix_chiffre "empreinte vocale ECAPA chiffrée (Fernet)"
        text password_hash "bcrypt"
        integer actif "1 actif, 0 révoqué"
        text cree_le
    }
    LOGS {
        integer id PK
        text employe_id
        text timestamp
        text action "connexion, enrolement, tentative, revocation"
        text zone "A, B"
        text resultat "succes, refus"
        text details "motif"
    }
    EMPLOYES ||--o{ LOGS : "génère"
```

**Ce qui n'est jamais stocké :** les photos et les enregistrements vocaux (fichiers temporaires
supprimés dès l'extraction). La colonne `mfcc_voix_chiffre` garde son nom historique mais
contient l'empreinte ECAPA.

## 7. Frontières de confiance

| Frontière | Risque | Protection |
|-----------|--------|------------|
| Poste d'accès vers API | Interception, rejeu | HTTPS ; nonce délivré par le serveur, à usage unique, lié à l'employé et à la zone, valable 60 s |
| API vers base | Lecture de la base volée | Descripteurs chiffrés (Fernet), mots de passe hachés (bcrypt) ; nom en clair (**amélioration** : le chiffrer) |
| Clé de chiffrement | Clé volée en même temps que la base | Clé dans un fichier séparé, exclu de Git (**risque résiduel** : même machine ; en production, un coffre de clés ou un HSM) |
| Accès aux zones | Rôle non habilité | RBAC des zones dans `decision/policy.py` |
| Actions d'administration | Élévation de privilèges | Jeton JWT signé + RBAC (`enroleur`, `auditeur`) sur `/enroll`, `/logs`, `DELETE /employe` |
| Journal | Effacement des traces | Aucune route de suppression du journal ; consultation réservée à l'auditeur |

## 8. Choix techniques et justification

| Choix | Justification | Alternative écartée |
|-------|---------------|---------------------|
| Monolithe structuré | Prototype de 4 personnes, une seule base, déploiement simple ; la séparation des modules reste stricte | Microservices : complexité réseau sans bénéfice pour la démonstration |
| FastAPI | API REST typée, validation Pydantic, documentation Swagger automatique | Flask : moins de validation intégrée |
| SQLite | Fichier unique, aucun serveur, suffisant pour un prototype | PostgreSQL : surdimensionné ici |
| Fernet (AES-128-CBC + HMAC) | Chiffrement authentifié simple d'emploi | AES « nu » : risque d'erreur d'implémentation |
| bcrypt | Hachage lent et salé, standard pour les mots de passe | SHA-256 : trop rapide, vulnérable à la force brute |
| JWT HS256 | Jeton signé, sans état côté serveur, expiration intégrée | Session en base : état à gérer ; jeton opaque : moins standard |
| Vérification 1:1 | Proportionnée au cas d'usage, compatible 09-08 | Identification 1:N : non nécessaire, plus intrusive |
| Fusion par somme pondérée | Simple, explicable, ajustable par zone | Fusion par apprentissage : nécessite plus de données |

## 9. Points ouverts

- **Limitation des tentatives** : ni `/auth/login` ni `/verify` ne bloquent un compte après
  plusieurs échecs (risque de force brute sur les mots de passe).
- **Nonces et clés en local** : les nonces sont en mémoire (un seul processus serveur) ; la clé
  Fernet et la clé JWT sont des fichiers sur la même machine que la base (en production : coffre
  de clés ou HSM).
- **Méthode alternative non biométrique** : à définir pour le droit d'opposition.
- **HTTPS en démonstration** : `uvicorn --ssl-keyfile ... --ssl-certfile ...` avec un certificat
  auto-signé.
