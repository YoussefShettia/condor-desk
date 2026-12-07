#!/usr/bin/env bash
# One-time setup for the bot on a fresh Debian/Ubuntu VM.
#
#   bash deploy/setup.sh
#
# Installs Python, creates the virtual environment, installs requirements and creates .env from a prompt.
# Never commit .env: it holds the Alpaca keys.
set -euo pipefail

sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip

cd "$(dirname "$0")/.."

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "Creating .env. Paste your PAPER keys (they are not echoed to any log)."
  read -rp "ALPACA_API_KEY: " key
  read -rsp "ALPACA_SECRET_KEY: " secret; echo
  printf 'ALPACA_API_KEY=%s\nALPACA_SECRET_KEY=%s\nALPACA_PAPER=true\n' "$key" "$secret" > .env
  chmod 600 .env
  echo "Wrote .env (mode 600)."
fi

mkdir -p journal
echo "Done. Start the bot with: bash deploy/server.sh"
