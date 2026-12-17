# Jolly Jumper — Racing Service

API REST de gestion des chevaux de Jolly Jumper (TD 1 — Technologies du Web, M2 Sciences des Données).
Racing Service gère les chevaux ; les courses et les inscriptions 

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
La collection supprime le cheval qu'elle crée, elle peut donc être relancée à volonté.

## Routes

| Méthode | Chemin | Succès | Message |
|---|---|---|---|
| GET | `/horses` | 200 | All horses retrieved |
| GET | `/horses/{horse_id}` | 200 | Horse #{id} retrieved |
| POST | `/horses` | 201 | Horse #{id} created |
| PATCH | `/horses/{horse_id}` | 200 | Horse #{id} updated |
| PUT | `/horses/{horse_id}` | 200 | Horse #{id} replaced |
| DELETE | `/horses/{horse_id}` | 200 | Horse #{id} deleted |

Toutes les réponses suivent la même enveloppe :

```json
{ "success": true, "data": { "id": 1, "name": "Silver Star", "age": 5 }, "message": "Horse #1 created" }
{ "success": false, "error": "Horse 999 not found" }
```
