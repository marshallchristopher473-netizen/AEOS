#!/usr/bin/env bash
# Start a throwaway local Supabase stack, run attack.py against it, remove it.
# Needs Docker and a Python with backend/requirements.txt installed (set PYTHON).
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
backend=$(cd "$here/../../backend" && pwd)
python=${PYTHON:-python3}
export AEOS_TT_STATE=${AEOS_TT_STATE:-$(mktemp -d)}
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
net=aeos-tt-net
containers=(aeos-tt-gw aeos-tt-rest aeos-tt-auth aeos-tt-db)
api_pid=

cleanup() {
  [ -z "$api_pid" ] || kill "$api_pid" 2>/dev/null || true
  docker rm -f "${containers[@]}" >/dev/null 2>&1 || true
  docker network rm "$net" >/dev/null 2>&1 || true
  rm -rf "$AEOS_TT_STATE/local.env" "$AEOS_TT_STATE/backend"
}
trap cleanup EXIT

# wait_for <seconds> <command...>: retry until it succeeds, or fail the run.
wait_for() {
  local limit=$1; shift
  for _ in $(seq "$limit"); do "$@" >/dev/null 2>&1 && return 0; sleep 1; done
  echo "timed out waiting for: $*" >&2; return 1
}
psql_as() {
  docker exec -i -e PGPASSWORD="$PGPW" aeos-tt-db \
    psql -X -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -U "$1" -d postgres "${@:2}"
}
# The image restarts PostgreSQL once after its own setup; wait for the final start.
db_ready() {
  docker logs aeos-tt-db 2>&1 | grep -q "PostgreSQL init process complete" && psql_as postgres -c "select 1"
}

docker rm -f "${containers[@]}" >/dev/null 2>&1 || true
"$python" "$here/genkeys.py"
# shellcheck disable=SC1091
. "$AEOS_TT_STATE/local.env"
docker network inspect "$net" >/dev/null 2>&1 || docker network create "$net" >/dev/null

docker run -d --name aeos-tt-db --network "$net" -e POSTGRES_PASSWORD="$PGPW" \
  supabase/postgres:17.12.0.012 >/dev/null
wait_for 60 db_ready
psql_as supabase_admin -c "alter user authenticator password '$PGPW'; alter user supabase_auth_admin password '$PGPW';"

docker run -d --name aeos-tt-auth --network "$net" \
  -e GOTRUE_API_HOST=0.0.0.0 -e GOTRUE_API_PORT=9999 \
  -e API_EXTERNAL_URL=http://127.0.0.1:8000/auth/v1 -e GOTRUE_SITE_URL=http://localhost:3000 \
  -e GOTRUE_DB_DRIVER=postgres \
  -e GOTRUE_DB_DATABASE_URL="postgres://supabase_auth_admin:$PGPW@aeos-tt-db:5432/postgres" \
  -e GOTRUE_JWT_SECRET="$LEGACY" -e GOTRUE_JWT_KEYS="$JWK_PRIV" -e GOTRUE_JWT_EXP=3600 \
  -e GOTRUE_JWT_AUD=authenticated -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated \
  -e GOTRUE_JWT_ADMIN_ROLES=service_role -e GOTRUE_JWT_ISSUER=http://127.0.0.1:8000/auth/v1 \
  -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true -e GOTRUE_MAILER_AUTOCONFIRM=true \
  supabase/gotrue:v2.200.0 >/dev/null

for migration in "$backend"/supabase/migrations/*.sql; do
  psql_as postgres <"$migration" >/dev/null
done
echo "schema fingerprint:"
psql_as postgres -At <"$here/schema_fingerprint.sql"

docker run -d --name aeos-tt-rest --network "$net" \
  -e PGRST_DB_URI="postgres://authenticator:$PGPW@aeos-tt-db:5432/postgres" \
  -e PGRST_DB_SCHEMAS=public -e PGRST_DB_ANON_ROLE=anon -e PGRST_JWT_SECRET="$JWKS" \
  postgrest/postgrest:v14.18 >/dev/null
docker run -d --name aeos-tt-gw --network "$net" -p 127.0.0.1:8000:8000 \
  -v "$here/nginx.conf:/etc/nginx/nginx.conf:ro" nginx:alpine >/dev/null
wait_for 30 curl -fsS http://127.0.0.1:8000/auth/v1/health
wait_for 30 curl -fsS "http://127.0.0.1:8000/rest/v1/students?select=id"

# backend/app/core/config.py loads backend/.env over its environment, and that file may hold
# a real project's keys. Run a copy without it, and pass nothing from this shell.
mkdir -p "$AEOS_TT_STATE/backend"
cp -R "$backend/app" "$AEOS_TT_STATE/backend/"
(cd "$AEOS_TT_STATE/backend" && exec env -i PATH="$PATH" NO_PROXY="$NO_PROXY" no_proxy="$no_proxy" \
  APP_ENV=staging DEBUG=false PYTHONDONTWRITEBYTECODE=1 \
  SUPABASE_URL=http://127.0.0.1:8000 SUPABASE_ANON_KEY="$ANON" SUPABASE_SERVICE_ROLE_KEY="$SERVICE" \
  SUPABASE_JWKS_URL=http://127.0.0.1:8000/auth/v1/.well-known/jwks.json \
  SUPABASE_JWT_ISSUER=http://127.0.0.1:8000/auth/v1 SUPABASE_JWT_AUDIENCE=authenticated \
  "$python" -m uvicorn app.main:app --host 127.0.0.1 --port 8001) >"$AEOS_TT_STATE/backend.log" 2>&1 &
api_pid=$!
wait_for 30 curl -fsS http://127.0.0.1:8001/health

"$python" "$here/attack.py"
echo "per-check results: $AEOS_TT_STATE/attack-results.json"
