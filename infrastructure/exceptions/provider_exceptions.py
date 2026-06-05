"""Provider-specific exceptions for AgentForge Runtime"""


class ProviderTimeoutError(Exception):
    """Raised when provider request times out."""

    pass


class ProviderAuthenticationError(Exception):
    """Raised when provider authentication fails."""

    pass


class ProviderRateLimitError(Exception):
    """Raised when provider rate limit is exceeded."""

    pass


class ProviderUnavailableError(Exception):
    """Raised when provider is unavailable."""

    pass


class ProviderValidationError(Exception):
    """Raised when provider request validation fails."""

    pass
