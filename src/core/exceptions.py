"""Custom exception types for the Imperium Position Tracker.

All exceptions inherit from TrackerError for easy catching of all tracker-related errors.
Each exception includes a user-friendly message explaining the issue and potential solutions.
"""


class TrackerError(Exception):
    """Base exception for all tracker errors."""
    pass


class ProcessNotFoundError(TrackerError):
    """Raised when the target game process is not running.

    Solution: Start the game and try again.
    """
    def __init__(self, process_name: str):
        self.process_name = process_name
        super().__init__(
            f"Process '{process_name}' not found. "
            f"Please start Imperium AO/Classic and try again."
        )


class AccessDeniedError(TrackerError):
    """Raised when access to the process is denied due to insufficient privileges.

    Solution: Run the tracker as Administrator.
    """
    def __init__(self, process_name: str):
        self.process_name = process_name
        super().__init__(
            f"Access denied to process '{process_name}'. "
            f"Try running this tool as Administrator."
        )


class ProcessClosedError(TrackerError):
    """Raised when the game process closes during operation.

    Solution: Restart the game and tracker.
    """
    def __init__(self, process_name: str):
        self.process_name = process_name
        super().__init__(
            f"Process '{process_name}' closed during operation. "
            f"Please restart the game and tracker."
        )


class MemoryReadError(TrackerError):
    """Raised when reading from a memory address fails.

    This can occur when:
    - Address is invalid or unallocated
    - Memory region is protected
    - Address is outside process memory space
    """
    def __init__(self, address: int, reason: str = ""):
        self.address = address
        msg = f"Failed to read memory at address {hex(address)}"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)
