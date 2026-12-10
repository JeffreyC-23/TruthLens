#!/usr/bin/env bash
cd "$(dirname "$0")"
chmod +x setup_linux.sh launch_truthlens.py 2>/dev/null || true

if [ "${1:-}" = "--launch-only" ]; then
  if [ ! -d backend/venv ]; then
    echo "Setup has not finished yet. Run RUN_FIRST.sh without arguments first."
    exit 1
  fi
  # shellcheck disable=SC1091
  source backend/venv/bin/activate
  export DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
  export TRUTHLENS_FRONTEND_DIST="$(pwd)/frontend-dist"
  exec python launch_truthlens.py
fi

if [ ! -f .truthlens_setup_done ] || [ ! -d backend/venv ]; then
  exec ./setup_linux.sh
fi

exec bash "$0" --launch-only
