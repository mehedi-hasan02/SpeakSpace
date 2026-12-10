# SpeakSpace Backend

The API and AI workers for **SpeakSpace**, a platform where learners practise spoken English in
group voice conversations with AI community members, while a silent AI teacher evaluates their
speaking.

## Tech stack

| Part       | Choice                                                    |
| ---------- | --------------------------------------------------------- |
| Language   | Python 3.13, managed with uv                              |
| API        | FastAPI, Pydantic v2                                      |
| Database   | PostgreSQL 17, async SQLAlchemy 2 + asyncpg, Alembic      |
| Queue      | Redis                                                     |
| Real-time  | LiveKit server (WebRTC audio)                             |
| Quality    | Ruff (lint and format), mypy (strict), pytest             |
| Run        | Docker and docker compose                                 |

## Project structure

```
backend/
├── app/
│   ├── main.py              FastAPI app
│   ├── core/                settings, security, errors, shared validators
│   ├── db/                  engine, sessions, base model
│   ├── api/v1/              versioned router and health check
│   └── modules/
│       ├── users/           accounts, login, profile and learning preferences
│       ├── communities/     communities and ready-made templates
│       └── members/         AI members of a community (personality, role, voice)
├── alembic/                 database migrations
├── tests/
└── Dockerfile               dev and production targets
```

Each module has `models`, `schemas`, `repositories`, `services`, `dependencies` and `controllers`
files. Controllers call services, services hold the rules, and repositories are the only layer
that queries the database.

Every community and member lookup includes the owner's id, so a user can never read or change
another user's data. Asking for someone else's community returns 404, the same as one that does
not exist.

## API

All routes are under `/api/v1`. Interactive docs: http://localhost:8001/docs

| Method and path                              | Purpose                                       |
| -------------------------------------------- | --------------------------------------------- |
| `POST /auth/register`                        | Create an account                             |
| `POST /auth/login`                           | Get an access token (form: username, password) |
| `POST /auth/logout`                          | End every login of this user                  |
| `GET /auth/me`                               | Current user                                  |
| `PATCH /users/me`                            | Update name, English level, goal, language    |
| `POST /users/me/password`                    | Change password; returns a new token          |
| `GET /community-templates`                   | Ready-made communities (TechTalk and others)  |
| `GET, POST /communities`                     | List or create my communities                 |
| `POST /communities/from-template`            | Create a community and its members from a template |
| `GET, PATCH, DELETE /communities/{id}`       | One community, with its members               |
| `GET, POST /communities/{id}/members`        | List or add AI members (2 or 3 per community) |
| `GET, PATCH, DELETE /members/{id}`           | One AI member                                 |
| `GET /voices`                                | Voices an AI member can use                   |

Logging out or changing the password increases the user's token version, which makes every older
token invalid.

## Running with Docker

From the repository root:

```bash
cp .env.example .env
docker compose up --build
```

Set `DB_PASSWORD` and `LIVEKIT_API_SECRET` in `.env` first. The LiveKit secret must be at least
32 characters.

`docker compose up` also loads `docker-compose.override.yml`, which is the development setup: the
source folders are mounted into the container and the API reloads when a file changes. To run the
production images only:

```bash
docker compose -f docker-compose.yml up --build
```

| Service   | Purpose                               | Address on your machine        |
| --------- | ------------------------------------- | ------------------------------ |
| `api`     | FastAPI                               | http://localhost:8001/docs     |
| `db`      | PostgreSQL                            | localhost:5434                 |
| `redis`   | Queue and short-lived session state   | inside Docker only             |
| `livekit` | Real-time audio server                | ws://localhost:7880            |
| `migrate` | Runs `alembic upgrade head`, then exits | none                         |

The API waits for `migrate` to finish, so the database is always up to date when it starts.

## Common commands

Run these from the repository root while the stack is up. Tests use a separate
`speakspace_test` database that is rebuilt on every run, so they never touch your data.

```bash
docker compose exec api pytest
docker compose exec api ruff check app tests
docker compose exec api ruff format app tests
docker compose exec api mypy app tests
```

Create a migration after changing a model:

```bash
docker compose exec api alembic revision --autogenerate -m "create users table"
docker compose exec api alembic upgrade head
docker compose exec api alembic check
```

`alembic check` fails if a model changed without a migration.

New migration files are formatted with Ruff, and Alembic's generated comment lines are removed
automatically.

## Configuration

All settings come from environment variables. Docker compose reads them from the root `.env`
file; see `.env.example` for the full list.

| Variable             | Meaning                                                   |
| -------------------- | --------------------------------------------------------- |
| `APP_ENV`            | `development`, `test` or `production`                     |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Database credentials                       |
| `JWT_SECRET_KEY`     | Key for signing access tokens, at least 32 characters     |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | How long a login lasts                           |
| `DB_HOST_PORT`       | Port for connecting to Postgres from your machine         |
| `API_HOST_PORT`      | Port for the API on your machine                          |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Keys the LiveKit server accepts        |
| `LIVEKIT_NODE_IP`    | Address LiveKit tells browsers to send audio to           |

## API errors

Every error has the same shape:

```json
{ "error": { "code": "COMMUNITY_NOT_FOUND", "message": "Community not found.", "details": { "key": "..." } } }
```
