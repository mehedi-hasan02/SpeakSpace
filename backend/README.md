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
| Real-time  | LiveKit server (WebRTC audio), LiveKit Agents worker      |
| AI         | Gemini speech-to-text, chat model and text-to-speech      |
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
│   ├── integrations/
│   │   ├── livekit/         rooms, agent dispatch and join tokens
│   │   ├── llm/             streaming chat model interface
│   │   └── gemini/          Gemini chat model and streaming text-to-speech
│   ├── modules/
│   │   ├── users/           accounts, login, profile and learning preferences
│   │   ├── communities/     communities and ready-made templates
│   │   ├── members/         AI members of a community (personality, role, voice)
│   │   └── sessions/        practice sessions, their messages and learner speech
│   ├── realtime/            the voice agent worker
│   │   ├── worker.py        LiveKit entrypoint: one job per session
│   │   ├── conversation.py  turn loop: who speaks, in which voice, when
│   │   ├── orchestrator.py  rule-based choice of the next speaker and move
│   │   ├── personas.py      short prompts for each member's line
│   │   ├── teacher.py       silent teacher: saves the learner's speech segments
│   │   └── store.py         database reads and writes for the worker
│   └── devtools/            manual voice test page and helper script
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
| `GET, POST /sessions`                        | List my sessions, or start one for a community (needs 2+ members) |
| `GET /sessions/{id}`                         | One session with its conversation messages    |
| `POST /sessions/{id}/join`                   | Short-lived LiveKit token for that session's room |
| `POST /sessions/{id}/end`                    | End the session and close its room            |

Logging out or changing the password increases the user's token version, which makes every older
token invalid.

A user can have only one open session at a time; the database enforces this with a partial unique
index. A join token works for 5 minutes and only lets the learner publish a microphone in that one
room.

## How a voice conversation runs

1. `POST /sessions` saves the session and creates a LiveKit room that dispatches the agent, with
   the session id as metadata.
2. The `agent` worker joins and waits for the learner. Once the learner is in, it loads the
   community and members and marks the session active.
3. One agent participant speaks for every member. Before each line it switches the TTS voice to
   that member, so two members can never talk at once. It publishes
   `active_speaker_id` and `active_speaker_name` as participant attributes while a member is
   speaking.
4. The orchestrator picks the next speaker and move with plain rules: it aims for the learner to
   speak 40–50% of the time, never lets the same member speak twice in a row, nudges after 8
   seconds of silence, rotates the community's topics and wraps up one minute before the end. The
   chat model only writes the chosen member's short line.
5. The silent teacher saves each learner turn (text, start and end time, word count) to
   `speech_transcripts`. It never speaks and no audio is stored. Every line, from members and
   learner, goes to `messages`.
6. The session ends after the wrap-up line, when the learner leaves, or through
   `POST /sessions/{id}/end`. The worker then saves speech and token usage to `sessions.usage`.
   If the job fails, the session is marked `failed` and the room is closed.

Voice activity detection (Silero) and end-of-turn detection (LiveKit's local `v1-mini` model) run
inside the worker; both models ship inside their Python packages.

All three AI services use Gemini with one API key:

| Job            | Model (default)              | How it is called                                       |
| -------------- | ---------------------------- | ------------------------------------------------------ |
| Speech-to-text | `gemini-3.5-transcribe-live` | LiveKit's Gemini STT plugin, verbatim mode             |
| Member lines   | `gemini-3.5-flash-lite`      | `app/integrations/gemini/llm.py`, minimal thinking     |
| Text-to-speech | `gemini-3.8-flash-lite-tts`  | `app/integrations/gemini/tts.py`, one streaming request per line |

The text-to-speech is our own small LiveKit TTS class because LiveKit's Gemini TTS plugin calls the
`v1` API, which the TTS models reject, and does not stream. Ours calls `v1beta` with streaming, so a
line starts playing after about 0.8 seconds.

Gemini's free tier is too small for a full session: it allows only 10 text-to-speech requests a day
and about 25 chat requests a minute. Turn on billing for the key before a 10-minute test.

If member lines fail with `generate_content_free_tier_requests` in the agent log, Google still counts the
key's project as free tier for text-to-speech. Check the project at https://ai.dev/rate-limit, or create
the key inside the project that has billing.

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
| `agent`   | LiveKit Agents worker for voice sessions | health on port 8081 inside Docker |
| `migrate` | Runs `alembic upgrade head`, then exits | none                         |

The API waits for `migrate` to finish, so the database is always up to date when it starts.

The agent does not reload on file changes (LiveKit removed in-process reload). After changing code
in `app/realtime/`, run `docker compose restart agent`.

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
| `LIVEKIT_PUBLIC_URL` | LiveKit address for browsers (`ws://localhost:7880`)      |
| `LIVEKIT_URL`        | LiveKit address inside Docker; set by docker compose      |
| `GEMINI_API_KEY`     | Needed by the agent worker for speech and the chat model  |
| `GEMINI_LLM_MODEL`, `GEMINI_STT_MODEL`, `GEMINI_TTS_MODEL` | Model names, with low-latency defaults |
| `AGENT_IDLE_PROCESSES` | Warm job processes the worker keeps ready (default 1)   |

## Manual voice test

You need `GEMINI_API_KEY` in `.env` (with billing turned on), a microphone and Chrome.

```bash
docker compose up -d --build
python3 -m http.server 8090 -d backend/app/devtools
docker compose exec api python -m app.devtools.voice_test start
```

Open the test page link that the last command prints within 5 minutes and press **Join and
unmute**. The page plays the members, shows who is speaking and writes a live transcript. You can
also paste the printed URL and token into the LiveKit Agents Playground. When you are done, press
**Leave**, then check what was saved:

```bash
docker compose exec api python -m app.devtools.voice_test report <session-id>
```

The report lists every message, the number of learner segments, the learner's share of talk time,
any overlapping member lines, and the usage that was recorded.

## API errors

Every error has the same shape:

```json
{ "error": { "code": "COMMUNITY_NOT_FOUND", "message": "Community not found.", "details": { "key": "..." } } }
```
