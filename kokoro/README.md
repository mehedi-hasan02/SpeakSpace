# SpeakSpace Kokoro

A small local text-to-speech server for development on Apple Silicon Macs. It runs the
open-source **Kokoro-82M** voice model on the Mac's GPU through Apple's MLX, so member voices are
free, have no daily limit and never leave the machine.

It runs directly on macOS, not in Docker, because Docker on a Mac cannot use the GPU. The `agent`
container reaches it at `http://host.docker.internal:8880`. The server listens on `127.0.0.1` only.

## Running

You need [uv](https://docs.astral.sh/uv/). From the repository root:

```bash
./kokoro/run.sh
```

The first start downloads Python 3.12, the packages (about 1.3 GB) and the model (about 340 MB)
into `kokoro/.venv` and `kokoro/.cache`, so nothing lands in your home folder. Later starts take a
few seconds. Leave it running while you use voice sessions; stop it with Ctrl+C.

Check it with:

```bash
curl http://127.0.0.1:8880/health
```

## API

`POST /v1/audio/speech` takes the same request as the Kokoro-FastAPI Docker image, so the backend
can use either one:

```json
{ "model": "kokoro", "input": "Hi Rahim. What do you build?", "voice": "am_michael", "response_format": "pcm", "speed": 1.0 }
```

It answers with raw 16-bit mono PCM at 24 kHz and streams one sentence at a time, so the first
sentence plays while the rest is made. Only the 28 English Kokoro voices are accepted (`af_`, `am_`
for American and `bf_`, `bm_` for British, female and male).

Measured on an M2 (16 GB), calling from the `agent` container: about 0.2 seconds until a typical
line starts, and audio is made 11 to 13 times faster than it plays.

## On Linux

There is no Apple GPU there. Run the CPU image of Kokoro-FastAPI instead and point `KOKORO_URL` at
it; it takes the same request. On an M2 CPU it was about 4 times slower than this server.

```bash
docker run -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
```

## Checks

```bash
cd kokoro
uv run ruff format . && uv run ruff check . && uv run mypy server.py tests && uv run pytest -q
```
