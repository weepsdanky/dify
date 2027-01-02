# Tasks

- [x] Forward optional `conversation_id` and `app_id` from the Agent V2 execution context layer to plugin tool dispatch without allowing model parameter overrides.
- [x] Verify conversational forwarding, non-override isolation, and absent-field omission with `uv --directory dify-agent run --no-sync --project . pytest tests/local/dify_agent/layers/dify_plugin/ tests/local/dify_agent/layers/execution_context/`.
- [x] Verify end-to-end session isolation and reuse with a packaged standard Dify Tool Plugin (`browser_control-0.1.0.difypkg`) in a published Native New Agent Web App (`node tests/isolation.mjs` and `node tests/web.mjs`).
