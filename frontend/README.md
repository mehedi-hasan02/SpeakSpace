# SpeakSpace Web

The learner-facing web app for **SpeakSpace**, built with Next.js (App Router), TypeScript and
Tailwind CSS.

## Running

The app runs as the `web` service of the root docker compose setup:

```bash
docker compose up -d --build
```

Open http://localhost:3000. In development the `src` folder is mounted into the container and the
page reloads when a file changes.

The browser talks only to this app. Route handlers under `src/app/api/` call the backend at
`API_URL` (set by docker compose to `http://api:8000/api/v1`), so the backend needs no CORS
settings and the access token never reaches browser JavaScript.

## Pages

| Path              | What it does                                                        |
| ----------------- | ------------------------------------------------------------------- |
| `/login`          | Log in                                                              |
| `/register`       | Create an account, then log in                                      |
| `/dashboard`      | Start a session (creates TechTalk first if you have no community) and list past sessions with their report status |
| `/sessions/[id]`  | One session: its status, an End button while open, and the report once it is ready |

`src/proxy.ts` sends visitors without the login cookie to `/login`, and logged-in visitors away
from the login pages. The backend still checks the token on every call.

## Checks

Run these before every commit:

```bash
docker compose exec web npm run lint
docker compose exec web npm run typecheck
docker compose exec web npm run build
```
