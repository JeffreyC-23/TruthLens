#!/usr/bin/env bash
# First-time setup for TruthLens on macOS (non-technical friendly).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "========================================"
echo " TruthLens setup (macOS)"
echo "========================================"
echo

if ! command -v brew >/dev/null 2>&1; then
  echo "Installing Homebrew (Apple's usual Mac package helper)..."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  if [ -x /opt/homebrew/bin/brew ]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [ -x /usr/local/bin/brew ]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
fi

if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi

echo "Installing Python, ffmpeg, and yt-dlp if needed..."
brew update >/dev/null || true
brew install python@3.12 ffmpeg yt-dlp || brew upgrade python@3.12 ffmpeg yt-dlp || true

PYTHON_BIN=""
for candidate in python3.12 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v "$candidate")"
    break
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "Could not find Python 3. Open the setup again after installing Python from python.org."
  exit 1
fi

echo "Using: $PYTHON_BIN"
"$PYTHON_BIN" -m venv "$ROOT/backend/venv"
# shellcheck disable=SC1091
source "$ROOT/backend/venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$ROOT/backend/requirements.txt"
python "$ROOT/ensure_env.py"
export DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
export TRUTHLENS_FRONTEND_DIST="$ROOT/frontend-dist"
(cd "$ROOT/backend" && python manage.py migrate)

touch "$ROOT/.truthlens_setup_done"
echo
echo "Setup finished. Opening TruthLens..."
exec "$ROOT/TruthLens.command"
