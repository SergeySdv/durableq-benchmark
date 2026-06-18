"""Public exception types for DurableQ."""


class DurableQError(Exception):
    """Base class for all expected DurableQ errors."""


class ValidationError(DurableQError, ValueError):
    """Raised when caller-provided input is invalid."""


class JobNotFoundError(DurableQError, LookupError):
    """Raised when a job id does not exist."""


class InvalidStateError(DurableQError):
    """Raised when an operation is not allowed for the job's current state."""


class LeaseLostError(DurableQError):
    """Raised when a lease token is stale, wrong, or expired."""


class DependencyCycleError(DurableQError):
    """Raised when adding a dependency would create a cycle."""
