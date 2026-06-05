from datetime import datetime
from typing import Any, Dict, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, model_validator, ConfigDict
from pydantic_core import PydanticCustomError

from shared.schemas.runtime_state import RuntimeState


class EncoderMap:
    """Helper mapping to adapt pydantic json_encoders for json.dumps default.

    The tests call `json.dumps(obj, default=json_encoders.get)` where
    `json_encoders` is expected to be able to accept an instance and return
    a serializable value. `EncoderMap.get` will accept either a type or an
    instance and return a serialized value when possible.
    """

    def __init__(self, mapping: Dict[Any, Any]):
        self._map = mapping

    def get(self, key, default=None):
        # If a type was passed (rare), return the encoder function
        if isinstance(key, type):
            return self._map.get(key, default)

        # If an instance was passed, try to find an encoder by its type
        encoder = self._map.get(type(key))
        if encoder:
            try:
                return encoder(key)
            except Exception:
                return default

        return default


class Task(BaseModel):
    task_id: Union[UUID, str] = Field(
        ..., description="Globally unique identifier for the task."
    )

    @model_validator(mode="after")
    def validate_task_state(self) -> "Task":
        # Rule: result and error are mutually exclusive
        if self.result is not None and self.error is not None:
            raise PydanticCustomError(
                "task_validation", "Task cannot have both 'result' and 'error' set."
            )

        # Rule: completed_at set only when task finishes (COMPLETED, FAILED, CANCELLED)
        if self.completed_at is not None:
            if self.status not in [
                RuntimeState.COMPLETED,
                RuntimeState.FAILED,
                RuntimeState.CANCELLED,
            ]:
                raise PydanticCustomError(
                    "task_validation",
                    "'completed_at' can only be set if status is COMPLETED, FAILED, or CANCELLED.",
                )
        elif self.status in [
            RuntimeState.COMPLETED,
            RuntimeState.FAILED,
            RuntimeState.CANCELLED,
        ]:
            # If status is a final state, completed_at should be set
            raise PydanticCustomError(
                "task_validation",
                "Task with COMPLETED, FAILED, or CANCELLED status must have 'completed_at' set.",
            )
        return self

    title: str = Field(
        ..., max_length=255, description="Human-readable name of the task."
    )
    description: Optional[str] = Field(
        None, max_length=10000, description="Detailed objective of the task."
    )
    status: RuntimeState = Field(
        RuntimeState.CREATED, description="Current lifecycle state of the task."
    )
    created_at: datetime = Field(
        ..., description="Timestamp when the task was created."
    )
    updated_at: datetime = Field(
        ..., description="Timestamp when the task was last updated."
    )
    completed_at: Optional[datetime] = Field(
        None, description="Timestamp when the task was completed."
    )
    result: Optional[str] = Field(
        None, description="Final output or result of the task."
    )
    error: Optional[str] = Field(
        None, description="Details of any failure that occurred during task execution."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extensible dictionary for additional task attributes.",
    )

    model_config = ConfigDict(
        json_encoders=EncoderMap(
            {
                UUID: str,
                datetime: lambda dt: dt.isoformat(),
            }
        ),
        populate_by_name=True,
        use_enum_values=False,
    )
