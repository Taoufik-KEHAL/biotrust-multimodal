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
            V["voice/<br/>16 kHz, qualité,<br/>MFCC, cosinus"]
        end
        D["decision/<br/>fusion 0.6 / 0.4<br/>policy zone + rôle"]
        S["security/<br/>Fernet, bcrypt,<br/>nonce, RBAC"]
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
    participant SEC as security/
    participant BIO as biometrics/
    participant ST as storage/
    participant AU as audit/

    E->>UI: identité + rôle + photo + enregistrement vocal
    UI->>API: POST /challenge
    API->>SEC: générer nonce
    SEC-->>UI: nonce (usage unique, 60 s)
    UI->>API: POST /enroll (nonce, identité, rôle, visage, voix)
    API->>SEC: vérifier nonce + rôle "securite" / "enroleur"
    API->>BIO: check_quality(visage), check_quality(voix)
    alt qualité insuffisante
        BIO-->>API: refus + raison
        API->>AU: enrôlement échoué (qualité)
        API-->>UI: 422, nouvelle capture demandée
    else qualité OK
        API->>BIO: extract(visage), extract(voix)
        BIO-->>API: descripteurs (vecteurs)
        Note over API: les données brutes sont supprimées de la mémoire
        API->>SEC: chiffrer(descripteurs) avec Fernet
        API->>ST: enregistrer(id pseudonymisé, rôle, descripteurs chiffrés)
        API->>AU: enrôlement réussi
        API-->>UI: 201 Created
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
    participant BIO as biometrics/
    participant DEC as decision/
    participant ST as storage/
    participant AU as audit/

    U->>UI: identifiant + zone demandée
    UI->>API: POST /challenge
    SEC-->>UI: nonce
    U->>UI: capture visage + voix
    UI->>API: POST /verify (nonce, identifiant, zone, visage, voix)
    API->>SEC: nonce valide et non utilisé ?
    alt nonce expiré ou rejoué
        API->>AU: tentative de rejeu
        API-->>UI: 401 refusé
    else nonce OK
        API->>ST: lire descripteurs chiffrés (identifiant)
        API->>SEC: déchiffrer
        API->>BIO: check_quality + extract + score (visage, voix)
        BIO-->>API: score visage, score voix dans [0, 1]
        API->>DEC: fusion + policy(zone, rôle)
        DEC->>SEC: RBAC : rôle autorisé dans la zone ?
        DEC-->>API: accès accordé / refusé + motif
        API->>AU: décision (identifiant pseudonymisé, zone, résultat)
        API-->>UI: décision (motif générique si refus)
    end
```

**Ordre des contrôles :** nonce, puis qualité, puis biométrie, puis fusion, puis RBAC. Un refus à
n'importe quelle étape arrête la chaîne et est journalisé. Le motif renvoyé au client reste
générique (« accès refusé ») pour ne pas aider un attaquant à savoir quelle étape a échoué.
Le motif précis est dans le journal.

## 5. Flux d'audit et de révocation

```mermaid
sequenceDiagram
    autonumber
    actor AD as Auditeur / Sécurité
    participant API as api/
    participant SEC as security/
    participant ST as storage/
    participant AU as audit/

    AD->>API: GET /logs
    API->>SEC: RBAC : rôle "auditeur" / "securite" ?
    API->>AU: lire journal
    AU-->>AD: événements (identifiants pseudonymisés)

    AD->>API: DELETE /employe/{id}
    API->>SEC: RBAC : rôle "securite" / "enroleur" ?
    API->>ST: supprimer définitivement les descripteurs
    API->>AU: révocation (qui, quand)
    API-->>AD: 204 No Content
```

## 6. Modèle de données (2 tables)

```mermaid
erDiagram
    EMPLOYES {
        text id_pseudo PK "identifiant pseudonymisé (UUID)"
        text nom_chiffre "nom chiffré (Fernet)"
        text role "operateur, technicien, pharmacien, ..."
        text statut "actif, suspendu"
        blob desc_visage_chiffre "vecteur 128D chiffré"
        blob desc_voix_chiffre "vecteur MFCC chiffré"
        text mdp_hash "bcrypt, méthode alternative"
        text date_enrolement
    }
    JOURNAL {
        integer id PK
        text horodatage "UTC"
        text evenement "enrolement, tentative, decision, admin, revocation"
        text acteur_pseudo "identifiant pseudonymisé"
        text zone "Z1 à Z4, si applicable"
        text resultat "succes, refus, erreur"
        text motif "motif détaillé (interne)"
    }
    EMPLOYES ||--o{ JOURNAL : "génère"
```

**Ce qui n'est jamais stocké :** les photos, les enregistrements vocaux et le nom en clair.

## 7. Frontières de confiance

| Frontière | Risque | Protection |
|-----------|--------|------------|
| Poste d'accès vers API | Interception, rejeu | HTTPS, nonce à usage unique et durée limitée |
| API vers base | Lecture de la base volée | Descripteurs et noms chiffrés (Fernet), identifiants pseudonymisés |
| Clé de chiffrement | Clé volée en même temps que la base | Clé dans un fichier séparé, exclu de Git (**risque résiduel** : même machine ; en production, un coffre de clés ou un HSM) |
| Actions d'administration | Élévation de privilèges | RBAC sur chaque route sensible |
| Journal | Effacement des traces | Journal en ajout seul, consultation réservée à l'auditeur |

## 8. Choix techniques et justification

| Choix | Justification | Alternative écartée |
|-------|---------------|---------------------|
| Monolithe structuré | Prototype de 4 personnes, une seule base, déploiement simple ; la séparation des modules reste stricte | Microservices : complexité réseau sans bénéfice pour la démonstration |
| FastAPI | API REST typée, validation Pydantic, documentation Swagger automatique | Flask : moins de validation intégrée |
| SQLite | Fichier unique, aucun serveur, suffisant pour un prototype | PostgreSQL : surdimensionné ici |
| Fernet (AES-128-CBC + HMAC) | Chiffrement authentifié simple d'emploi | AES « nu » : risque d'erreur d'implémentation |
| bcrypt | Hachage lent et salé, standard pour les mots de passe | SHA-256 : trop rapide, vulnérable à la force brute |
| Vérification 1:1 | Proportionnée au cas d'usage, compatible 09-08 | Identification 1:N : non nécessaire, plus intrusive |
| Fusion par somme pondérée | Simple, explicable, ajustable par zone | Fusion par apprentissage : nécessite plus de données |

## 9. Points ouverts à valider avec P3

- **Authentification cryptographique complémentaire** (exigée par la section 4 du sujet) :
  le nonce protège contre le rejeu, mais il n'authentifie pas le poste d'accès. Proposition :
  le serveur signe le nonce (HMAC), et les actions d'administration exigent un jeton de session
  signé (JWT), obtenu après authentification.
- **HTTPS en démonstration** : `uvicorn --ssl-keyfile ... --ssl-certfile ...` avec un certificat
  auto-signé, à documenter dans le README.
