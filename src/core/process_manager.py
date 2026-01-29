"""Process management for attaching to and monitoring game processes.

This module provides the ProcessManager class which handles:
- Attaching to game processes by name
- Monitoring process health
- Proper error handling and resource cleanup
"""

import pymem
import pymem.exception
import psutil
from typing import Optional

from .exceptions import (
    ProcessNotFoundError,
    AccessDeniedError,
    ProcessClosedError,
)


class ProcessManager:
    """Manages attachment to and monitoring of game processes.

    Example usage:
        pm = ProcessManager("ImperiumAO.exe")
        pm.attach()  # Raises ProcessNotFoundError or AccessDeniedError on failure

        if pm.is_attached:
            # Perform operations
            pass

        pm.detach()  # Clean up when done
    """

    def __init__(self, process_name: str = "ImperiumAO.exe"):
        """Initialize the ProcessManager.

        Args:
            process_name: Name of the game process to attach to (default: ImperiumAO.exe)
        """
        self.process_name = process_name
        self.pm: Optional[pymem.Pymem] = None
        self._pid: Optional[int] = None

    def attach(self) -> None:
        """Attach to the game process.

        Raises:
            ProcessNotFoundError: If the process is not running
            AccessDeniedError: If insufficient privileges to access the process
        """
        try:
            # Pymem automatically opens with PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
            self.pm = pymem.Pymem(self.process_name)
            self._pid = self.pm.process_id

        except pymem.exception.ProcessNotFound:
            raise ProcessNotFoundError(self.process_name)

        except pymem.exception.CouldNotOpenProcess:
            raise AccessDeniedError(self.process_name)

    def detach(self) -> None:
        """Clean up process handle and resources."""
        if self.pm is not None:
            # Pymem handles cleanup automatically when the object is destroyed,
            # but we explicitly clear references for good practice
            self.pm = None
            self._pid = None

    @property
    def is_attached(self) -> bool:
        """Check if currently attached to a process.

        Returns:
            True if attached, False otherwise
        """
        return self.pm is not None

    @property
    def process_id(self) -> Optional[int]:
        """Get the process ID of the attached process.

        Returns:
            Process ID if attached, None otherwise
        """
        return self._pid

    def check_health(self) -> bool:
        """Verify the attached process is still running.

        Returns:
            True if process is running, False if closed or not attached
        """
        if not self.is_attached or self._pid is None:
            return False

        try:
            process = psutil.Process(self._pid)
            return process.is_running()
        except psutil.NoSuchProcess:
            return False
