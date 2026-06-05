import json
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from shared.schemas.runtime_state import RuntimeState
from shared.schemas.task_models import Task


def test_task_creation_valid():
    task = Task(
        task_id=uuid4(),
        title="Test Task",
        description="A simple test task.",
        status=RuntimeState.CREATED,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    assert isinstance(task, Task)
    assert task.status == RuntimeState.CREATED


def test_task_creation_minimal_valid():
    task = Task(
        task_id=uuid4(),
        title="Minimal Task",
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    assert isinstance(task, Task)
    assert task.description is None
    assert task.status == RuntimeState.CREATED


def test_task_title_max_length_exceeded():
    with pytest.raises(ValidationError):
        Task(
            task_id=uuid4(),
            title="a" * 256,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )


def test_task_description_max_length_exceeded():
    with pytest.raises(ValidationError):
        Task(
            task_id=uuid4(),
            title="Test Task",
            description="a" * 10001,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )


def test_task_result_and_error_mutual_exclusion():
    with pytest.raises(
        ValidationError, match="Task cannot have both 'result' and 'error' set."
    ):
        Task(
            task_id=uuid4(),
            title="Invalid Task",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=RuntimeState.COMPLETED,
            result="Task completed",
            error="Task failed",
            completed_at=datetime.now(),
        )


def test_task_completed_at_with_non_final_status():
    with pytest.raises(
        ValidationError,
        match="'completed_at' can only be set if status is COMPLETED, FAILED, or CANCELLED.",
    ):
        Task(
            task_id=uuid4(),
            title="Invalid Task",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=RuntimeState.RUNNING,
            completed_at=datetime.now(),
        )


def test_task_final_status_without_completed_at():
    with pytest.raises(
        ValidationError,
        match="Task with COMPLETED, FAILED, or CANCELLED status must have 'completed_at' set.",
    ):
        Task(
            task_id=uuid4(),
            title="Invalid Task",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=RuntimeState.COMPLETED,
            result="Success",
            completed_at=None,  # Explicitly set to None
        )


def test_task_completed_status_with_result():
    now = datetime.now()
    task = Task(
        task_id=uuid4(),
        title="Completed Task",
        created_at=now,
        updated_at=now,
        status=RuntimeState.COMPLETED,
        result="Final output",
        completed_at=now,
    )
    assert task.result == "Final output"
    assert task.completed_at == now
    assert task.status == RuntimeState.COMPLETED


def test_task_failed_status_with_error():
    now = datetime.now()
    task = Task(
        task_id=uuid4(),
        title="Failed Task",
        created_at=now,
        updated_at=now,
        status=RuntimeState.FAILED,
        error="Something went wrong",
        completed_at=now,
    )
    assert task.error == "Something went wrong"
    assert task.completed_at == now
    assert task.status == RuntimeState.FAILED


def test_task_serialization():
    now = datetime.now()
    task_id = uuid4()
    task = Task(
        task_id=task_id,
        title="Serialize Test",
        description="Serialization test for Task model.",
        status=RuntimeState.RUNNING,
        created_at=now,
        updated_at=now,
        metadata={"key": "value"},
    )
    task_json = task.model_dump_json()
    parsed_task = Task.model_validate_json(task_json)

    assert parsed_task.task_id == task_id
    assert parsed_task.title == "Serialize Test"
    assert parsed_task.status == RuntimeState.RUNNING
    assert parsed_task.metadata == {"key": "value"}
    # Datetime comparison might need to be less strict due to serialization/deserialization precision
    assert parsed_task.created_at.isoformat() == now.isoformat()
    assert parsed_task.updated_at.isoformat() == now.isoformat()


def test_task_json_encoding():
    now = datetime.now()
    task_id = uuid4()
    task = Task(
        task_id=task_id,
        title="JSON Encode Test",
        created_at=now,
        updated_at=now,
    )
    task_dict = task.model_dump()
    assert isinstance(task_dict["task_id"], UUID)
    assert isinstance(task_dict["created_at"], datetime)

    # Test custom json encoders via model_config
    json_encoders = task.model_config.get("json_encoders", {})
    json_output = json.dumps(task_dict, default=json_encoders.get)
    loaded_json = json.loads(json_output)
    assert loaded_json["task_id"] == str(task_id)
    assert loaded_json["created_at"] == now.isoformat()
