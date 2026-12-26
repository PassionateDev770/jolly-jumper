# Jolly Jumper — Racing Service et Betting Service

API REST de Jolly Jumper (Technologies du Web, M2 Sciences des Données).
Racing Service gère les chevaux, les hippodromes, les courses et les inscriptions des chevaux aux courses.
Betting Service gère les parieurs, leur solde de crédits virtuels et leurs paris sur le cheval gagnant ;
il a sa propre base et ne lit les courses qu'à travers l'API de Racing Service.

## Membres du groupe

| Prénom | Nom | Adresse mail universitaire |
|---|---|---|
| Alimatou Sadiya | DIAHO | *à compléter*@etu.univ-lorraine.fr |
| Assia | *à compléter* | *à compléter*@etu.univ-lorraine.fr |
| Hocine | *à compléter* | *à compléter*@etu.univ-lorraine.fr |


## Stack

- **FastAPI** et **Pydantic** pour l'API et la validation des données
- **SQLAlchemy** et **PostgreSQL 17** pour la persistance
- **Docker Compose** pour lancer les deux bases, les deux API et Adminer
- **Bruno** pour la collection de tests rejouable (`bruno/`)

## Prérequis

- [Docker](https://docs.docker.com/get-docker/) avec Docker Compose
- [uv](https://docs.astral.sh/uv/) (seulement pour ajouter des dépendances)
- [Bruno](https://www.usebruno.com/) pour lancer les tests

## Configuration

Créez les fichiers `.env` à partir des exemples, puis remplacez `change-moi` par un vrai mot de passe :

```bash
cp racing-db/.env.example racing-db/.env
cp racing/.env.example racing/.env
cp adminer/.env.example adminer/.env
cp betting-db/.env.example betting-db/.env
cp betting/.env.example betting/.env
```

Le mot de passe doit être **le même** dans `racing-db/.env` et `racing/.env`,
et **le même** dans `betting-db/.env` et `betting/.env`.
Les fichiers `.env` ne sont jamais versionnés.

Le TD 4 ajoute la colonne `winner_horse_id` à la table `races`. `create_all` ne modifie pas une table
existante : une base créée avant le TD 4 doit être recréée avec `docker compose down -v`
(toutes les données sont perdues).

## Lancement

```bash
docker compose up --build
```

En développement, avec rechargement automatique du code :

```bash
docker compose up --build --watch
```

| Service | URL |
|---|---|
| Racing API | http://localhost:8000 |
| Racing, documentation interactive (Swagger) | http://localhost:8000/docs |
| Betting API | http://localhost:8001 |
| Betting, documentation interactive (Swagger) | http://localhost:8001/docs |
| Adminer, base de Racing (serveur `racing-db`) | http://localhost:8080 |
| Adminer, base de Betting (serveur `betting-db`) | http://localhost:8081 |

Arrêt : `docker compose down`. Les données sont conservées dans un volume ;
`docker compose down -v` les supprime définitivement.

## Tests

Dans Bruno, ouvrez le dossier `bruno/racing`, sélectionnez l'environnement `racing`,
puis lancez toute la collection avec **Run** : toutes les assertions doivent passer.
Les identifiants sont récupérés dans les réponses (`bru.setVar`), jamais écrits en dur :
la collection peut être relancée autant de fois que nécessaire.

La collection `bruno/betting` (environnement `betting`) se lance de la même façon, avec les deux services démarrés :
elle prépare une course ouverte aux paris en appelant Racing Service (`racingUrl`), puis teste Betting Service (`baseUrl`).

Les règles du cycle de vie et des paris sont testées sans base de données ni FastAPI :

```bash
cd racing && uv run python -m pytest
cd betting && uv run python -m pytest
```

## Routes

### Racing Service (port 8000)

| Méthode | Chemin | Succès | Erreurs | Message |
|---|---|---|---|---|
| GET | `/horses` | 200 | | All horses retrieved |
| GET | `/horses/{horse_id}` | 200 | 404 | Horse #{id} retrieved |
| POST | `/horses` | 201 | 422 | Horse #{id} created |
| PATCH | `/horses/{horse_id}` | 200 | 404, 422 | Horse #{id} updated |
| PUT | `/horses/{horse_id}` | 200 | 404, 422 | Horse #{id} replaced |
| DELETE | `/horses/{horse_id}` | 200 | 404, 409 si le cheval est inscrit à une course | Horse #{id} deleted |
| GET | `/racecourses` | 200 | | All racecourses retrieved |
| GET | `/racecourses/{racecourse_id}` | 200 | 404 | Racecourse #{id} retrieved |
| GET | `/racecourses/{racecourse_id}/races` | 200 | 404 | Races of racecourse #{id} retrieved |
| POST | `/races` | 201 | 404 si l'hippodrome est inconnu, 422 | Race #{id} created |
| GET | `/races` | 200 | | All races retrieved |
| GET | `/races/{race_id}` | 200, la course avec ses participants (`registrations`) et son gagnant | 404 | Race #{id} retrieved |
| POST | `/races/{race_id}/registrations` | 201 | 404 si la course ou le cheval est inconnu, 409 si déjà inscrit ou si les paris sont ouverts, 422 | Horse #{id} registered in race #{id} |
| GET | `/races/{race_id}/registrations` | 200 | 404 | Registrations of race #{id} retrieved |
| POST | `/races/{race_id}/betting-opening` | 200, la course au format de `GET /races/{race_id}` | 404, 409 si la transition est interdite | Betting opened for race #{id} |
| POST | `/races/{race_id}/betting-closing` | 200, la course au format de `GET /races/{race_id}` | 404, 409 si la transition est interdite | Betting closed for race #{id} |
| POST | `/races/{race_id}/result` (corps : `{"winner_horse_id": 2}`) | 200, la course au format de `GET /races/{race_id}` | 404, 409 si la transition est interdite ou si le cheval n'est pas inscrit, 422 | Result recorded for race #{id} |
| POST | `/races/{race_id}/cancellation` | 200, la course au format de `GET /races/{race_id}` | 404, 409 si la course est déjà terminée ou annulée | Race #{id} cancelled |

Toutes les courses renvoyées contiennent `winner_horse_id` (`null` tant que la course n'est pas terminée).
Seule la lecture d'une course (`GET /races/{race_id}`, et les commandes) contient en plus ses participants :

```json
{ "id": 1, "name": "Prix de Nancy", "racecourse_id": 1, "scheduled_at": "2026-12-06T13:00:00Z",
  "status": "FINISHED", "registrations": [{ "horse_id": 1, "odds": "2.50" }, { "horse_id": 2, "odds": "4.00" }],
  "winner_horse_id": 2 }
```

### Betting Service (port 8001)

| Méthode | Chemin | Succès | Erreurs | Message |
|---|---|---|---|---|
| GET | `/bettors` | 200 | | All bettors retrieved |
| GET | `/bettors/{bettor_id}` | 200 | 404 | Bettor #{id} retrieved |
| POST | `/bettors` | 201 (solde initial 1000.00) | 422 | Bettor #{id} created |
| GET | `/bettors/{bettor_id}/bets` | 200 | 404 | Bets of bettor #{id} retrieved |
| POST | `/bets` | 201 (cote copiée, mise débitée) | 404 si le parieur ou la course est inconnu, 409 si la course n'est pas `BETTING_OPEN`, si le cheval ne court pas ou si la mise dépasse le solde, 422, 503 si Racing Service est injoignable | Bet #{id} placed |
| GET | `/bets/{bet_id}` | 200 | 404 | Bet #{id} retrieved |

Le règlement des paris (gagnant, perdant, remboursement) est écrit et testé dans
[`betting/app/bet_rules.py`](betting/app/bet_rules.py), mais pas encore exposé :
le paiement des gains fait partie de la conception (voir « Contrat d'API de Betting Service »).

Toutes les réponses suivent la même enveloppe :

```json
{ "success": true, "data": { "id": 1, "name": "Silver Star", "age": 5 }, "message": "Horse #1 created" }
{ "success": false, "error": "Horse 999 not found" }
```

## Modèle de données

### Modèle conceptuel

```mermaid
classDiagram
    direction LR
    class Hippodrome {
        identifiant
        nom
        ville
    }
    class Course {
        identifiant
        nom
        date et heure prévues
        statut
    }
    class Inscription {
        identifiant
        cote : décimal
    }
    class Cheval {
        identifiant
        nom
        âge
    }
    Course "*" --> "1" Hippodrome : se déroule dans
    Course "1" *-- "*" Inscription : inscriptions
    Inscription "*" --> "1" Cheval : concerne
    Course "*" --> "0..1" Cheval : gagnant
```

- Un hippodrome accueille **plusieurs** courses ; une course se déroule dans **un seul** hippodrome (1-N).
- Un cheval peut courir **plusieurs** courses ; une course réunit **plusieurs** chevaux (N-N).
  Cette association porte une donnée, la cote : elle devient l'entité d'association **Inscription**.
- Une course a **au plus un** gagnant, connu seulement quand elle est terminée ; un cheval peut gagner **plusieurs** courses.

### Modèle relationnel

```mermaid
erDiagram
    racecourses ||--o{ races : "racecourse_id"
    races ||--o{ race_registrations : "race_id"
    horses ||--o{ race_registrations : "horse_id"
    horses |o--o{ races : "winner_horse_id"

    racecourses {
        SERIAL id PK
        VARCHAR_100 name "NOT NULL"
        VARCHAR_100 city "NOT NULL"
    }
    races {
        SERIAL id PK
        VARCHAR_100 name "NOT NULL"
        INTEGER racecourse_id FK "NOT NULL"
        TIMESTAMPTZ scheduled_at "NOT NULL"
        VARCHAR_20 status "NOT NULL, SCHEDULED à la création"
        INTEGER winner_horse_id FK "NULL tant que non terminée"
    }
    race_registrations {
        SERIAL id PK
        INTEGER race_id FK "NOT NULL"
        INTEGER horse_id FK "NOT NULL"
        NUMERIC_5_2 odds "NOT NULL, 1 < odds <= 100"
    }
    horses {
        SERIAL id PK
        VARCHAR_100 name "NOT NULL"
        INTEGER age "NOT NULL, age > 0"
    }
```

| Table | Colonne | Type | Contraintes |
|---|---|---|---|
| `racecourses` | `id` | `SERIAL` | clé primaire |
| | `name` | `VARCHAR(100)` | `NOT NULL` |
| | `city` | `VARCHAR(100)` | `NOT NULL` |
| `horses` | `id` | `SERIAL` | clé primaire |
| | `name` | `VARCHAR(100)` | `NOT NULL` |
| | `age` | `INTEGER` | `NOT NULL`, `CHECK (age > 0)` (`horse_age_positive`) |
| `races` | `id` | `SERIAL` | clé primaire |
| | `name` | `VARCHAR(100)` | `NOT NULL` |
| | `racecourse_id` | `INTEGER` | `NOT NULL`, **clé étrangère** → `racecourses.id` |
| | `scheduled_at` | `TIMESTAMP WITH TIME ZONE` | `NOT NULL` (stocké en UTC) |
| | `status` | `VARCHAR(20)` | `NOT NULL`, vaut `SCHEDULED` à la création |
| | `winner_horse_id` | `INTEGER` | facultatif (`NULL` tant que la course n'est pas terminée), **clé étrangère** → `horses.id` |
| `race_registrations` | `id` | `SERIAL` | clé primaire |
| | `race_id` | `INTEGER` | `NOT NULL`, **clé étrangère** → `races.id` |
| | `horse_id` | `INTEGER` | `NOT NULL`, **clé étrangère** → `horses.id` |
| | `odds` | `NUMERIC(5, 2)` | `NOT NULL`, `CHECK (odds > 1 AND odds <= 100)` (`registration_odds_range`) |
| | `(race_id, horse_id)` | | **`UNIQUE`** (`registration_race_horse_unique`) |

### Justifications

*À rédiger par le groupe, en quelques lignes chacune.*

- Pourquoi la clé étrangère entre hippodrome et course est placée dans `races`, et non dans `racecourses` :
- En quoi l'association plusieurs-à-plusieurs entre cheval et course se décompose en deux associations un-à-plusieurs :
- Pourquoi la cote appartient à l'inscription, et non au cheval ou à la course :
- Pourquoi l'inscription est une entité à part entière, et non une simple table d'association :
- Pourquoi chaque règle est protégée à la fois par Pydantic et par la base de données :
- Pourquoi la cote est un `Decimal` et jamais un `float` :
- Pourquoi un cheval inscrit ne peut pas être supprimé :

### Limites

Voir la section « Choix, limites et usage de l'IA générative », en fin de document.

## Architecture interne et règles métier

*Première partie, complétée au TD 4.*

### Analyse du code (étape 1)

*À rédiger par le groupe.*

**Code annoté.** Reprendre la route d'inscription d'un cheval à une course
(`POST /races/{race_id}/registrations`) et indiquer en commentaire, pour chaque bloc
de la fonction, sa responsabilité :

- **HTTP** : lecture de la requête, schémas Pydantic, codes de statut, enveloppe.
- **Orchestration** : charger la course et le cheval, vérifier, enregistrer.
- **Règle métier** : validité de la cote, cheval inscrit une seule fois.
- **Accès aux données** : session, requêtes SQL, transaction et traduction du refus d'un doublon en 409.

```python
# HTTP : route POST, code 201 en cas de succès
@router.post("/{race_id}/registrations", status_code=status.HTTP_201_CREATED)
def register_horse(
    # HTTP : race_id est lu dans le chemin ; payload est validé par Pydantic
    # (RegistrationCreate) avant l'appel, une requête invalide donne 422.
    # Règle métier : la cote est > 1, <= 100, avec au plus deux décimales
    # (Field du schéma RegistrationCreate).
    race_id: int,
    payload: RegistrationCreate,
    # Accès aux données : session SQLAlchemy injectée par get_session
    session: Session = Depends(get_session),
) -> ApiResponse[RegistrationRead]:  # HTTP : réponse dans l'enveloppe ApiResponse
    # Orchestration : charger la course (Accès aux données : SELECT par clé
    # primaire ; HTTP : 404 si elle n'existe pas)
    race = get_race_or_404(session, race_id)

    # Règle métier (TD 3) : inscription possible seulement à l'état SCHEDULED.
    # La route ne décide pas : elle consulte le module du cycle de vie, qui lève
    # RaceStateError, traduite en 409 par le gestionnaire d'exceptions de main.py.
    ensure_registrations_open(race.status)

    # Orchestration : vérifier que le cheval existe
    # (Accès aux données : SELECT par clé primaire ; HTTP : 404 sinon)
    if session.get(Horse, payload.horse_id) is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Horse {payload.horse_id} not found"
        )

    # Orchestration : construire et enregistrer l'inscription
    # (Accès aux données : INSERT ajouté à la session, pas encore envoyé)
    registration = RaceRegistration(race_id=race_id, **payload.model_dump())
    session.add(registration)

    # Accès aux données : COMMIT de la transaction.
    # Règle métier « un cheval n'est inscrit qu'une fois à une course » :
    # exprimée UNIQUEMENT par la contrainte UNIQUE (race_id, horse_id) de la base.
    # Un doublon lève IntegrityError, que commit_or_409 annule (rollback) et
    # traduit en HTTP 409 « Data constraint violated ».
    commit_or_409(session)

    # Accès aux données : relire la ligne enregistrée (id attribué par la base)
    session.refresh(registration)

    # HTTP : conversion en schéma de sortie (RegistrationRead, avec horse_name
    # lu via la relation) et réponse dans l'enveloppe
    created_registration = to_registration_read(registration)
    return ApiResponse(
        data=created_registration,
        message=f"Horse #{payload.horse_id} registered in race #{race_id}",
    )
```

**1. Quelles règles métier sont exprimées dans cette fonction, et lesquelles ne le sont que par une contrainte de la base de données ?**

Réponse :

**2. Que faudrait-il démarrer pour tester la règle « un cheval n'est inscrit qu'une fois à une course » ?**

Réponse :

**3. Si plusieurs routes devaient vérifier l'état d'une course, que se passerait-il en cas de changement de règle ?**

Réponse :

### Cycle de vie d'une course

```mermaid
stateDiagram-v2
    [*] --> SCHEDULED : programmation (POST /races)
    SCHEDULED --> BETTING_OPEN : ouverture des paris
    BETTING_OPEN --> BETTING_CLOSED : fermeture des paris
    BETTING_CLOSED --> FINISHED : enregistrement du gagnant
    SCHEDULED --> CANCELLED : annulation
    BETTING_OPEN --> CANCELLED : annulation
    BETTING_CLOSED --> CANCELLED : annulation
    FINISHED --> [*]
    CANCELLED --> [*]

    note right of SCHEDULED : inscription des participants et de leur cote possible
    note right of BETTING_OPEN : participants et cotes figés, paris acceptés
```

Toutes ces transitions sont décrites à un seul endroit, le dictionnaire
`ALLOWED_TRANSITIONS` de [`app/race_lifecycle.py`](racing/app/race_lifecycle.py).
Chaque transition est exposée par une commande de l'API (`betting-opening`, `betting-closing`,
`result`, `cancellation`) : la route charge la course, appelle le module, puis enregistre le nouvel état.

### Où chaque règle est garantie

| Règle | Où elle est garantie | Test qui la vérifie |
|---|---|---|
| Une course est créée à l'état `SCHEDULED` | Modèle SQLAlchemy (`default=RaceStatus.SCHEDULED`) ; `RaceCreate` n'a pas de champ `status`, une valeur envoyée par le client est ignorée | Bruno `races/CreateRace` (envoie `"status": "FINISHED"`, reçoit `SCHEDULED`) |
| `SCHEDULED → BETTING_OPEN`, toute autre origine refusée | Module du cycle de vie (`open_betting`) | pytest `test_full_cycle_…`, `test_opening_betting_twice_is_refused` ; Bruno `lifecycle/OpenBetting`, `lifecycle/OpenBettingAgain` |
| `BETTING_OPEN → BETTING_CLOSED`, toute autre origine refusée | Module (`close_betting`) | pytest `test_full_cycle_…`, `test_closing_betting_when_not_open_is_refused` ; Bruno `lifecycle/CloseBetting` |
| `BETTING_CLOSED → FINISHED`, toute autre origine refusée | Module (`finish`) | pytest `test_full_cycle_…`, `test_recording_winner_before_betting_closed_is_refused` ; Bruno `lifecycle/RecordSecondHorseAsWinner` |
| Le gagnant est un participant | Module (`finish`), à partir de `race.registrations` ; base (clé étrangère `winner_horse_id` → `horses.id`) | pytest `test_unregistered_winner_is_refused` ; Bruno `lifecycle/RecordThirdHorseAsWinner` |
| Annulation possible tant que la course n'est pas terminée | Module (`cancel`) | pytest `test_cancelling_unfinished_race_is_allowed`, `test_cancelling_finished_race_is_refused` ; Bruno `lifecycle/CancelSecondRace`, `lifecycle/CancelFinishedRace` |
| `FINISHED` et `CANCELLED` sont terminaux | Module (ensemble vide dans `ALLOWED_TRANSITIONS`) | pytest `test_no_transition_is_possible_from_cancelled` ; Bruno `lifecycle/OpenBettingOfCancelledRace` |
| Inscriptions uniquement à l'état `SCHEDULED` | Module (`ensure_registrations_open`), appelé par la route d'inscription | pytest `test_registration_is_refused_once_betting_is_open` ; Bruno `lifecycle/RegisterThirdHorse` |
| Un cheval n'est inscrit qu'une fois à une course | Base de données (`UNIQUE (race_id, horse_id)`) | Bruno `races/RegisterFirstHorseTwice` |
| Cote `> 1` et `≤ 100`, au plus deux décimales | Schéma Pydantic (`Field(gt=1, le=100, decimal_places=2)`) **et** base (`CHECK`, `NUMERIC(5, 2)`) | Bruno `races/RegisterWithOdds1`, `RegisterWithOdds10001`, `RegisterWithOdds2505` |
| Une course a lieu dans un hippodrome existant | Route (404 explicite) **et** base (clé étrangère) | Bruno `races/CreateRaceWithUnknownRacecourse` |
| La date d'une course porte un fuseau horaire | Schéma Pydantic (`AwareDatetime`) | Bruno `races/CreateRaceWithoutTimezone` |
| Un cheval inscrit ne peut pas être supprimé | Base de données (clé étrangère, pas de cascade) | Bruno `races/DeleteRegisteredHorse` |

**Pourquoi certaines règles sont garanties à plusieurs endroits.** Chaque couche a un rôle différent :

- **Pydantic** refuse une requête invalide au plus tôt, avant tout accès à la base, avec un message précis (422) qui dit au client quel champ corriger.
- **La base de données** est la dernière ligne de défense. Elle protège les données quel que soit le chemin d'écriture : une autre route, un script, Adminer, ou deux requêtes simultanées. Par exemple, deux inscriptions identiques arrivant en même temps peuvent toutes deux passer une vérification faite en Python, seule la contrainte `UNIQUE` garantit qu'une seule est enregistrée.
- **Le module du cycle de vie** porte les règles qui dépendent de l'état de la course. Pydantic ne voit que la requête et ne connaît pas l'état stocké ; la base pourrait le faire (déclencheurs) mais la règle deviendrait difficile à lire et à tester.

### Règles centralisées ou dispersées

Dans une version dispersée, chaque route écrirait ses propres `if race.status == "…"`.

| | Module centralisé | Vérifications dans chaque route |
|---|---|---|
| Lecture | Le dictionnaire `ALLOWED_TRANSITIONS` montre tout le cycle de vie d'un coup d'œil | Il faut lire toutes les routes pour reconstituer le diagramme |
| Modification | Une règle change à un seul endroit | Il faut retrouver et modifier chaque copie ; un oubli crée une incohérence |
| Tests | Fonctions pures, testées en quelques millisecondes sans PostgreSQL ni FastAPI | Chaque règle se teste à travers HTTP et une base, plus lentement |
| Erreurs | Une seule exception, `RaceStateError`, traduite en 409 par un seul gestionnaire | Chaque route choisit son code et son message |

**Si un nouveau développeur ajoutait une route qui modifie directement l'état**, par exemple `race.status = "FINISHED"`, aucune règle ne l'arrêterait : une course `SCHEDULED` pourrait devenir `FINISHED` sans paris ni gagnant, ou une course annulée pourrait repartir. La base l'accepterait aussi, puisqu'elle ne connaît pas les transitions. Les tests du module resteraient verts, car ils ne testent que le module. Le module ne protège donc que ceux qui l'appellent : la règle d'équipe « l'état ne change qu'à travers `race_lifecycle` » doit être vérifiée en relecture de code (rechercher toutes les affectations `.status =`), et par des tests Bruno sur chaque nouvelle route.

### Commandes métier plutôt que PATCH

*Pourquoi `POST /races/{race_id}/betting-opening` plutôt que `PATCH /races/{race_id}` avec `{"status": "BETTING_OPEN"}` ?*

- **Une intention, pas une valeur.** `PATCH` signifie « modifie librement ces champs ». Ouvrir les paris est une **action** que la course accepte ou refuse selon son état. La sous-ressource nommée d'après l'action rend cette intention explicite dans l'URL.
- **Une route par transition.** Avec `PATCH`, la route devrait lire l'ancien et le nouvel état, puis deviner quelle transition est demandée, et refuser `{"status": "FINISHED"}` sans gagnant ou `{"status": "SCHEDULED"}` sur une course annulée. Avec une commande, chaque route appelle exactement une fonction du module (`open_betting`, `close_betting`, `finish`, `cancel`).
- **Un corps propre à chaque commande.** Le résultat a besoin d'un gagnant (`{"winner_horse_id": 2}`), les autres commandes de rien. Un `PATCH` mélangerait `status`, `winner_horse_id` et les autres attributs dans le même corps, avec des combinaisons invalides à refuser.
- **L'état n'est jamais écrit par le client.** Le client ne choisit pas la valeur de `status` ; il demande une action, et c'est le module qui calcule le nouvel état. C'est aussi pour cela que `POST /races` ignore un `status` envoyé.
- **Un contrat lisible.** La documentation OpenAPI liste les actions possibles (`betting-opening`, `betting-closing`, `result`, `cancellation`) et leurs erreurs, au lieu d'un seul `PATCH` aux règles cachées. Ces noms préparent aussi les événements de l'itération 2 (« paris ouverts », « course terminée »).

### Séquence : enregistrement du résultat

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as FastAPI et Pydantic
    participant Route as record_race_result (routers/races.py)
    participant Module as race_lifecycle.finish
    participant DB as PostgreSQL (session SQLAlchemy)

    Client->>API: POST /races/{race_id}/result {"winner_horse_id": 2}
    alt corps invalide
        API-->>Client: 422 dans l'enveloppe ApiError
    end
    API->>Route: race_id, payload RaceResult
    Route->>DB: get_race_or_404 : SELECT races WHERE id = race_id
    alt course inconnue
        Route-->>Client: 404 Race {race_id} not found
    end
    Route->>DB: race.registrations : SELECT race_registrations WHERE race_id = race_id
    DB-->>Route: participants
    Route->>Module: finish(status, winner_horse_id, participant_ids)
    alt transition interdite ou cheval non participant
        Module-->>API: RaceStateError
        API-->>Client: 409 dans l'enveloppe (gestionnaire d'exceptions)
    end
    Module-->>Route: FINISHED
    Route->>Route: race.status = FINISHED, race.winner_horse_id = 2
    Route->>DB: commit_or_409 : UPDATE races, COMMIT
    Route->>DB: refresh : SELECT races
    Route-->>Client: 200, RaceDetail dans ApiResponse (participants, cotes, gagnant)
```

### Bilan critique

**Ce que les routes mélangent encore.** Une commande comme `record_race_result` contient à la fois :

- du **HTTP** : `HTTPException`, codes de statut, schémas `RaceResult` et `RaceDetail`, enveloppe `ApiResponse` ;
- de l'**orchestration** : charger la course, lire ses participants, appeler le module, enregistrer ;
- de l'**accès aux données** : `session.get`, `commit_or_409`, `session.refresh`. `commit_or_409` est d'ailleurs défini dans le router des chevaux et importé par celui des courses.

Seules les décisions métier sont sorties de la route, dans `race_lifecycle.py`.

**Ce que cela coûte.**

- **Tester** : le module se teste en millisecondes, mais l'orchestration (charger, appeler, enregistrer) ne se teste qu'à travers HTTP et une vraie base, avec Bruno. Une erreur d'orchestration (oublier d'enregistrer le gagnant, par exemple) n'est détectée qu'en bout de bout.
- **Faire évoluer** : les quatre commandes répètent le même enchaînement. Ajouter une étape commune (notifier Betting Service, historiser les changements d'état) oblige à modifier chaque route. Changer d'outil d'accès aux données toucherait aussi toutes les routes.
- **Réutiliser** : une autre entrée que HTTP (un consommateur d'événements, un script d'administration) ne pourrait pas déclencher une commande sans passer par FastAPI.

**Quand séparer davantage.** À la taille actuelle (quelques routes courtes), le module du cycle de vie suffit : ajouter des couches maintenant coûterait plus que cela ne rapporte. Une couche de **services applicatifs** (une fonction `record_result(race_id, winner_horse_id)` sans HTTP) et un **accès aux données isolé** se justifieront quand :

- une même commande sera déclenchée par plusieurs entrées (API, événements, script) ;
- une commande comportera plusieurs étapes au-delà du changement d'état (publication d'un événement, historique) ;
- l'orchestration deviendra assez riche pour mériter ses propres tests, sans serveur.

## Conception de Betting Service

*Conception demandée par les TD 3 et 4. Un prototype partiel est fourni dans `betting/` (parieurs et enregistrement des paris) ; le paiement des gains reste au stade de la conception.*

### Frontière entre les deux services

| Donnée | Service propriétaire |
|---|---|
| Chevaux | Racing Service |
| Hippodromes | Racing Service |
| Courses et leur état | Racing Service |
| Participants (inscriptions) | Racing Service |
| Cotes | Racing Service |
| Résultats (gagnant) | Racing Service |
| Parieurs | Betting Service |
| Soldes | Betting Service |
| Paris | Betting Service |

```mermaid
flowchart LR
    subgraph Racing["Racing Service (amont)"]
        R["Chevaux, hippodromes,<br/>courses et états,<br/>participants, cotes, résultats"]
    end
    subgraph Betting["Betting Service (aval)"]
        B["Parieurs, soldes, paris"]
    end
    Racing -- "état de la course (BETTING_OPEN, FINISHED, CANCELLED)<br/>participants et cotes<br/>gagnant" --> Betting
```

**Betting Service dépend de Racing Service**, jamais l'inverse. Il a besoin de savoir :

- à l'enregistrement d'un pari : si la course est `BETTING_OPEN`, si le cheval y participe, et sa cote ;
- au règlement : si la course est `FINISHED` et quel cheval a gagné, ou si elle est `CANCELLED`.

Racing Service n'a besoin d'aucune information sur les paris : il fonctionne seul.

### Autonomie des données

Betting Service ne doit jamais lire directement la base de Racing Service :

- **Couplage au schéma** : Racing Service ne pourrait plus renommer une colonne ou réorganiser ses tables sans casser Betting Service. Son API est son contrat public ; ses tables sont un détail interne.
- **Règles contournées** : la base ne contient que des données brutes ; les règles (cycle de vie, format des réponses) sont dans le code de Racing Service. Lire la table directement, c'est risquer d'interpréter un état autrement que lui.
- **Responsabilité et sécurité** : chaque service est seul responsable de ses données et de leur cohérence ; des identifiants d'accès partagés étendraient les droits de Betting Service au-delà de son besoin.
- **Déploiement indépendant** : chaque service peut changer de version, de base ou de moteur sans coordonner l'autre.

**Référencer une course et un cheval sans clé étrangère.** Un pari stocke `race_id` et `horse_id` comme de simples entiers, des **identifiants externes** attribués par Racing Service, sans contrainte de clé étrangère. Leur validité est vérifiée par un appel à l'API de Racing Service au moment du pari (une seule lecture, `GET /races/{race_id}`, donne l'état, les participants et leurs cotes). La cote est **copiée** dans le pari : le règlement ne dépend plus d'une donnée qui appartient à un autre service.

### Modèle du domaine

| Entité (nom dans le code) | Attributs | Associations |
|---|---|---|
| Parieur (`Bettor`) | `id`, `name`, `balance` (solde, initialisé à 1 000 crédits) | possède 0..* paris et 0..* mouvements |
| Pari (`Bet`) | `id`, `bettor_id`, `race_id` (externe), `horse_id` (externe), `stake` (mise), `odds` (cote copiée), `status`, `payout` (gain crédité, vide tant que non réglé), `placed_at`, `settled_at` | appartient à 1 parieur ; référence 1 course et 1 cheval de Racing Service par identifiant |
| Mouvement de crédits (`CreditMovement`) | `id`, `bettor_id`, `bet_id`, `kind` (`STAKE_DEBIT`, `WINNINGS_CREDIT`, `REFUND`), `amount`, `created_at` | appartient à 1 parieur et concerne 1 pari |

```mermaid
classDiagram
    direction LR
    class Bettor {
        id
        name
        balance
    }
    class Bet {
        id
        race_id (externe)
        horse_id (externe)
        stake
        odds
        status
        payout
        placed_at
        settled_at
    }
    class CreditMovement {
        id
        kind
        amount
        created_at
    }
    Bettor "1" -- "0..*" Bet : place
    Bettor "1" -- "0..*" CreditMovement : subit
    Bet "1" -- "1..2" CreditMovement : génère
```

Le mouvement de crédits rend chaque variation du solde traçable : le solde est toujours égal à 1 000 plus la somme des mouvements. Une contrainte `UNIQUE (bet_id, kind)` garantit en base qu'un pari n'est débité, crédité ou remboursé qu'une seule fois.

**Convention sur les crédits.** Les montants sont des `Decimal` (`NUMERIC(12, 2)` en base), jamais des `float`, avec deux décimales comme les cotes. La mise est saisie avec au plus deux décimales. Le gain d'un pari gagnant est `mise × cote` (mise comprise), arrondi au centième **inférieur** (`ROUND_DOWN`). Ce choix :

- est reproductible : la même mise et la même cote donnent toujours le même gain ;
- ne crée jamais de crédits qui n'existent pas : l'arrondi ne joue jamais en faveur du parieur au-delà du calcul exact ;
- reste simple à expliquer : par exemple, `10.00 × 2.55 = 25.50` et `3.33 × 2.55 = 8.4915 → 8.49`.

### Cycle de vie d'un pari

```mermaid
stateDiagram-v2
    [*] --> PLACED : enregistrement (course BETTING_OPEN, mise débitée)
    PLACED --> WON : course FINISHED, cheval gagnant (gain crédité)
    PLACED --> LOST : course FINISHED, autre cheval gagnant
    PLACED --> REFUNDED : course CANCELLED (mise recréditée)
    WON --> [*]
    LOST --> [*]
    REFUNDED --> [*]
```

- Il n'existe pas d'état « en attente de débit » : le pari et le débit de la mise sont enregistrés dans **la même transaction** de la base de Betting Service. Un parieur n'est jamais débité sans pari, et inversement.
- `WON`, `LOST` et `REFUNDED` sont terminaux : un pari n'est réglé ou remboursé **qu'une seule fois**. Le changement d'état et le crédit du solde se font dans la même transaction, et seulement si le pari est encore `PLACED` (par exemple `UPDATE … WHERE status = 'PLACED'`). Un second règlement ne trouve plus de pari `PLACED` et ne crédite rien.
- Une course annulée après la fermeture des paris rembourse tous ses paris `PLACED`.


### Contrat d'API de Betting Service

Même enveloppe que Racing Service (`success`, `data`, `message` ou `error`), montants en chaînes décimales
à deux chiffres. L'authentification est hors périmètre : l'identifiant du parieur est transmis explicitement.
La colonne « Prototype » indique ce qui existe déjà dans `betting/`.

| Opération | Méthode et chemin | Exemple de corps ou de réponse (`data`) | Succès | Erreurs | Prototype |
|---|---|---|---|---|---|
| Créer un parieur | `POST /bettors` | corps `{"name": "Lucky Luke"}` → `{"id": 1, "name": "Lucky Luke", "balance": "1000.00"}` | 201 | 422 si le nom est vide | oui |
| Consulter un parieur | `GET /bettors/{bettor_id}` | `{"id": 1, "name": "Lucky Luke", "balance": "990.00"}` | 200 | 404 | oui |
| Consulter son solde | `GET /bettors/{bettor_id}/balance` | `{"bettor_id": 1, "balance": "990.00"}` | 200 | 404 | non (le solde est dans `GET /bettors/{bettor_id}`) |
| Enregistrer un pari | `POST /bets` | corps `{"bettor_id": 1, "race_id": 7, "horse_id": 2, "stake": "10.00"}` → `{"id": 3, "bettor_id": 1, "race_id": 7, "horse_id": 2, "stake": "10.00", "odds": "2.55", "status": "PLACED", "payout": null, "placed_at": "…", "settled_at": null}` | 201 | 404 si le parieur ou la course est inconnu ; 409 si la course n'est pas `BETTING_OPEN`, si le cheval ne court pas ou si la mise dépasse le solde ; 422 si la mise n'est pas strictement positive ou a plus de deux décimales ; 503 si Racing Service est injoignable | oui |
| Consulter un pari | `GET /bets/{bet_id}` | même format que ci-dessus | 200 | 404 | oui |
| Consulter les paris d'un parieur | `GET /bettors/{bettor_id}/bets` | liste de paris | 200 | 404 si le parieur est inconnu | oui |
| Payer les gains d'une course | `POST /races/{race_id}/settlement` | → `{"race_id": 7, "race_status": "FINISHED", "won": 1, "lost": 3, "refunded": 0, "credited": "25.50"}` | 200 | 404 si la course est inconnue ; 409 si la course n'est ni `FINISHED` ni `CANCELLED` ; 503 si Racing Service est injoignable | non |

Le paiement des gains règle **tous les paris `PLACED`** de la course : `WON` (gain crédité) ou `LOST` si elle est
`FINISHED`, `REFUNDED` (mise recréditée) si elle est `CANCELLED`. Un second appel ne trouve plus de pari `PLACED` :
il répond 200 avec des compteurs à zéro et ne crédite rien.

### Séquence : enregistrement d'un pari

```mermaid
sequenceDiagram
    autonumber
    actor Parieur
    participant Bet as Betting Service (place_bet)
    participant BDB as Base de Betting Service
    participant Racing as Racing Service
    participant Rules as bet_rules.ensure_bet_allowed

    Parieur->>Bet: POST /bets {bettor_id, race_id, horse_id, stake}
    alt mise invalide (Pydantic)
        Bet-->>Parieur: 422
    end
    Bet->>BDB: SELECT bettors WHERE id = bettor_id
    alt parieur inconnu
        Bet-->>Parieur: 404 Bettor not found
    end
    Bet->>Racing: GET /races/{race_id}
    alt Racing Service injoignable
        Bet-->>Parieur: 503 Racing Service unavailable
    else course inconnue
        Racing-->>Bet: 404
        Bet-->>Parieur: 404 Race not found
    end
    Racing-->>Bet: 200 status, registrations (horse_id, odds), winner_horse_id
    Bet->>BDB: SELECT bettors FOR UPDATE (verrou et solde à jour)
    Bet->>Rules: ensure_bet_allowed(status, horse_id, participants, stake, balance)
    alt course non BETTING_OPEN, cheval absent ou solde insuffisant
        Rules-->>Bet: BetRuleError
        Bet-->>Parieur: 409 dans l'enveloppe
    end
    Bet->>BDB: UPDATE bettors SET balance = balance - stake
    Bet->>BDB: INSERT bets (cote copiée), COMMIT (une seule transaction)
    Bet-->>Parieur: 201, le pari
```

**Le format de lecture d'une course suffit-il ?** Pour **enregistrer** un pari, oui : une seule requête donne
l'état (`BETTING_OPEN`), les participants et leurs cotes. Pour **payer les gains**, aussi : l'état (`FINISHED`
ou `CANCELLED`) et `winner_horse_id`. Il manque cependant :

- **la date de fermeture des paris** (ou de chaque changement d'état) : sans elle, Betting Service ne peut pas
  prouver qu'un pari a été enregistré avant la fermeture (voir le risque 2 ci-dessous) ;
- **une notification** des changements d'état : Betting Service doit interroger Racing Service pour savoir
  qu'une course est terminée ou annulée ;
- le **nom des chevaux**, utile seulement pour l'affichage, pas pour les règles.

### Règles et risques

| Règle de Betting Service | Élément qui la protège |
|---|---|
| Capital initial de 1 000 crédits | Valeur par défaut du modèle `Bettor.balance` (`INITIAL_BALANCE` du module `bet_rules`) |
| Pari simple sur le gagnant, à cote fixe | Modèle `Bet` : un seul `horse_id` et une `odds` copiée ; aucun autre type de pari n'existe |
| Mise strictement positive | Pydantic (`Field(gt=0, decimal_places=2)`, 422), module (`ensure_bet_allowed`) et base (`CHECK stake > 0`) |
| Mise inférieure ou égale au solde | Module (`ensure_bet_allowed`), verrou `SELECT … FOR UPDATE` sur le parieur, base (`CHECK balance >= 0`) |
| Le cheval participe et la course est `BETTING_OPEN` | Module (`ensure_bet_allowed`), à partir de `GET /races/{race_id}` ; côté Racing, gel des participants dès `BETTING_OPEN` |
| Cote conservée avec le pari | Colonne `bets.odds`, copiée au moment du pari |
| Mise débitée à l'enregistrement, jamais l'un sans l'autre | Débit du solde et insertion du pari dans **la même transaction** |
| Gain calculé à partir de la mise et de la cote | Module (`compute_payout` : mise × cote, arrondi au centième inférieur, `Decimal`) |
| L'annulation rembourse les mises | Module (`refund`), appelé par le paiement des gains (conception) |
| Un pari n'est réglé ou remboursé qu'une seule fois | Module (`WON`, `LOST`, `REFUNDED` terminaux), mise à jour conditionnelle `WHERE status = 'PLACED'` dans la même transaction que le crédit, `UNIQUE (bet_id, kind)` sur les mouvements de crédits (conception) |

| Risque | Conséquence | Parade envisagée |
|---|---|---|
| Racing Service indisponible | Impossible de vérifier l'état de la course, les participants et la cote | Refuser le pari (503) plutôt que l'accepter sans vérification, avec un délai d'attente court (5 s dans le prototype) ; le paiement des gains est simplement retenté plus tard, car il est rejouable sans risque |
| Course fermée pendant l'enregistrement d'un pari | Betting Service lit `BETTING_OPEN`, Racing Service ferme les paris, puis Betting Service enregistre : un pari est accepté après la fermeture | Garder la fenêtre très courte (lecture juste avant l'écriture) ; à terme, comparer `placed_at` à une date de fermeture publiée par Racing Service, ou recevoir l'événement « paris fermés » et refuser les paris ultérieurs |
| Paiement des gains demandé deux fois | Un parieur crédité deux fois pour le même pari | Seuls les paris `PLACED` sont réglés ; changement d'état et crédit dans la même transaction, avec `UPDATE … WHERE status = 'PLACED'` ; contrainte `UNIQUE (bet_id, kind)` ; un second appel ne règle rien |

**En quoi le gel des participants et des cotes protège les paris.** Dès `BETTING_OPEN`, Racing Service refuse
toute nouvelle inscription et ne modifie plus les cotes. La cote copiée dans un pari reste donc égale à celle de
Racing Service jusqu'au résultat, et le gain calculé au règlement est celui que le parieur a vu en pariant.
Le cheval choisi ne peut pas disparaître de la course, et aucun nouveau partant ne peut changer les chances
après coup. Sans ce gel, deux parieurs sur le même cheval pourraient avoir des cotes différentes, et un pari
pourrait porter sur un cheval qui ne court plus.

### Trois façons d'intégrer les deux services

| | Appel direct | Orchestration | Chorégraphie par événements |
|---|---|---|---|
| Principe | Betting Service interroge Racing Service par HTTP au moment du pari et du paiement | Un service dédié interroge Racing Service, puis transmet à Betting Service les informations nécessaires | Racing Service publie ce qui se passe (paris ouverts, paris fermés, course terminée, course annulée) ; Betting Service garde une copie locale et réagit, sans appel synchrone |
| Prise de paris si Racing Service est arrêté | **Impossible** : chaque pari échoue (503) | **Impossible** aussi, sauf si l'orchestrateur garde une copie des courses | **Possible** pour les courses dont Betting Service a déjà reçu l'ouverture ; les événements en attente sont traités au redémarrage de Racing Service |
| Qui connaît l'enchaînement des étapes | Betting Service (le code de `place_bet`) | L'orchestrateur, seul | Personne en particulier : chaque service connaît ses propres réactions, l'enchaînement global découle des événements |
| Avantages | Simple, toujours à jour, déjà en place dans le prototype | Logique d'enchaînement centralisée et visible, services plus simples | Services découplés dans le temps, Betting Service autonome, ajout facile d'autres réactions |
| Inconvénients | Couplage fort : la disponibilité de Betting dépend de celle de Racing | Un composant de plus, qui devient un point central de défaillance | Données éventuellement en retard, messagerie à exploiter, enchaînement plus difficile à suivre et à tester |

Le prototype utilise l'**appel direct**. L'itération 2 approfondira la **chorégraphie par événements**.

## Choix, limites et usage de l'IA générative

### Choix

- **Commandes métier** (`POST` sur une sous-ressource nommée d'après l'action) plutôt que `PATCH` libre de l'état.
- **Un module pur par service** pour les règles (`race_lifecycle.py`, `bet_rules.py`), sans FastAPI, Pydantic ni SQLAlchemy, testé avec pytest.
- **Règles critiques garanties aussi par la base** (`UNIQUE`, `CHECK`, clés étrangères), en dernière ligne de défense.
- **`Decimal` partout pour les cotes et les crédits**, jamais de `float` ; gain arrondi au centième inférieur.
- **Une base par service** ; Betting Service ne connaît Racing Service que par son API.
- **Identifiants toujours lus dans les réponses** dans Bruno, pour une collection rejouable.

### Fonctionnalités réalisées

- Racing Service : chevaux (CRUD), hippodromes (lecture), courses (création, lecture, lecture enrichie), inscriptions, cycle de vie complet (ouverture et fermeture des paris, résultat, annulation), gagnant persisté.
- Tests : 9 cas du cycle de vie avec pytest, collections Bruno `racing` et `betting` rejouables.
- Betting Service (prototype) : parieurs, enregistrement et consultation des paris, règles des paris testées avec pytest.

### Fonctionnalités manquantes

- Betting Service : consultation du solde par une route dédiée, paiement des gains et remboursement (écrits et testés dans `bet_rules.py`, pas encore exposés), mouvements de crédits (`CreditMovement`).
- Aucune notification de Racing Service vers Betting Service (itération 2).

### Limites connues

- La base n'a pas de `CHECK` sur les valeurs de `status` : un état invalide écrit directement en SQL ne serait pas refusé.
- `create_all` ne fait pas évoluer le schéma : tout changement de table impose `docker compose down -v` (pas d'outil de migration).
- Un pari peut être accepté dans le court intervalle entre la lecture de la course et la fermeture des paris (voir « Règles et risques »).
- Les routes mélangent encore HTTP, orchestration et accès aux données (voir « Bilan critique »).

### Usage de l'IA générative

*À compléter et valider par le groupe : la déclaration doit refléter fidèlement les usages significatifs.*

| Outil | Usage | Ce que le groupe a vérifié ou modifié |
|---|---|---|
| *(nom de l'outil)* | *(par exemple : configuration de l'environnement, écriture ou relecture de code, requêtes Bruno, rédaction de parties de la synthèse, diagrammes)* | *(relecture, tests lancés, reformulation…)* |

## Questions des TD 1 à 4

Récapitulatif de toutes les questions posées dans les sujets, avec l'endroit du README où chacune est traitée.
« À rédiger » signale une réponse que le groupe doit encore écrire.

### TD 1 — Tutoriel : lancer Racing Service

**Questions du tutoriel**

1. Étape 2 : « Update horse with wrong age (422) » s'exécute après la suppression du cheval. Pourquoi obtient-on quand même 422 et pas 404 ? (Indice : à quel moment FastAPI valide-t-il le corps de la requête ?) — *À rédiger.*
2. Étape 2 : la collection finit par supprimer le cheval créé. Pourquoi est-ce important pour pouvoir la relancer plusieurs fois ? — *À rédiger.*
3. Étape 5 (bonus Compose Watch) : pourquoi utilise-t-on `sync` pour `app/` mais `rebuild` pour `uv.lock` ? — *À rédiger.*
4. Pour préparer la suite : dans `routers/horses.py`, une même fonction mélange du HTTP (codes, exceptions) et du SQL. Que faudrait-il changer pour tester une règle métier sans FastAPI ni PostgreSQL ? — *À rédiger (prolongée par « Architecture interne et règles métier »).*

**Synthèse : section « Contexte, périmètre et contrat d'interface »**

5. Présentez Jolly Jumper et le rôle de Racing Service. — En-tête du README ; *à développer dans la synthèse.*
6. Documentez le contrat d'interface dans un tableau : méthode, chemin, corps de requête, code de succès, erreurs possibles et message. — Section « Routes ».
7. Indiquez pour chaque opération si elle est **sûre** (elle ne modifie rien) et si elle est **idempotente** (la répéter produit le même effet), avec une justification. — *À rédiger.*
8. Expliquez la différence entre `PATCH` et `PUT`. — *À rédiger.*

**Critère de réussite (à savoir expliquer à l'oral)**

9. Quelle est la différence entre un schéma Pydantic et un modèle SQLAlchemy ? Pourquoi une contrainte est-elle déclarée dans la base de données alors que Pydantic valide déjà les données ?

### TD 2 — Courses et relations entre entités

**Questions des étapes**

1. Étape 4 : on pourrait vérifier en Python, avant l'insertion, que le cheval n'est pas déjà inscrit. Pourquoi la contrainte d'unicité de la base de données reste-t-elle indispensable si deux requêtes identiques arrivent au même instant ? — *À rédiger.*
2. Étape 5 : la base de données pourrait aussi supprimer automatiquement les inscriptions du cheval (suppression en cascade). Pourquoi est-ce une mauvaise idée pour une course déjà programmée ? — *À rédiger.*
3. Étape 2 : le statut initial peut être fixé dans le modèle SQLAlchemy (valeur par défaut de la colonne) ou dans la route : choisissez et justifiez. — *À rédiger.*

**Synthèse : section « Modèle de données »**

4. Modèle conceptuel : entités Hippodrome, Cheval, Course et Inscription, leurs attributs, identifiants et cardinalités. — Section « Modèle conceptuel ».
5. Modèle relationnel : colonnes, types, clés primaires et étrangères, contraintes d'unicité et de vérification. — Section « Modèle relationnel ».
6. Justifications, en quelques lignes chacune (section « Justifications », *à rédiger*) :
   - pourquoi la clé étrangère entre hippodrome et course est placée dans la table `races`, et non dans `racecourses` ;
   - en quoi l'association plusieurs-à-plusieurs entre cheval et course se décompose en deux associations un-à-plusieurs ;
   - pourquoi la cote appartient à l'inscription, et non au cheval ou à la course ;
   - pourquoi l'inscription est une entité à part entière, et non une simple table d'association ;
   - pourquoi chaque règle est protégée à la fois par Pydantic et par la base de données ;
   - pourquoi la cote est un `Decimal` et jamais un `float` ;
   - pourquoi un cheval inscrit ne peut pas être supprimé.
7. Limites : ce que le modèle ne gère pas encore. — Section « Limites connues ».

### TD 3 — Règles métier et cycle de vie des courses

**Étape 1 : analyser le code existant** (section « Analyse du code (étape 1) », réponses *à rédiger*)

1. Quelles règles métier sont exprimées dans la fonction d'inscription, et lesquelles ne le sont que par une contrainte de la base de données ?
2. Que faudrait-il démarrer pour tester la règle « un cheval n'est inscrit qu'une fois à une course » ?
3. Si plusieurs routes devaient vérifier l'état d'une course, que se passerait-il en cas de changement de règle ?

**Synthèse : Racing Service**

4. Les réponses de l'étape 1, avec le code annoté. — Section « Analyse du code (étape 1) ».
5. Règles métier : diagramme d'états de la course, puis tableau associant à chaque règle l'endroit où elle est garantie et le test qui la vérifie. Pourquoi certaines règles sont-elles garanties à plusieurs endroits ? — Sections « Cycle de vie d'une course » et « Où chaque règle est garantie ».
6. Règles centralisées ou dispersées : comparez le module à une version où chaque route vérifierait elle-même l'état. Que se passerait-il si un nouveau développeur ajoutait une route qui modifie directement l'état ? — Section « Règles centralisées ou dispersées ».

**Synthèse : conception de Betting Service (frontière et domaine)**

7. Proposez une convention pour la précision des crédits et la règle d'arrondi des gains, justifiez-la, sans jamais utiliser de `float`. — Section « Conception de Betting Service ».
8. Frontière entre les deux services : attribuez chaque donnée (chevaux, hippodromes, courses, participants, cotes, résultats, parieurs, soldes, paris) à un seul service propriétaire ; carte des contextes (qui dépend de qui, pour quelles informations ?). — Section « Frontière entre les deux services ».
9. Autonomie des données : pourquoi Betting Service ne devrait-il jamais lire directement la base de Racing Service ? Comment un pari référence-t-il une course et un cheval sans clé étrangère vers une autre base ? — Section « Autonomie des données ».
10. Modèle du domaine : entités du contexte des paris, leurs noms dans le code, attributs et associations, puis diagramme d'états d'un pari. — Sections « Modèle du domaine » et « Cycle de vie d'un pari ».

**Critère de réussite (à savoir expliquer à l'oral)**

11. Où est décidée une transition, et pourquoi l'inscription est-elle refusée dès l'ouverture des paris ?

### TD 4 — Commandes métier et lecture d'une course

**Synthèse : Racing Service**

1. Commandes métier : pourquoi `POST /races/{race_id}/betting-opening` plutôt que `PATCH /races/{race_id}` avec `{"status": "BETTING_OPEN"}` ? — Section « Commandes métier plutôt que PATCH ».
2. Diagramme de séquence de l'enregistrement du résultat, de la requête HTTP à la base, puis retour. — Section « Séquence : enregistrement du résultat ».
3. Bilan critique : ce que les routes mélangent encore (HTTP, orchestration, accès aux données), ce que cela coûte pour tester ou faire évoluer Racing Service, et à partir de quand une séparation plus nette du code se justifierait. — Section « Bilan critique ».

**Synthèse : conception de Betting Service (contrat et échanges)**

4. Contrat d'API : création et consultation d'un parieur, consultation de son solde, enregistrement d'un pari, consultation des paris d'un parieur, paiement des gains. Pour chaque opération : méthode, chemin, exemple de JSON, codes de succès et d'erreur. — Section « Contrat d'API de Betting Service ».
5. Diagramme de séquence de l'enregistrement d'un pari, avec l'échange entre Betting Service et Racing Service. Le format de lecture d'une course fournit-il tout ce dont Betting Service a besoin ? Sinon, qu'est-ce qui manque ? — Section « Séquence : enregistrement d'un pari ».
6. Règles et risques, dans un seul tableau : pour chaque règle, l'élément qui la protège ; puis trois risques (Racing Service indisponible, course fermée pendant l'enregistrement d'un pari, paiement des gains demandé deux fois), avec conséquence et parade. En quoi le gel des participants et des cotes dès `BETTING_OPEN` protège-t-il les paris ? — Section « Règles et risques ».
7. Trois façons d'intégrer les deux services (appel direct, orchestration, chorégraphie par événements). Pour chacune : que se passe-t-il pour la prise de paris si Racing Service est arrêté ? Quel composant connaît l'enchaînement des étapes ? — Section « Trois façons d'intégrer les deux services ».

**Finalisation**

8. Relire l'ensemble, compléter la section « Choix, limites et usage de l'IA générative » et vérifier que chaque diagramme est cohérent avec le code rendu. — Section « Choix, limites et usage de l'IA générative » ; déclaration de l'IA *à compléter*.

**Critère de réussite (à savoir expliquer à l'oral)**

9. Chaque membre du groupe sait expliquer une règle métier, l'endroit où elle est garantie et le test qui la vérifie.
