# Jolly Jumper — Racing Service

API REST de Jolly Jumper (Technologies du Web, M2 Sciences des Données).
Racing Service gère les chevaux, les hippodromes, les courses et les inscriptions des chevaux aux courses.

## Membres du groupe

- Alimatou Sadiya DIAHO
- Assia
- Hocine


## Stack

- **FastAPI** et **Pydantic** pour l'API et la validation des données
- **SQLAlchemy** et **PostgreSQL 17** pour la persistance
- **Docker Compose** pour lancer la base, l'API et Adminer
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
```

Le mot de passe doit être **le même** dans `racing-db/.env` et `racing/.env`.
Les fichiers `.env` ne sont jamais versionnés.

## Lancement

```bash
docker compose up --build
```

En développement, avec rechargement automatique du code :

```bash
docker compose up --watch
```

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| Documentation interactive (Swagger) | http://localhost:8000/docs |
| Adminer (base de données) | http://localhost:8080 |

Arrêt : `docker compose down`. Les données sont conservées dans un volume ;
`docker compose down -v` les supprime définitivement.

## Tests

Dans Bruno, ouvrez le dossier `bruno/racing`, sélectionnez l'environnement `racing`,
puis lancez toute la collection avec **Run** : toutes les assertions doivent passer.
Les identifiants sont récupérés dans les réponses (`bru.setVar`), jamais écrits en dur :
la collection peut être relancée autant de fois que nécessaire.

## Routes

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
| GET | `/races/{race_id}` | 200 | 404 | Race #{id} retrieved |
| POST | `/races/{race_id}/registrations` | 201 | 404 si la course ou le cheval est inconnu, 409 si déjà inscrit, 422 | Horse #{id} registered in race #{id} |
| GET | `/races/{race_id}/registrations` | 200 | 404 | Registrations of race #{id} retrieved |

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
```

- Un hippodrome accueille **plusieurs** courses ; une course se déroule dans **un seul** hippodrome (1-N).
- Un cheval peut courir **plusieurs** courses ; une course réunit **plusieurs** chevaux (N-N).
  Cette association porte une donnée, la cote : elle devient l'entité d'association **Inscription**.

### Modèle relationnel

```mermaid
erDiagram
    racecourses ||--o{ races : "racecourse_id"
    races ||--o{ race_registrations : "race_id"
    horses ||--o{ race_registrations : "horse_id"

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

*À compléter par le groupe.*

- Rien n'empêche encore d'inscrire un cheval à une course terminée (TD 4).
