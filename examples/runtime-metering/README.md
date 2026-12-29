# Local experiment for per-member model usage

For review only. Run on a disposable machine as a non-root user with no real secrets
or application .env files. All model traffic goes to loopback. Dependency installation
and Prisma engine downloads may need network access. The runner creates a temporary
PostgreSQL cluster, generates a client inside the dedicated lab environment and
removes the cluster on exit. It needs ports 55439–55441 free.

## Reproduce

Use Bash, uv, Node.js, curl and PostgreSQL tools (initdb and pg_ctl on PATH).
Start in the checkout root. Use absolute paths for all three environments.

```bash
lab=$(mktemp -d)
export LAB_VENV="$lab/proxy" API_PYTHON="$lab/api/bin/python"
UV_PROJECT_ENVIRONMENT="$lab/api" uv sync --project api --frozen --no-default-groups \
  --group dev --group storage --group kms --group tools
uv pip install --python "$API_PYTHON" pydantic-settings==2.14.2 cachetools==6.2.6
uv venv --python 3.12 "$LAB_VENV"
uv pip install --python "$LAB_VENV/bin/python" 'litellm[proxy]==1.112.9' \
  'prisma==0.15.0' pyjwt requests 'psycopg[binary]' uvicorn
git clone --filter=blob:none --no-checkout https://github.com/langgenius/dify-official-plugins.git "$lab/providers"
git -C "$lab/providers" checkout adbc834543d696e0d2a2793a48ef624fa89dd063 -- models/litellm
export LITELLM_PLUGIN="$lab/providers/models/litellm"
uv sync --project "$LITELLM_PLUGIN" --frozen
bash examples/runtime-metering/run.sh
```

## Boundaries

1. campus.py signs and validates synthetic login tokens and emulates an app-scoped
   EndUser API. Separate browser records can resolve to one directory member.
2. dispatch.py extracts the runtime from the real Dify model converter. It supplies
   app metadata, replaces provider discovery, captures the outbound daemon frame
   and skips response normalization. plugin_call.py emulates daemon delivery and
   session creation, then runs SDK 0.10.2 and the official LiteLLM plugin 0.0.4.
3. The plugin sends a non-streaming chat request with spend metadata enabled.
   The relay checks its token, matches the body user to the metadata, queries the
   simulated application API, requires a unique directory result and chooses a
   provisioned key by member and server-controlled team. No fallback key exists.
4. demo.py provisions real proxy teams, members, budgets and keys. serve.py lets
   Prisma 0.15 start its own engine. Authentication and accounting run in LiteLLM.
   mock.py responds with ten tokens at a synthetic USD 0.001 per token.
   The test waits for asynchronous PostgreSQL membership writes between checkpoints.

| Request | Expected proxy or relay status | Member spend in USD |
| --- | --- | --- |
| A, personal app | 200 | A common 0.01 |
| A, shared tutor app | 200 | A common 0.02 |
| A, shared tutor again | 422 | A common 0.02 |
| B, shared tutor | 200 | B common 0.01 |
| A, library | 200 | A department 0.01 |
| Nonmember, unmapped login or mismatched application | 403 | unchanged |

The teacher stays at zero. A's common limit is 0.015. The crossing request succeeds.
This demonstrates subsequent denial after accounting, without a hard spending ceiling.

This harness does not exercise a live IdP, UI, worker, Go daemon or every app runner.
A shared relay token and matching fields cannot authenticate a human. Production
requires trusted, non-overridable caller context, restricted provider configuration,
verified identity provenance, revocation and secret rotation. Never trust an API
caller's chosen user string. Review caller ID disclosure to other providers as well.
