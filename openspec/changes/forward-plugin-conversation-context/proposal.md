# Proposal: Forward Trusted Session Context to Agent V2 Plugin Tools

## Scope

- **In scope**: When the Agent V2 backend dispatches a configured plugin tool call, forward the platform-verified application and conversation identifiers from the run's execution context alongside the existing caller identifier whenever present, so standard Dify Tool Plugins receive the same trusted session metadata in Agent V2 runs as in workflow and chat tool invocations.
- **Out of scope**: Adding browser-specific endpoints or fields to Dify, forwarding internal account identifiers not part of the standard plugin session contract, or trusting model-supplied tool arguments as session identity.
- **Affected capabilities**: `agent-v2-backend-composition`.
- **Breaking changes**: None. Optional session identifiers are omitted when absent from the execution context, preserving backward compatibility with non-conversational runs and existing plugins.
