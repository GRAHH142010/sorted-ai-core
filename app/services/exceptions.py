"""Domain-specific exceptions for the clearinghouse engine.

These decouple the service layer from HTTP transport concerns (FastAPI's
HTTPException). The API layer translates these into appropriate status codes
via a centralized exception handler.
"""


class ClearinghouseError(Exception):
    """Base class for all clearinghouse domain errors."""


class BaleNotFoundError(ClearinghouseError):
    """Raised when a bale with the given identifier does not exist."""

    def __init__(self, bale_id: object) -> None:
        self.bale_id = bale_id
        super().__init__(f"Bale {bale_id!r} was not found.")


class BaleAlreadyAllocatedError(ClearinghouseError):
    """Raised when a bale is not in the AVAILABLE state and cannot be routed."""

    def __init__(self, bale_id: object, current_status: object) -> None:
        self.bale_id = bale_id
        self.current_status = current_status
        super().__init__(
            f"Bale {bale_id!r} is unavailable (current status: {current_status!r})."
        )


__all__ = [
    "ClearinghouseError",
    "BaleNotFoundError",
    "BaleAlreadyAllocatedError",
]
