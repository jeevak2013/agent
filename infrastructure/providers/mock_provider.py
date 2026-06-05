"""MockProvider Implementation for Sprint-01 Runtime Foundation"""

import time
import uuid
from typing import Iterator, Dict, Any
import logging

from shared.schemas.provider_models import (
    ProviderRequest,
    ProviderResponse,
    ProviderHealth,
    FinishReason,
    ProviderHealthStatus,
    ProviderUsage,
    Message,
)
from infrastructure.exceptions.provider_exceptions import (
    ProviderTimeoutError,
    ProviderValidationError,
)
from infrastructure.providers.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class MockProvider(BaseProvider):
    """Mock provider for testing and development purposes."""

    def __init__(self, name: str = "mock_provider", delay: float = 0.1):
        self._name = name
        self._delay = delay
        self._is_healthy = True

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        """Generate a complete response for the given request."""
        self._validate_request(request)
        time.sleep(self._delay)

        if not self._is_healthy:
            raise ProviderValidationError("Mock provider is unhealthy")

        content = (
            f"Mock response for request {request.request_id}. Task: {request.task_id}"
        )
        return self._create_response(request, content)

    def stream(self, request: ProviderRequest) -> Iterator[Dict[str, Any]]:
        """Generate streaming responses for the given request."""
        self._validate_request(request)
        time.sleep(self._delay)

        if not self._is_healthy:
            raise ProviderValidationError("Mock provider is unhealthy")

        content = f"Mock streaming response for request {request.request_id}. Task: {request.task_id}"
        words = content.split()
        for i, word in enumerate(words):
            chunk = " ".join(words[: i + 1])
            yield {
                "response_id": str(uuid.uuid4()),
                "request_id": str(request.request_id),
                "content": chunk,
                "finish_reason": FinishReason.COMPLETED
                if i == len(words) - 1
                else FinishReason.TOOL_CALL,
                "usage": ProviderUsage(
                    input_tokens=self.count_tokens(request),
                    output_tokens=len(chunk.split()) // 4,
                    total_tokens=self.count_tokens(request) + len(chunk.split()) // 4,
                    estimated_cost=0.0,
                ),
                "model": request.model,
                "provider": self.provider_name(),
                "metadata": {},
            }

    def health_check(self) -> ProviderHealth:
        """Verify provider availability and health."""
        time.sleep(self._delay)
        status = (
            ProviderHealthStatus.HEALTHY
            if self._is_healthy
            else ProviderHealthStatus.UNAVAILABLE
        )
        return self._create_health_response(status)

    def count_tokens(self, request: ProviderRequest) -> int:
        """Estimate token usage for the given request."""
        total_chars = 0
        for message in request.messages:
            total_chars += len(message.content)
        if request.system_prompt:
            total_chars += len(request.system_prompt)
        return total_chars // 4  # Rough estimate

    def provider_name(self) -> str:
        """Return the provider identifier."""
        return self._name

    def set_health(self, is_healthy: bool) -> None:
        """Set the health status of the mock provider."""
        self._is_healthy = is_healthy
        logger.info(f"MockProvider health set to {is_healthy}")

    def set_delay(self, delay: float) -> None:
        """Set the delay for mock responses."""
        self._delay = delay
        logger.info(f"MockProvider delay set to {delay} seconds")
