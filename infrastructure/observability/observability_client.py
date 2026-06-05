from abc import ABC, abstractmethod
from typing import Any, Dict

from shared.schemas.task_models import Task
from shared.schemas.runtime_state import RuntimeState


class ObservabilityClient(ABC):
    @abstractmethod
    def record_task_created(self, task: Task) -> None:
        """Records when a new task is created."""
        pass

    @abstractmethod
    def record_task_state_change(
        self, task: Task, old_status: RuntimeState, new_status: RuntimeState
    ) -> None:
        """Records when a task's status changes."""
        pass

    @abstractmethod
    def record_task_completed(self, task: Task) -> None:
        """Records when a task successfully completes."""
        pass

    @abstractmethod
    def record_task_failed(self, task: Task) -> None:
        """Records when a task fails."""
        pass

    @abstractmethod
    def record_task_cancelled(self, task: Task) -> None:
        """Records when a task is cancelled."""
        pass

    @abstractmethod
    def record_task_duration(self, task: Task, duration_seconds: float) -> None:
        """Records the duration of a task execution."""
        pass

    @abstractmethod
    def increment_task_count(self) -> None:
        """Increments the total task count."""
        pass

    @abstractmethod
    def increment_task_success_count(self) -> None:
        """Increments the successful task count."""
        pass

    @abstractmethod
    def increment_task_failure_count(self) -> None:
        """Increments the failed task count."""
        pass

    @abstractmethod
    def record_event(
        self, event_name: str, task: Task, details: Dict[str, Any]
    ) -> None:
        """Records a general audit or operational event related to a task."""
        pass
