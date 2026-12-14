# SpeakSpace Web

The learner-facing web app for **SpeakSpace**: Next.js 16 (App Router), TypeScript, Tailwind CSS 4,
shadcn/ui and Motion for animation. All application code lives in `src/`.

## Architecture

- **Server Components load data.** Pages call the backend on the server with the learner's token,
  inside `<Suspense>` boundaries (Cache Components is on), so the page shell shows at once and the
  data streams in.
- **Server Actions change data.** Login, register, logout, starting and ending a session, and every
  community and member change are Server Actions next to their routes (`actions.ts`). Forms use
  `useActionState`, are checked with the same zod schemas on the server, and keep what the learner
  typed when something is wrong.
- **Client Components only where the browser is needed:** the voice room, forms, dialogs and the
  progress chart.
- **The token never reaches browser JavaScript.** It lives in an httpOnly cookie that only the
  server reads (`src/lib/api/server.ts`, marked `server-only`). The backend needs no CORS settings.
  If the backend says the token is no longer valid, `/session-expired` clears the cookie and sends
  the learner to `/login`.
- `src/proxy.ts` sends visitors without the cookie to `/login`, and logged-in visitors away from the
  login pages. The backend still checks the token on every call.

```
src/
├── app/
│   ├── (auth)/              login, register and their Server Actions
│   ├── (app)/               logged-in pages with the header
│   │   ├── dashboard/
│   │   ├── communities/     list, new, [id] editor, and their Server Actions
│   │   ├── sessions/        [id] voice room, [id]/report, and their Server Actions
│   │   └── progress/
│   ├── session-expired/     route handler that clears an expired login
│   └── not-found.tsx
├── components/
│   ├── ui/                  shadcn/ui components
│   ├── motion/              shared Motion helpers: FadeIn, Stagger, HoverLift, MotionButton
│   └── app, auth, forms, dashboard, communities, voice, report, progress
├── lib/
│   ├── api/                 backend client (server only), types and error parsing
│   ├── validation/          zod schemas shared by forms and Server Actions
│   └── voice-room.ts, report.ts, progress.ts, format.ts   pure helpers with unit tests
├── e2e/                     Playwright end-to-end test
└── proxy.ts
```

## Look and motion

- **Colours** live as theme variables in `src/app/globals.css`. Arctic Blue (`#1b6fa3`) is the
  primary colour and Cloud White (`#f6f9fc`) the page background; `arctic-50` to `arctic-900` are
  also Tailwind colours. Text and button colours meet a contrast of at least 4.5:1.
- **Animation** uses Motion (`motion/react`) only, through the helpers in `components/motion/`, so
  timings stay the same everywhere. `MotionProvider` in the root layout turns movement off for
  anyone whose device asks for reduced motion.

## Pages

| Path                     | What it does                                                          |
| ------------------------ | --------------------------------------------------------------------- |
| `/login`, `/register`    | Log in, or create an account and log in                               |
| `/dashboard`             | Start a session, see your numbers and past sessions with report status, and how many sessions are left today |
| `/communities`           | Your communities                                                      |
| `/communities/new`       | Start from a template (TechTalk, Book Club, Coffee Chat) or build your own |
| `/communities/[id]`      | Edit the community, add, edit or remove its 2–3 AI members, delete it |
| `/sessions/[id]`         | The voice room                                                        |
| `/sessions/[id]/report`  | Scores, corrections from your own words, fluency numbers, transcript; **Try again** if the report could not be written |
| `/progress`              | Score chart per skill, trends and recent reports                      |

## The voice room

`Join and unmute` asks the backend for a short-lived LiveKit token and connects with
`@livekit/components-react`. The page then:

- plays the members' voices and publishes the learner's microphone;
- highlights whoever is speaking, from the agent's `active_speaker_id` attribute;
- shows a live transcript. One agent speaks for every member, so each line is labelled with the
  member who was speaking when it started (`src/lib/voice-room.ts`);
- shows the time spent and left, a mute button and **End session**;
- moves to the report when the agent sets `session_finished` after its goodbye, or after
  **End session**. In both cases the browser leaves the room before the backend deletes it, so
  LiveKit logs no data channel errors.

The report page refreshes itself until the evaluation is ready (usually under a minute).

## Running

The app runs as the `web` service of the root docker compose setup. For voice sessions, start
Kokoro first (`./kokoro/run.sh`, see `kokoro/README.md`).

```bash
docker compose up -d --build
```

Open http://localhost:3000. In development the whole `frontend` folder is mounted into the
container and pages reload on save; `node_modules` and `.next` stay in their own Docker volumes.
After changing `package.json`, rebuild the image and renew those volumes:
`docker compose up -d --build -V web`.

## Checks

Run these before every commit:

```bash
docker compose exec web npm run lint
docker compose exec web npm run typecheck
docker compose exec web npm test
docker compose exec web npm run build
```

`npm test` runs the Vitest unit tests (`src/**/*.test.ts`).

### End-to-end test

`src/e2e/full-journey.spec.ts` walks a new learner through register → TechTalk from a template →
a real voice session → report → progress → dashboard. It runs on your Mac (not in Docker) with your
installed Chrome, so no browser is downloaded.

It needs the whole stack, Kokoro and a working `GEMINI_API_KEY`, and takes about 2–3 minutes:

```bash
./kokoro/run.sh
cd frontend && npx playwright test
```

Before the test starts, Kokoro speaks four learner lines into `test-results/e2e-learner.wav`, a few
of them with grammar mistakes. The test then replaces the browser's `getUserMedia` with a stream that
plays that file. This avoids the real microphone and macOS permission prompts, while the agent hears
it exactly like a microphone. Settings: `E2E_BASE_URL`, `E2E_API_URL`, `E2E_KOKORO_URL`.
