"""Unit tests for AgentRuntime implementation."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from shared.schemas.task_models import Task
from shared.schemas.runtime_state import RuntimeState
from shared.schemas.execution_context import ExecutionContext
from shared.schemas.provider_models import ProviderResponse, FinishReason
from shared.schemas.task_state_machine import InvalidStateTransitionError
from infrastructure.agent_runtime import AgentRuntime
from infrastructure.providers.mock_provider import MockProvider
from infrastructure.completion_manager import CompletionManager


class TestAgentRuntime:
    """Test cases for AgentRuntime."""

    def setup_method(self):
        """Set up test fixtures."""
        self.runtime = AgentRuntime()
        self.task = Task(
            task_id="task-1",
            title="Test Task",
            description="Test task description",
            status=RuntimeState.CREATED,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            metadata={"execution_id": "exec-1", "request_id": "req-1"},
        )

    def test_init_with_default_provider(self):
        """Test AgentRuntime initialization with default provider."""
        assert isinstance(self.runtime.get_provider(), MockProvider)

    def test_init_with_custom_provider(self):
        """Test AgentRuntime initialization with custom provider."""
        custom_provider = MockProvider("custom-provider")
        runtime = AgentRuntime(custom_provider)

        assert runtime.get_provider() == custom_provider

    def test_set_provider(self):
        """Test setting a custom provider."""
        custom_provider = MockProvider("custom-provider")
        self.runtime.set_provider(custom_provider)

        assert self.runtime.get_provider() == custom_provider

    def test_get_execution_context(self):
        """Test getting execution context."""
        execution_context = self.runtime.get_execution_context()

        assert execution_context is None  # Should be None before run()

    def test_get_completion_manager(self):
        """Test getting completion manager."""
        completion_manager = self.runtime.get_completion_manager()

        assert completion_manager is None  # Should be None before run()

    @patch("infrastructure.agent_runtime.CompletionManager")
    @patch("infrastructure.agent_runtime.ExecutionContext")
    def test_run_success(self, mock_execution_context, mock_completion_manager):
        """Test successful task execution."""
        # Mock the completion manager
        mock_cm_instance = Mock()
        mock_completion_manager.return_value = mock_cm_instance
        mock_cm_instance.get_state_machine.return_value.current_state.return_value = (
            RuntimeState.RUNNING
        )

        # Mock the execution context
        mock_ec_instance = Mock()
        mock_execution_context.return_value = mock_ec_instance

        # Mock provider response
        mock_response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        # Mock the provider call
        with patch.object(self.runtime, "_call_provider", return_value=mock_response):
            completed_task = self.runtime.run(self.task)

        assert completed_task.status == RuntimeState.COMPLETED
        assert completed_task.result == "Task completed successfully"

        # Verify completion manager was created
        mock_completion_manager.assert_called_once_with(self.task)

        # Verify execution context was created
        mock_execution_context.assert_called_once()

    @patch("infrastructure.agent_runtime.CompletionManager")
    def test_run_provider_error(self, mock_completion_manager):
        """Test task execution with provider error."""
        # Mock the completion manager
        mock_cm_instance = Mock()
        mock_completion_manager.return_value = mock_cm_instance

        # Mock provider error
        with patch.object(
            self.runtime, "_call_provider", side_effect=Exception("Provider error")
        ):
            failed_task = self.runtime.run(self.task)

        assert failed_task.status == RuntimeState.FAILED
        assert failed_task.error is not None and "Provider error" in failed_task.error

    def test_think(self):
        """Test think method creates ProviderRequest."""
        request = self.runtime.think(self.task)

        assert request.task_id == self.task.task_id
        assert request.execution_id == self.task.metadata["execution_id"]
        assert len(request.messages) == 1
        assert request.messages[0]["role"] == "user"
        assert (
            request.messages[0]["content"] == self.task.description or self.task.title
        )
        assert request.model == self.task.metadata.get("model", "mock-model")

    def test_process_response(self):
        """Test process_response method."""
        mock_response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Task completed successfully",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        with patch.object(self.runtime, "_completion_manager") as mock_cm:
            mock_cm.complete.return_value = self.task

            result = self.runtime.process_response(mock_response)

        assert result == self.task
        mock_cm.complete.assert_called_once_with(mock_response)

    def test_complete(self):
        """Test complete method."""
        with patch.object(self.runtime, "_transition_state") as mock_transition:
            completed_task = self.runtime.complete(self.task)

        assert completed_task == self.task
        mock_transition.assert_called_once_with(RuntimeState.COMPLETED)

    def test_fail(self):
        """Test fail method."""
        error_message = "Task failed"

        with patch.object(self.runtime, "_completion_manager") as mock_cm:
            mock_cm.fail.return_value = self.task

            failed_task = self.runtime.fail(error_message)

        assert failed_task == self.task
        mock_cm.fail.assert_called_once_with(error_message)

    def test_fail_without_completion_manager(self):
        """Test fail method without completion manager (fallback)."""
        # Create a runtime without completion manager
        runtime = AgentRuntime()

        error_message = "Task failed"
        failed_task = runtime.fail(error_message)

        assert failed_task.status == RuntimeState.FAILED
        assert failed_task.error == error_message
        assert failed_task.title == "Failed Task"
        assert failed_task.description is not None
        assert (
            "failed before completion manager initialization" in failed_task.description
        )

    def test_transition_state_success(self):
        """Test successful state transition."""
        with patch.object(self.runtime, "_completion_manager") as mock_cm:
            mock_sm = Mock()
            mock_sm.can_transition.return_value = True
            mock_sm.transition.return_value = None
            mock_cm.get_state_machine.return_value = mock_sm

            self.runtime._transition_state(RuntimeState.PLANNING)

        mock_sm.can_transition.assert_called_once_with(RuntimeState.PLANNING)
        mock_sm.transition.assert_called_once_with(RuntimeState.PLANNING)

    def test_transition_state_invalid(self):
        """Test invalid state transition."""
        with patch.object(self.runtime, "_completion_manager") as mock_cm:
            mock_sm = Mock()
            mock_sm.can_transition.return_value = False
            mock_cm.get_state_machine.return_value = mock_sm

            with pytest.raises(InvalidStateTransitionError):
                self.runtime._transition_state(RuntimeState.PLANNING)

    def test_transition_state_no_completion_manager(self):
        """Test state transition without completion manager."""
        runtime = AgentRuntime()

        with pytest.raises(RuntimeError):
            runtime._transition_state(RuntimeState.PLANNING)

    def test_call_provider_success(self):
        """Test successful provider call."""
        request = Mock()
        response = ProviderResponse(
            response_id="resp-1",
            request_id="req-1",
            content="Provider response",
            finish_reason=FinishReason.COMPLETED,
            model="test-model",
            provider="test-provider",
        )

        with patch.object(
            self.runtime.get_provider(), "generate", return_value=response
        ):
            result = self.runtime._call_provider(request)

        assert result == response

    def test_call_provider_exception(self):
        """Test provider call with exception."""
        request = Mock()

        with patch.object(
            self.runtime.get_provider(),
            "generate",
            side_effect=Exception("Provider error"),
        ):
            with pytest.raises(Exception):
                self.runtime._call_provider(request)

    def test_task_state_machine_integration(self):
        """Test that task state machine is properly integrated."""
        # This test verifies that the runtime properly uses the state machine
        # through the completion manager

        with patch("infrastructure.agent_runtime.CompletionManager") as mock_cm_class:
            mock_cm_instance = Mock()
            mock_cm_class.return_value = mock_cm_instance
            mock_cm_instance.get_state_machine.return_value.current_state.return_value = RuntimeState.RUNNING

            completed_task = self.runtime.run(self.task)

            # Verify that the completion manager was used
            mock_cm_class.assert_called_once_with(self.task)

            # Verify that the state machine was accessed
            mock_cm_instance.get_state_machine.assert_called()
