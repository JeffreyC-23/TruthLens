#!/bin/bash
cd "$(dirname "$0")"
chmod +x setup_macos.sh TruthLens.command launch_truthlens.py 2>/dev/null || true

# Help macOS users who hit Gatekeeper on first open.
xattr -dr com.apple.quarantine . 2>/dev/null || true

if [ ! -f .truthlens_setup_done ] || [ ! -d backend/venv ]; then
  exec ./setup_macos.sh
fi

exec ./TruthLens.command
