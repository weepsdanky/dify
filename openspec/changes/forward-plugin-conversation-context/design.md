# Design: Generic Plugin Session Context Forwarding in Agent V2

## Context & Decision

Standard Dify Tool Plugins read platform-supplied session context (`user_id`, `app_id`, and `conversation_id`) provided by the Plugin Daemon outside model-controlled tool parameters. While the main API's plugin tool manager already forwards `conversation_id` and `app_id` when invoking plugin tools, the Agent V2 backend's direct plugin tool client previously forwarded only `user_id`.

To keep session-scoped plugins portable across Dify without introducing capability-specific endpoints:

1. **Reuse existing execution context fields**: Read optional `conversation_id` and `app_id` exclusively from the platform-supplied Agent V2 execution context layer.
2. **Preserve omission semantics**: Include `conversation_id` and `app_id` in the top-level plugin dispatch envelope only when non-null, avoiding empty or synthetic placeholders for headless or non-conversational runs.
3. **Maintain strict parameter isolation**: Model-supplied tool arguments remain confined to the nested tool parameters payload and never populate or override top-level caller or session identifiers.
