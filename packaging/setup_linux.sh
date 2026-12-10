#!/usr/bin/env bash
# First-time setup for TruthLens on Linux.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "========================================"
echo " TruthLens setup (Linux)"
echo "========================================"
echo

install_pkgs() {
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y python3 python3-venv python3-pip ffmpeg
    if ! command -v yt-dlp >/dev/null 2>&1; then
      sudo apt-get install -y yt-dlp || python3 -m pip install --user yt-dlp
    fi
  elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y python3 python3-pip ffmpeg
    python3 -m pip install --user yt-dlp || true
  else
    echo "Install python3, ffmpeg, and yt-dlp with your package manager, then re-run setup."
    exit 1
  fi
}

if ! command -v python3 >/dev/null 2>&1 || ! command -v ffmpeg >/dev/null 2>&1; then
  install_pkgs
fi

PYTHON_BIN="$(command -v python3)"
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
exec bash "$ROOT/RUN_FIRST.sh" --launch-only
