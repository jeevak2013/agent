"""BaseProvider Implementation for Sprint-01 Runtime Foundation"""

from abc import ABC, abstractmethod
from typing import Iterator, Dict, Any
import logging
import time
import uuid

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
    ProviderAuthenticationError,
    ProviderRateLimitError,
    ProviderUnavailableError,
    ProviderValidationError,
)

logger = logging.getLogger(__name__)


class BaseProvider(ABC):
    """Abstract base class defining the provider interface contract."""

    @abstractmethod
    def generate(self, request: ProviderRequest) -> ProviderResponse:
        """Generate a complete response for the given request."""
        pass

    @abstractmethod
    def stream(self, request: ProviderRequest) -> Iterator[Dict[str, Any]]:
        """Generate streaming responses for the given request."""
        pass

    @abstractmethod
    def health_check(self) -> ProviderHealth:
        """Verify provider availability and health."""
        pass

    @abstractmethod
    def count_tokens(self, request: ProviderRequest) -> int:
        """Estimate token usage for the given request."""
        pass

    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier."""
        pass

    def _validate_request(self, request: ProviderRequest) -> None:
        """Validate provider request before processing."""
        if not request:
            raise ProviderValidationError("Provider request cannot be None")

        if not request.messages:
            raise ProviderValidationError("Provider request must contain messages")

        if not request.model:
            raise ProviderValidationError("Provider request must specify a model")

        if request.temperature < 0 or request.temperature > 2:
            raise ProviderValidationError("Temperature must be between 0 and 2")

        if request.max_tokens <= 0:
            raise ProviderValidationError("Max tokens must be positive")

    def _create_response(
        self,
        request: ProviderRequest,
        content: str,
        finish_reason: FinishReason = FinishReason.COMPLETED,
    ) -> ProviderResponse:
        """Create a standardized provider response."""
        return ProviderResponse(
            response_id=uuid.uuid4(),
            request_id=request.request_id,
            content=content,
            finish_reason=finish_reason,
            usage=ProviderUsage(
                input_tokens=self.count_tokens(request),
                output_tokens=len(content.split()) // 4,  # Rough estimate
                total_tokens=self.count_tokens(request) + len(content.split()) // 4,
                estimated_cost=0.0,
            ),
            model=request.model,
            provider=self.provider_name(),
            metadata={},
        )

    def _create_health_response(
        self, status: ProviderHealthStatus, error: str = None, latency_ms: int = 0
    ) -> ProviderHealth:
        """Create a standardized health response."""
        return ProviderHealth(
            provider=self.provider_name(),
            status=status,
            latency_ms=latency_ms,
            error=error,
        )
