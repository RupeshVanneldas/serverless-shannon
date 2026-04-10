#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/.."

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .

if [[ ! -f .env && -f .env.example ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo
echo "Local bootstrap complete."
echo "Next:"
echo "  1. Edit .env"
echo "  2. source .venv/bin/activate"
echo "  3. set -a && source .env && set +a"
echo "  4. make print-job-script"
