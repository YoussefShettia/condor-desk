#!/usr/bin/env bash
# Run the bot.
#
#   bash deploy/server.sh          one pass (suitable for cron)
#   bash deploy/server.sh --loop   stay running and check the market every CHECK_SECONDS
#
# Condor Desk is NOT started here: it is a localhost tool for the owner's machine, not a server component.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  echo "No .env found. Run deploy/setup.sh first." >&2
  exit 1
fi

exec .venv/bin/python bot.py "$@"
