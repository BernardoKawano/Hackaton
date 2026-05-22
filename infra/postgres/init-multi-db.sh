#!/usr/bin/env bash
# Cria 3 bancos logicos, um por servico, conforme principio "BD por servico".
set -euo pipefail

create_db() {
  local db="$1"
  echo "Creating database: ${db}"
  psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER}" <<-EOSQL
    SELECT 'CREATE DATABASE ${db}'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${db}')\gexec
EOSQL
}

create_db "${UPLOADS_DB:-uploads_db}"
create_db "${PROCESSING_DB:-processing_db}"
create_db "${REPORTS_DB:-reports_db}"

echo "All databases ready."
