"""Unit tests for CompletionManager implementation."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from shared.schemas.task_models import Task
from shared.schemas.runtime_state import RuntimeState
from shared.schemas.provider_models import ProviderResponse, FinishReason
from shared.schemas.task_state_machine import InvalidStateTransitionError
from infrastructure.completion_manager import CompletionManager


class TestCompletionManager:
    """Test cases for CompletionManager."""

    def setup_method(self):
        """Set up test fixtures."""
        self.task = Task(
            task_id="task-1",
            title="Test Task",
            description="Test task description",
            status=RuntimeState.RUNNING,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self.completion_manager = CompletionManager(self.task)

    def test_init(self):
        """Test CompletionManager initialization."""
        assert self.completion_manager._task == self.task
        assert (
            self.completion_manager._state_machine.current_state()
            == RuntimeState.RUNNING
        )

    def test_validate_success(self):
        """Test successful validation."""
        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        assert self.completion_manager.validate(response) is True

    def test_complete_success(self):
        """Test successful task completion."""
        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        completed_task = self.completion_manager.complete(response)

        assert completed_task.status == RuntimeState.COMPLETED
        assert completed_task.result == "Task completed successfully"
        assert completed_task.completed_at is not None
        assert completed_task.updated_at is not None
        assert (
            self.completion_manager.get_state_machine().current_state()
            == RuntimeState.COMPLETED
        )

    def test_complete_invalid_state(self):
        """Test completion from invalid state."""
        # Set task to COMPLETED state
        self.task.status = RuntimeState.COMPLETED
        self.completion_manager = CompletionManager(self.task)

        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        with pytest.raises(InvalidStateTransitionError):
            self.completion_manager.complete(response)

    def test_fail_success(self):
        """Test successful task failure."""
        error_message = "Task failed due to error"
        failed_task = self.completion_manager.fail(error_message)

        assert failed_task.status == RuntimeState.FAILED
        assert failed_task.error == error_message
        assert failed_task.completed_at is not None
        assert failed_task.updated_at is not None
        assert (
            self.completion_manager.get_state_machine().current_state()
            == RuntimeState.FAILED
        )

    def test_fail_invalid_state(self):
        """Test failure from invalid state."""
        # Set task to COMPLETED state
        self.task.status = RuntimeState.COMPLETED
        self.completion_manager = CompletionManager(self.task)

        with pytest.raises(InvalidStateTransitionError):
            self.completion_manager.fail("Task failed")

    def test_is_complete_terminal_state(self):
        """Test is_complete with terminal state."""
        # Set task to COMPLETED state
        self.task.status = RuntimeState.COMPLETED
        self.completion_manager = CompletionManager(self.task)

        assert self.completion_manager.is_complete() is True

    def test_is_complete_non_terminal_state(self):
        """Test is_complete with non-terminal state."""
        assert self.completion_manager.is_complete() is False

    def test_get_task(self):
        """Test getting the task."""
        assert self.completion_manager.get_task() == self.task

    def test_get_state_machine(self):
        """Test getting the state machine."""
        state_machine = self.completion_manager.get_state_machine()
        assert state_machine.current_state() == RuntimeState.RUNNING

    def test_complete_with_invalid_response(self):
        """Test completion with invalid response (should still succeed in Sprint-01)."""
        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Invalid response",
            finish_reason=FinishReason.ERROR,
            model="test-model",
            provider="test-provider",
        )

        # Sprint-01 rule: Any successful ProviderResponse is considered complete
        completed_task = self.completion_manager.complete(response)

        assert completed_task.status == RuntimeState.COMPLETED
        assert completed_task.result == "Invalid response"

    def test_task_validation_rules(self):
        """Test that task validation rules are enforced."""
        # Task with both result and error should be invalid
        self.task.result = "Some result"
        self.task.error = "Some error"

        with pytest.raises(ValueError):
            Task(**self.task.model_dump())

    def test_completed_at_validation(self):
        """Test completed_at validation rules."""
        # Task with completed_at but not terminal state should be invalid
        self.task.completed_at = datetime.utcnow()
        self.task.status = RuntimeState.RUNNING

        with pytest.raises(ValueError):
            Task(**self.task.model_dump())

    def test_terminal_state_requires_completed_at(self):
        """Test that terminal states require completed_at."""
        # Task in terminal state without completed_at should be invalid
        self.task.status = RuntimeState.COMPLETED
        self.task.completed_at = None

        with pytest.raises(ValueError):
            Task(**self.task.model_dump())

    def test_task_metadata_handling(self):
        """Test that metadata is preserved during completion."""
        self.task.metadata = {"key": "value", "source": "test"}

        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        completed_task = self.completion_manager.complete(response)

        assert completed_task.metadata == {"key": "value", "source": "test"}

    def test_task_timestamps(self):
        """Test that timestamps are updated correctly."""
        original_updated_at = self.task.updated_at
        original_created_at = self.task.created_at

        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        completed_task = self.completion_manager.complete(response)

        # created_at should remain unchanged
        assert completed_task.created_at == original_created_at
        # updated_at should be newer
        assert completed_task.updated_at > original_updated_at
        # completed_at should be set
        assert completed_task.completed_at is not None
