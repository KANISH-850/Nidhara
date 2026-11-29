#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8080}"
sed -i "s/__PORT__/${PORT}/g" /etc/nginx/conf.d/default.conf

DATA_DIR="/data"
PG_DATA="${DATA_DIR}/pgdata"
UPLOAD_DIR="${DATA_DIR}/uploads"

mkdir -p "${PG_DATA}" "${UPLOAD_DIR}"
chown -R postgres:postgres "${PG_DATA}"

# Initialize PostgreSQL cluster on first run
if [ ! -s "${PG_DATA}/PG_VERSION" ]; then
    su - postgres -c "/usr/lib/postgresql/*/bin/initdb --encoding=UTF8 --locale=C.UTF-8 -D ${PG_DATA}"
    echo "host all all 127.0.0.1/32 trust" >> "${PG_DATA}/pg_hba.conf"
    echo "local all all trust" >> "${PG_DATA}/pg_hba.conf"
fi

# Start PostgreSQL
su - postgres -c "/usr/lib/postgresql/*/bin/pg_ctl -D ${PG_DATA} -l ${PG_DATA}/postgres.log -o '-k /var/run/postgresql' start"

# Create user & database if not exists
su - postgres -c "psql -tc \"SELECT 1 FROM pg_roles WHERE rolname='nidhara'\" | grep -q 1 || psql -c \"CREATE USER nidhara WITH PASSWORD 'nidhara_local_pw';\""
su - postgres -c "psql -tc \"SELECT 1 FROM pg_database WHERE datname='nidhara'\" | grep -q 1 || psql -c \"CREATE DATABASE nidhara OWNER nidhara;\""

export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://nidhara:nidhara_local_pw@127.0.0.1:5432/nidhara}"
export UPLOAD_DIR="${UPLOAD_DIR}"
export SECRET_KEY="${SECRET_KEY:-$(head -c 32 /dev/urandom | base64)}"

# Start FastAPI backend in background
cd /app/backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Start Nginx in foreground
nginx -g "daemon off;" &
NGINX_PID=$!

trap "kill ${BACKEND_PID} ${NGINX_PID} 2>/dev/null || true; su - postgres -c '/usr/lib/postgresql/*/bin/pg_ctl -D ${PG_DATA} stop' || true" SIGTERM SIGINT

wait -n ${BACKEND_PID} ${NGINX_PID}
