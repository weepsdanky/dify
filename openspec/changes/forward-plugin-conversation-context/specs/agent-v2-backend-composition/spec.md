## ADDED Requirements

### Requirement: Forward Execution Context Session Identifiers to Plugin Tools

When dispatching a configured plugin tool call, the Agent V2 backend SHALL supply the execution context's verified user, application, and conversation identifiers as platform session metadata whenever present, and SHALL omit optional application or conversation identifiers when absent from the execution context. Model-supplied tool arguments SHALL NOT populate or override platform session identifiers.

#### Scenario: Conversational run supplies verified application and conversation identifiers to a plugin tool

- **GIVEN** an Agent V2 run has verified user, application, and conversation identifiers in its execution context
- **WHEN** the model invokes a configured plugin tool
- **THEN** the plugin tool receives the execution context's user, application, and conversation identifiers as platform session metadata, independent of the model-supplied tool arguments

#### Scenario: Non-conversational run omits absent session identifiers

- **GIVEN** an Agent V2 run has a verified user identifier in its execution context without a conversation or application identifier
- **WHEN** the model invokes a configured plugin tool
- **THEN** the dispatch supplies the verified user identifier and omits the absent optional session identifiers rather than substituting empty or model-provided values
