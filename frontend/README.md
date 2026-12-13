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

## Checks

Run these before every commit:

```bash
docker compose exec web npm run lint
docker compose exec web npm run typecheck
docker compose exec web npm run build
```
