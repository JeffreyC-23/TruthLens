#!/usr/bin/env bash
# Build frontend-dist and assemble four TruthLens release zips.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="${REPO_ROOT}/dist/release-stage"
OUT="${REPO_ROOT}/dist/release"
FRONTEND="${REPO_ROOT}/frontend"
BACKEND="${REPO_ROOT}/backend"
PACKAGING="${REPO_ROOT}/packaging"

rm -rf "$STAGE" "$OUT"
mkdir -p "$STAGE/app" "$OUT"

echo "Building frontend..."
cd "$FRONTEND"
npm ci
VITE_API_URL=/api npm run build

echo "Copying app files..."
APP="$STAGE/app"
mkdir -p "$APP/backend" "$APP/frontend-dist"

# Backend allowlist (no venv, no .env, no sqlite, no caches).
rsync -a \
  --exclude 'venv' \
  --exclude '.venv' \
  --exclude '.env' \
  --exclude '.env.*' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '.pytest_cache' \
  --exclude '.coverage' \
  --exclude 'htmlcov' \
  --exclude 'db.sqlite3' \
  --exclude 'loadtest.sqlite3' \
  --exclude '.DS_Store' \
  "$BACKEND/" "$APP/backend/"

rsync -a "$FRONTEND/dist/" "$APP/frontend-dist/"

cp "$BACKEND/requirements.txt" "$APP/backend/requirements.txt"
cp "$BACKEND/.env.example" "$APP/.env.example"
cp "$PACKAGING/START_HERE.txt" "$APP/START_HERE.txt"
cp "$PACKAGING/launch_truthlens.py" "$APP/launch_truthlens.py"
cp "$PACKAGING/ensure_env.py" "$APP/ensure_env.py"
cp "$PACKAGING/setup_macos.sh" "$APP/setup_macos.sh"
cp "$PACKAGING/setup_linux.sh" "$APP/setup_linux.sh"
cp "$PACKAGING/setup_windows.bat" "$APP/setup_windows.bat"
cp "$PACKAGING/RUN_FIRST.command" "$APP/RUN_FIRST.command"
cp "$PACKAGING/TruthLens.command" "$APP/TruthLens.command"
cp "$PACKAGING/RUN_FIRST.sh" "$APP/RUN_FIRST.sh"
cp "$PACKAGING/RUN_FIRST.bat" "$APP/RUN_FIRST.bat"
cp "$PACKAGING/TruthLens.bat" "$APP/TruthLens.bat"

chmod +x \
  "$APP/setup_macos.sh" \
  "$APP/setup_linux.sh" \
  "$APP/RUN_FIRST.command" \
  "$APP/TruthLens.command" \
  "$APP/RUN_FIRST.sh" \
  "$APP/launch_truthlens.py" \
  "$APP/ensure_env.py"

make_zip() {
  local name="$1"
  local tmp="$STAGE/$name"
  rm -rf "$tmp"
  mkdir -p "$tmp"
  rsync -a "$APP/" "$tmp/TruthLens/"
  (cd "$tmp" && zip -r "$OUT/${name}.zip" TruthLens)
  echo "Wrote $OUT/${name}.zip"
}

make_zip "TruthLens-macos-arm64"
make_zip "TruthLens-macos-intel"
make_zip "TruthLens-linux"
make_zip "TruthLens-windows"

echo "All zips ready in $OUT"
ls -lh "$OUT"
