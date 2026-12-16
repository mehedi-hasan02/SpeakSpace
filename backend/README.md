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
| Queue      | Redis with arq (session evaluations)                      |
| Real-time  | LiveKit server (WebRTC audio), LiveKit Agents worker      |
| AI         | Gemini speech-to-text and chat model; Kokoro voices (local) |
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
│   │   ├── llm/             chat model interfaces (streaming and JSON)
│   │   ├── gemini/          Gemini chat model, JSON answers and streaming text-to-speech
│   │   └── kokoro/          Kokoro text-to-speech client and member voices
│   ├── modules/
│   │   ├── users/           accounts, login, profile and learning preferences
│   │   ├── communities/     communities and ready-made templates
│   │   ├── members/         AI members of a community (personality, role, voice)
│   │   ├── sessions/        practice sessions, their messages and learner speech
│   │   └── reports/         speaking reports, fluency metrics, scoring rules, progress
│   ├── realtime/            the voice agent worker
│   │   ├── worker.py        LiveKit entrypoint: one job per session
│   │   ├── conversation.py  turn loop: who speaks, in which voice, when
│   │   ├── orchestrator.py  rule-based choice of the next speaker and move
│   │   ├── personas.py      short prompts for each member's line
│   │   ├── speech_gate.py   sends speech-to-text only the learner's speech
│   │   ├── teacher.py       silent teacher: saves the learner's speech segments
│   │   ├── farewell.py      tells the learner's browser to leave before the room closes
│   │   └── store.py         database reads and writes for the worker
│   ├── workers/             arq evaluator worker and its Redis queue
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
| `GET /sessions/allowance`                    | Sessions used and left in the last 24 hours, and when the next one opens |
| `GET /sessions/{id}`                         | One session with its conversation messages    |
| `POST /sessions/{id}/join`                   | Short-lived LiveKit token for that session's room |
| `POST /sessions/{id}/end`                    | End the session and close its room            |
| `GET /sessions/{id}/report`                  | The speaking report for that session (or its status while pending) |
| `POST /sessions/{id}/report/retry`           | Evaluate a failed report again (at most 3 times) |
| `GET /reports`                               | My reports, newest first (`limit`, default 20) |
| `GET /progress`                              | Score history and trend per skill across sessions |

Logging out or changing the password increases the user's token version, which makes every older
token invalid.

A user can have only one open session at a time; the database enforces this with a partial unique
index.

To protect the free Gemini quota, a user can start at most `DAILY_SESSION_LIMIT` sessions (default
3) in any 24 hours. Sessions that ended as `failed` do not count. Over the limit, `POST /sessions`
answers 429 with code `DAILY_SESSION_LIMIT`, a message that says when the next session opens, and
`details.available_at`. `DAILY_SESSION_LIMIT=0` turns the limit off. A join token works for 5 minutes and only lets the learner publish a microphone in that one
room.

## How a voice conversation runs

1. `POST /sessions` saves the session and creates a LiveKit room that dispatches the agent, with
   the session id as metadata.
2. The `agent` worker joins and waits up to 5 minutes for the learner. Once the learner is in,
   it loads the community and members and marks the session active. If the learner never comes,
   the session is marked `failed` and the room is closed.
3. One agent participant speaks for every member. Before each line it switches the TTS voice to
   that member, so two members can never talk at once. It publishes
   `active_speaker_id` and `active_speaker_name` as participant attributes while a member is
   speaking.
4. The orchestrator picks the next speaker and move with plain rules: it aims for the learner to
   speak 40–50% of the time, never lets the same member speak twice in a row, nudges after 8
   seconds of silence, rotates the community's topics and wraps up one minute before the end. When
   the learner has talked a lot, one member asks another a question about what the learner said,
   and that member answers it before asking the learner something new. If the learner starts
   talking before that answer is heard, the answer is dropped and the learner's turn goes on as
   usual. The chat model only writes the chosen member's short line. Each line's prompt lists the
   questions members already asked in the session (the latest 12), so they ask something new.
   A short learner line that asks to hear something again ("can you repeat?", "pardon?", "I didn't
   catch that", or Bangla such as "আবার বলো" or "বুঝিনি"; the phrases live in
   `app/realtime/repeat_request.py`) is the exception. The member who spoke last asks their last
   question again in the same or simpler words, nobody is handed over to, and the line does not
   count as an answer towards the next topic.
