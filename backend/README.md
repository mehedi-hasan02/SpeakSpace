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
│   ├── core/                settings and error handling
│   ├── db/                  engine, sessions, base model
│   └── api/v1/              versioned router and health check
├── alembic/                 database migrations
├── tests/
└── Dockerfile               dev and production targets
```

Feature code will live in `app/modules/<feature>/` with `models`, `schemas`, `repositories`,
`services`, `dependencies` and `controllers` files. Controllers call services, services hold the
rules, and repositories are the only layer that queries the database.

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

Run these from the repository root while the stack is up.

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
```

New migration files are formatted with Ruff, and Alembic's generated comment lines are removed
automatically.

## Configuration

All settings come from environment variables. Docker compose reads them from the root `.env`
file; see `.env.example` for the full list.

| Variable             | Meaning                                                   |
| -------------------- | --------------------------------------------------------- |
| `APP_ENV`            | `development`, `test` or `production`                     |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Database credentials                       |
| `DB_HOST_PORT`       | Port for connecting to Postgres from your machine         |
| `API_HOST_PORT`      | Port for the API on your machine                          |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Keys the LiveKit server accepts        |
| `LIVEKIT_NODE_IP`    | Address LiveKit tells browsers to send audio to           |

## API errors

Every error has the same shape:

```json
{ "error": { "code": "COMMUNITY_NOT_FOUND", "message": "Community not found.", "details": { "key": "..." } } }
```
