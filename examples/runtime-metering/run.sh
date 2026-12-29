#!/usr/bin/env bash
# Run in a clean, disposable environment, without any live credentials.
set -euo pipefail
: "${LAB_VENV:?}" "${API_PYTHON:?}" "${LITELLM_PLUGIN:?}"
export PATH="$LAB_VENV/bin:$PATH" NO_PROXY=127.0.0.1,localhost
export LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY=False
here=$(cd "$(dirname "$0")" && pwd)
export CONFIG_FILE_PATH="$here/config.yaml"
umask 077
tmp=$(mktemp -d /tmp/runtime-metering.XXXXXXXX)
cd "$tmp"
cleanup() {
    if [[ -n ${proxy:-} ]]; then kill "$proxy" 2>/dev/null || true; fi
    if [[ -n ${model:-} ]]; then kill "$model" 2>/dev/null || true; fi
    wait || true
    if [[ -f db/postmaster.pid ]]; then pg_ctl -D "$tmp/db" stop -m fast; fi
    rm -rf "$tmp"
}
trap cleanup EXIT
python - <<'PY'
import socket
for port in (55439, 55440, 55441):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))
PY
LAB_PASSWORD=$(python -c 'import secrets; print(secrets.token_hex(20))')
LAB_MASTER=sk-$(python -c 'import secrets; print(secrets.token_hex(20))')
export LAB_MASTER LAB_PASSWORD DATABASE_URL="postgresql://lab:$LAB_PASSWORD@127.0.0.1:55439/postgres"
initdb -D "$tmp/db" --locale=C -E UTF8 -U lab --auth-host=scram-sha-256 --auth-local=trust --pwfile=<(echo "$LAB_PASSWORD") >/dev/null
pg_ctl -D "$tmp/db" -o "-h 127.0.0.1 -k $tmp -p 55439" -l "$tmp/pg.log" start
sed '/binaryTargets/d' "$LAB_VENV"/lib/python*/site-packages/litellm/proxy/schema.prisma > schema.prisma
prisma db push --schema schema.prisma
python "$here/mock.py" >model.log 2>&1 & model=$!
python "$here/serve.py" >proxy.log 2>&1 & proxy=$!
for i in {1..60}; do
    kill -0 "$proxy" "$model"
    if curl -fs --max-time 2 http://127.0.0.1:55440/health/liveliness >/dev/null; then
        python "$here/demo.py"
        exit 0
    fi
    sleep 1
done
echo "Proxy startup timed out" >&2
exit 1