5. The silent teacher saves each learner turn (text, start and end time, word count) to
   `speech_transcripts`. It never speaks. Every line, from members and
   learner, goes to `messages`.
6. The session ends after the wrap-up line, when the learner leaves, or through
   `POST /sessions/{id}/end`. After the wrap-up line the agent waits one second, sets the
   `session_finished` attribute and gives the learner's browser up to 3 seconds to leave before it
   deletes the room, so the browser closes its own connection instead of being cut off. The worker then saves speech and token usage to `sessions.usage`.
   If the job fails, the session is marked `failed` and the room is closed.

7. When a session ends normally (through the end endpoint or the worker's own finish), a `pending`
   report is saved and an evaluation job is queued in Redis. Both paths use the same job id, so a
   session is evaluated once.

Voice activity detection (Silero) and end-of-turn detection (LiveKit's local `v1-mini` model) run
inside the worker; both models ship inside their Python packages.

A member stops talking only when speech-to-text hears at least one word from the learner
(`INTERRUPTION_MIN_WORDS`), so background noise alone does not cut a member off.
A member replies only after the learner has been quiet for at least 0.6 seconds
(`TURN_END_MIN_SILENCE_SECONDS`), which gives slow speech-to-text time to catch up before the turn
is decided.

If Gemini is busy when a member's line is requested (429 or a 5xx answer), the line is asked for
once more after half a second. If it still fails, or fails for another reason, that member stays
quiet, the agent logs "<member> could not speak" and no new line starts for 8 seconds, so a busy
model is not asked again every second. A learner who speaks still gets an answer at once. A line's
text must always end without an error (`collect_text` makes sure of that): if it raises, LiveKit
never ends the text-to-speech input and the session goes silent until its time runs out.

Speech-to-text is paid by the second of audio, so it gets only the learner's speech
(`app/realtime/speech_gate.py`). A second Silero stream listens to the learner's microphone. When
speech starts, the half second before it is sent first, so no first word is lost; after the speech
ends, one more second is sent so Gemini can finish the turn. In three 5-minute bot sessions it got
33–38% of the learner's audio, and the final transcript arrived as fast as without the gate (about
1.4 seconds after the learner stopped). Gemini closes a stream that gets no audio for about 60
seconds, and LiveKit ends the session after four such closes in a row, so after 20 seconds without
sending anything the gate sends one frame of pure silence, the size of a microphone frame, to keep
the stream open. Silence rather than real background sound, because Gemini can invent words from
noise.

Speech-to-text, member lines and the evaluator use Gemini with one API key. Member voices come
from **Kokoro**, a free open-source voice model that runs on your own machine:

| Job            | Model (default)              | How it is called                                       |
| -------------- | ---------------------------- | ------------------------------------------------------ |
| Speech-to-text | `gemini-3.5-transcribe-live` | LiveKit's Gemini STT plugin, verbatim mode, English and Bangla (`en-US`, `bn-BD`) |
| Member lines   | `gemini-3.5-flash-lite`      | `app/integrations/gemini/llm.py`, minimal thinking     |
| Text-to-speech | Kokoro-82M (`TTS_PROVIDER=kokoro`) | `app/integrations/kokoro/tts.py`, one streaming request per line |
| Evaluation     | `gemini-3.5-flash-lite`      | `app/integrations/gemini/structured.py`, JSON answer   |
| Pronunciation  | `gemini-3.5-flash`           | the same class, with the learner's recording as WAV    |

On a Mac, Kokoro runs on the GPU outside Docker (see `kokoro/README.md`); start it with
`./kokoro/run.sh` before a voice session. The agent reaches it at `KOKORO_URL`. If it is not running,
the session is marked `failed` and the agent log says how to start it. A typical line starts playing
about 0.2 seconds after it is requested.

Each member's Gemini voice name is mapped to a Kokoro voice of the same gender
(`app/integrations/kokoro/voices.py`), so no data changes; if two members of one session would get
the same Kokoro voice, the second gets another one. Beginners hear the members a little slower.

With Kokoro, a session fits Gemini's free tier: about 40 chat requests for a 10-minute session, one
speech-to-text stream (carrying only the learner's speech) and one evaluation request and one pronunciation request. Check your limits at https://ai.dev/rate-limit.
The free tier may use what is sent to improve Google's products, so use a paid key before real
learners practise.

Gemini text-to-speech is still available with `TTS_PROVIDER=gemini`. It is our own small streaming
class, because LiveKit's Gemini TTS plugin calls the `v1` API, which the TTS models reject. Its free
tier allows only 10 requests a day, so it needs billing.

## How a session is evaluated

The `evaluator` service is an arq worker (`app/workers/evaluator.py`). It picks up the job about 10
seconds after the session ends, so the last speech segment is saved first.

1. It reads the learner's segments from `speech_transcripts` and the members' lines from `messages`.
2. **Fluency** is measured, not guessed (`app/modules/reports/metrics.py`): words per minute while
   speaking, words per turn, the share of very short turns, the time between a member finishing
   and the learner starting, and the learner's share of talk time. Fixed bands turn speed, turn
   length and reply time into a 0–100 score (`scoring.py`). The variety of words is counted and
   shown but does not change any score. Fluency is marked strictly: points come off for frequent
   filler sounds (none up to 2 per 100 words, 25 at 10 per 100, 40 at 20 or more) and for words
   that are not English (10 at 5% of the words, 35 at 20%, 60 at half). Speech-to-text allows
   English and Bangla, so Bangla arrives in its own script and is counted
   (`app/core/words.py` counts the South Asian scripts; `english_share` is the English part).
   Live speech-to-text drops most fillers, so the filler count is the larger of the transcript's
   count and the one from the pronunciation check (step 4).
3. **Grammar, vocabulary and coherence** come from one Gemini call (`GEMINI_EVAL_MODEL`) that must
   answer as JSON matching a schema. Each skill has a 0–100 score or `null`, a short summary and
   examples quoted from the learner. The prompt asks for a strict, IELTS-like examiner: fillers
   and false starts count against coherence, and every non-English word lowers vocabulary and
   coherence, with the English way to say it as an example.
4. **Pronunciation** is judged from audio, because a transcript always shows the word the learner
   meant, not how it sounded. The agent saves the learner's speech (the same audio speech-to-text
   gets, 16 kHz mono, at most 15 minutes) to `RECORDINGS_DIR/<session id>.pcm` on the shared
   `recordings` volume (`app/realtime/recording.py`). The evaluator sends it as WAV to
   `GEMINI_LISTEN_MODEL` (`app/modules/reports/pronunciation.py`), which returns a score, up to
   three mispronounced words (how each sounded, the word meant and a tip) and a word-for-word
   transcript; the code counts the fillers in it, because the model counts badly. An accent alone
   is not an error: a word counts as wrong when a listener could mishear it. Recordings under 20
   seconds are not sent. The recording is deleted as soon as the report is saved, and a job every
   hour deletes any recording older than a day (failed sessions, failed reports). If the check
   still fails on the last try, the report is saved without a pronunciation score.
   `gemini-3.5-flash-lite` was not good enough for this: it heard Bangla as Hindi and invented
   fillers. On a recording that repeats one clip for 15 minutes even `gemini-3.5-flash` counted
   fewer fillers than were said, so treat the count on long recordings as a lower bound.
5. Rules keep the scores honest:
   - Below about 40 English words or 3 turns, nothing is scored from the transcript and
     `GEMINI_EVAL_MODEL` is not called. Vocabulary needs at least 60 words.
   - An example is kept only if its quote really appears in what the learner said.
   - Scores are clamped to 0–100; the overall score needs at least two scored skills.
6. The report is saved as `completed`. Quota and server errors are retried up to 3 times; after
   that, or for errors that will not pass, the report is saved as `failed`.
7. The learner can ask for a failed report again with `POST /sessions/{id}/report/retry`. The report
   goes back to `pending` and is queued again. Each report allows 3 such retries (`retries_left` in
   the report); after that the endpoint answers 429 with code `REPORT_RETRY_LIMIT`, and a report
   that did not fail answers 409 with `REPORT_NOT_FAILED`.

A job inside the worker runs every minute. It re-queues reports that have waited in `pending` for
over a minute (for example if Redis was down when the session ended) and marks those that have
waited for over an hour as `failed`. The wait counts from the report's last change, so a report
that is retried long after its session gets the full hour again.

A second job, also every minute, marks a session that is still `created` after 6 minutes as
`failed` and closes its room. That happens when LiveKit lost the agent dispatch, for example
because the session started while the agent was restarting. Without it, the learner could not
start a new session. The 6 minutes are longer than the agent's 5-minute wait for the learner, so a
learner who is slow to join is never cut off.

`GET /progress` uses the last 50 completed reports. A skill's trend compares the average of the
latest sessions with earlier ones: a change of 3 points or more is `up` or `down`, otherwise
`steady`. With fewer than two scores the trend is `null`.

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
| `evaluator` | arq worker that writes speaking reports | inside Docker only           |
| `web`     | Next.js learner app: dashboard, communities, voice room, reports, progress (see `frontend/README.md`) | http://localhost:3000 |
| `migrate` | Runs `alembic upgrade head`, then exits | none                         |

The API waits for `migrate` to finish, so the database is always up to date when it starts.

The agent does not reload on file changes (LiveKit removed in-process reload). After changing code
in `app/realtime/`, run `docker compose restart agent`. In development the `evaluator` runs under
`watchfiles`, which restarts the whole worker process when a Python file in `app/` changes.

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
| `REDIS_URL`          | Redis for the evaluation queue; set by docker compose     |
| `GEMINI_API_KEY`     | Needed by the agent and the evaluator                     |
| `GEMINI_LLM_MODEL`, `GEMINI_STT_MODEL`, `GEMINI_TTS_MODEL` | Model names, with low-latency defaults |
| `TTS_PROVIDER`       | `kokoro` (default, free and local) or `gemini`            |
| `KOKORO_URL`         | Kokoro server address (default `http://host.docker.internal:8880`) |
| `GEMINI_EVAL_MODEL`  | Model that judges grammar, vocabulary and coherence (default `gemini-3.5-flash-lite`, which fits the free tier) |
| `GEMINI_LISTEN_MODEL` | Model that judges pronunciation from the recording (default `gemini-3.5-flash`) |
| `RECORDINGS_DIR`     | Folder for learner recordings, shared by the agent and the evaluator (default `/recordings`) |
| `AGENT_IDLE_PROCESSES` | Warm job processes the worker keeps ready (default 1)   |
| `DAILY_SESSION_LIMIT` | Sessions a user can start in 24 hours (default 3, `0` for no limit) |

## Manual voice test

You need `GEMINI_API_KEY` in `.env` (the free tier is enough), a microphone and Chrome. Start Kokoro
in its own terminal first:

```bash
./kokoro/run.sh
```

Then:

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
any overlapping member lines, the usage that was recorded, the learner's segments exactly as
speech-to-text heard them, and the evaluation once the evaluator has written it (about 10 seconds
after the end).

## Scripted learner

To check a whole session without talking yourself, run the learner bot. It signs in as
`learner-bot@example.com`, starts a TechTalk session of the given length, joins the room and answers
each member with a scripted line spoken by Kokoro in a third voice. A few lines contain deliberate
grammar mistakes, so the evaluation has something to find.

```bash
docker compose exec api python -m app.devtools.learner_bot --minutes 5
```

The bot and the voice test always use the same account, so after 3 runs in a day they are refused
by the daily session limit. For development, set `DAILY_SESSION_LIMIT=0` in `.env` and run
`docker compose up -d api` to apply it.

It prints each turn, whether the agent closed the room after its wrap-up line and the final session
status, then the report command. A 5-minute run on an M2 ended cleanly with 13 learner turns, no
overlapping member lines and a completed evaluation.

## API errors

Every error has the same shape:

```json
{ "error": { "code": "COMMUNITY_NOT_FOUND", "message": "Community not found.", "details": { "key": "..." } } }
```
