"""CompletionManager Implementation for Sprint-01 Runtime Foundation"""

import logging
import time
from datetime import datetime
from typing import Optional

from shared.schemas.task_models import Task
from shared.schemas.runtime_state import RuntimeState
from shared.schemas.provider_models import ProviderResponse
from shared.schemas.task_state_machine import (
    TaskStateMachine,
    InvalidStateTransitionError,
)

logger = logging.getLogger(__name__)


class CompletionManager:
    """Manages task completion and failure."""

    def __init__(self, task: Task):
        self._task = task
        self._state_machine = TaskStateMachine(task.status)

    def validate(self, response: ProviderResponse) -> bool:
        """Determine whether response satisfies completion requirements."""
        # Sprint-01 Rule: Any successful ProviderResponse is considered complete.
        return True

    def complete(self, response: ProviderResponse) -> Task:
        """Finalize successful task."""
        if self._task.status != RuntimeState.RUNNING:
            raise InvalidStateTransitionError(self._task.status, RuntimeState.COMPLETED)

        if not self.validate(response):
            raise ValueError("Provider response does not meet completion criteria")

        self._task.result = response.content
        self._task.status = RuntimeState.COMPLETED
        self._task.completed_at = datetime.utcnow()
        self._task.updated_at = datetime.utcnow()

        # Update state machine
        self._state_machine.transition(RuntimeState.COMPLETED)

        logger.info(
            f"Task {self._task.task_id} completed successfully. "
            f"Result: {self._task.result}"
        )

        # TODO: Emit TaskCompletedEvent
        # self._event_bus.emit(TaskCompletedEvent(task_id=self._task.task_id))

        return self._task

    def fail(self, error: str) -> Task:
        """Finalize failed task."""
        if self._task.status != RuntimeState.RUNNING:
            raise InvalidStateTransitionError(self._task.status, RuntimeState.FAILED)

        self._task.error = error
        self._task.status = RuntimeState.FAILED
        self._task.completed_at = datetime.utcnow()
        self._task.updated_at = datetime.utcnow()

        # Update state machine
        self._state_machine.transition(RuntimeState.FAILED)

        logger.error(f"Task {self._task.task_id} failed. Error: {self._task.error}")

        # TODO: Emit TaskFailedEvent
        # self._event_bus.emit(TaskFailedEvent(task_id=self._task.task_id, error=self._task.error))

        return self._task

    def is_complete(self) -> bool:
        """Determine if task is already in terminal state."""
        return self._state_machine.is_terminal()

    def get_task(self) -> Task:
        """Get the current task state."""
        return self._task

    def get_state_machine(self) -> TaskStateMachine:
        """Get the state machine instance."""
        return self._state_machine
