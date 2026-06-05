from datetime import datetime
from typing import Any, Dict, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from shared.schemas.task_models import Task


class ExecutionContext(BaseModel):
    execution_id: Union[UUID, str] = Field(
        ..., description="Unique identifier for this execution instance."
    )
    task: Task = Field(..., description="The current task being executed.")
    provider_name: str = Field(..., description="The name of the active provider.")
    model_name: str = Field(..., description="The name of the model being used.")
    started_at: datetime = Field(
        ..., description="Timestamp when the execution started."
    )
    current_iteration: int = Field(0, description="Current runtime loop iteration.")
    max_iterations: int = Field(
        100, description="Maximum allowed runtime iterations (safety limit)."
    )
    runtime_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extensible dictionary for execution-specific metadata.",
    )

    model_config = ConfigDict(
        json_encoders={
            UUID: str,
            datetime: lambda dt: dt.isoformat(),
        },
        populate_by_name=True,
        use_enum_values=False,
    )
