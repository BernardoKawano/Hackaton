#!/usr/bin/env bash
# Roda todos os testes (Python + Frontend) sequencialmente.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Backend (Python) ==="
if [ ! -d "$ROOT/.venv" ]; then
  echo "Criando venv em $ROOT/.venv..."
  python3 -m venv "$ROOT/.venv"
  # shellcheck disable=SC1091
  . "$ROOT/.venv/bin/activate"
  pip install --upgrade pip
  pip install "$ROOT/shared"
  pip install -e "$ROOT/services/upload-orchestration[dev]"
  pip install -e "$ROOT/services/processing[dev]"
  pip install -e "$ROOT/services/reports[dev]"
  pip install -e "$ROOT/services/api-gateway[dev]"
else
  # shellcheck disable=SC1091
  . "$ROOT/.venv/bin/activate"
fi

for s in upload-orchestration processing reports api-gateway; do
  echo "--- $s ---"
  (cd "$ROOT/services/$s" && python -m pytest -q)
done

echo "=== Frontend (Vitest) ==="
(cd "$ROOT/frontend" && npm run test)

echo "Tudo verde."
