from enum import Enum
from shared.schemas.runtime_state import RuntimeState


class InvalidStateTransitionError(Exception):
    """Exception raised for invalid state transitions."""

    def __init__(self, current_state: RuntimeState, target_state: RuntimeState):
        self.current_state = current_state
        self.target_state = target_state
        super().__init__(
            f"Invalid state transition from {current_state.value} to {target_state.value}"
        )


class RuntimeStateError(Exception):
    """Exception raised for issues related to RuntimeState operations."""

    pass


class TaskStateMachine:
    def __init__(self, initial_state: RuntimeState):
        if not isinstance(initial_state, RuntimeState):
            raise RuntimeStateError("Initial state must be a valid RuntimeState.")
        self._current_state = initial_state

    def current_state(self) -> RuntimeState:
        return self._current_state

    def can_transition(self, target_state: RuntimeState) -> bool:
        if not isinstance(target_state, RuntimeState):
            return False
        if self.is_terminal():
            return False  # Terminal states cannot transition

        allowed_transitions = {
            RuntimeState.CREATED: [RuntimeState.PLANNING],
            RuntimeState.PLANNING: [RuntimeState.RUNNING],
            RuntimeState.RUNNING: [
                RuntimeState.COMPLETED,
                RuntimeState.FAILED,
                RuntimeState.CANCELLED,
            ],
            RuntimeState.COMPLETED: [],
            RuntimeState.FAILED: [],
            RuntimeState.CANCELLED: [],
        }
        return target_state in allowed_transitions.get(self._current_state, [])

    def transition(self, target_state: RuntimeState) -> RuntimeState:
        if not self.can_transition(target_state):
            raise InvalidStateTransitionError(self._current_state, target_state)
        self._current_state = target_state
        return self._current_state

    def is_terminal(self) -> bool:
        return self._current_state in [
            RuntimeState.COMPLETED,
            RuntimeState.FAILED,
            RuntimeState.CANCELLED,
        ]
