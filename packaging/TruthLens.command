#!/bin/bash
cd "$(dirname "$0")"

if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi

if [ ! -d backend/venv ]; then
  echo "Setup has not finished yet. Double-click RUN_FIRST.command first."
  read -r _
  exit 1
fi

# shellcheck disable=SC1091
source backend/venv/bin/activate
export DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
export TRUTHLENS_FRONTEND_DIST="$(pwd)/frontend-dist"
python launch_truthlens.py
