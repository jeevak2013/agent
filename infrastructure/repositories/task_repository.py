from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from uuid import UUID

from shared.schemas.task_models import Task


class TaskRepository(ABC):
    @abstractmethod
    def create_task(self, task: Task) -> Task:
        """Creates a new task in the persistence layer."""
        pass

    @abstractmethod
    def get_task(self, task_id: UUID) -> Optional[Task]:
        """Retrieves a task by its unique identifier."""
        pass

    @abstractmethod
    def update_task(self, task: Task) -> Task:
        """Updates an existing task in the persistence layer."""
        pass

    @abstractmethod
    def delete_task(self, task_id: UUID) -> None:
        """Deletes a task by its unique identifier."""
        pass

    @abstractmethod
    def list_tasks(
        self,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Task]:
        """Lists tasks, optionally applying filters and pagination."""
        pass
