# RuntimeState Specification

Version: 1.0
Status: Approved
Sprint: Sprint-01 Runtime Foundation

## Purpose
RuntimeState represents the lifecycle state of an AgentForge task.
Every task must always exist in exactly one state.
The state machine controls transitions between states.

## Design Goals
- Provide deterministic execution flow
- Support observability
- Support future approval workflows
- Support future tool execution workflows
- Support future multi-agent orchestration

## State Lifecycle
```
CREATED
↓
PLANNING
↓
RUNNING
↓
COMPLETED
or
FAILED
or
CANCELLED
```

## RuntimeState Enumeration
```python
class RuntimeState(str, Enum):
    CREATED = "created"
    PLANNING = "planning"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

## State Definitions
- **CREATED**: Task exists but execution has not started
- **PLANNING**: Runtime is preparing execution strategy (Future: Planner Agent, Task Decomposition)
- **RUNNING**: Task execution is active (Provider calls may occur, Tool execution may occur)
- **COMPLETED**: Task finished successfully (No further transitions allowed)
- **FAILED**: Task encountered unrecoverable error (No further transitions allowed)
- **CANCELLED**: Task terminated by user or system (No further transitions allowed)

## Reserved Future States
Not implemented in Sprint-01:
- WAITING_FOR_PROVIDER
- WAITING_FOR_TOOL
- WAITING_FOR_APPROVAL
- WAITING_FOR_HUMAN
- WAITING_FOR_MCP
- WAITING_FOR_AGENT

## Allowed Transitions
- CREATED → PLANNING
- PLANNING → RUNNING
- RUNNING → COMPLETED
- RUNNING → FAILED
- RUNNING → CANCELLED

## Invalid Examples
- COMPLETED → RUNNING
- FAILED → RUNNING
- CANCELLED → RUNNING

## Terminal States
COMPLETED, FAILED, CANCELLED
Terminal states cannot transition.

## Observability Requirements
Track:
- Current State
- State Changes
- Transition Count
- State Duration

Metrics:
- Task Completion Rate
- Task Failure Rate
- Task Cancellation Rate
- Average Runtime

## Future Compatibility
Supports:
- Approval Manager
- Tool Execution
- MCP
- Multi-Agent
- Knowledge Graph Tasks
- AgentOps
without modification.

## Example
```
Task Created
State: CREATED
↓
Runtime Starts
State: PLANNING
↓
Provider Call
State: RUNNING
↓
Result Returned
State: COMPLETED
```

## Acceptance Criteria
- RuntimeState enum implemented
- Unit tests passing
- Terminal state validation passing
- Transition rules documented
- Integrated with TaskStateMachine

## Definition of Done
RuntimeState approved and ready for integration.