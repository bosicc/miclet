#!/bin/bash
set -e

PLIST_SRC="$(cd "$(dirname "$0")" && pwd)/com.miclet.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.miclet.plist"
ENV_FILE="$(cd "$(dirname "$0")" && pwd)/.env"

# Read OPENAI_API_KEY from .env
if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: .env file not found at $ENV_FILE"
  exit 1
fi
API_KEY=$(grep -E '^OPENAI_API_KEY=' "$ENV_FILE" | cut -d= -f2-)
if [ -z "$API_KEY" ]; then
  echo "ERROR: OPENAI_API_KEY not found in .env"
  exit 1
fi

# Inject API key into plist
sed "s|PLACEHOLDER|$API_KEY|g" "$PLIST_SRC" > "$PLIST_DST"

# Unload if already running
launchctl unload "$PLIST_DST" 2>/dev/null || true

# Load
launchctl load "$PLIST_DST"

echo "✓ Miclet installed and started"
echo "  Logs: tail -f /tmp/miclet.log"
echo "  Stop: launchctl unload $PLIST_DST"
