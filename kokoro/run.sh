#!/bin/sh
set -eu
cd "$(dirname "$0")"
export HF_HOME="$PWD/.cache/huggingface"
export UV_CACHE_DIR="$PWD/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$PWD/.cache/python"
exec uv run --frozen uvicorn server:app --host 127.0.0.1 --port "${KOKORO_PORT:-8880}"
