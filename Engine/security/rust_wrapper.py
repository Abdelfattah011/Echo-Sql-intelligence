"""
ECHO Rust Engine Wrapper.
Provides a clean Pythonic interface to the high-performance Rust security binary.
Handles subprocess management, JSON serialization, and error recovery.
"""

import json
import logging
import os
import subprocess
from typing import Any, Dict, Optional

log = logging.getLogger("echo.rust_wrapper")

class RustQueryWrapper:
    """Wrapper class for the high-performance Rust Query Guard binary."""

    def __init__(self, binary_path: Optional[str] = None):
        """
        Initialize the wrapper. If binary_path is not provided,
        it looks for ECHO_RUST_GUARD_PATH in the environment.
        """
        self.binary_path = binary_path or os.environ.get("ECHO_RUST_GUARD_PATH")
        if self.binary_path:
            self.binary_path = os.path.abspath(self.binary_path)

    def is_available(self) -> bool:
        """Checks if the Rust binary exists and is executable."""
        return bool(self.binary_path and os.path.exists(self.binary_path))

    def inspect_query(self, sql: str, timeout: float = 0.5) -> Optional[Dict[str, Any]]:
        """
        Sends a SQL query to the Rust engine for real-time inspection.
        Returns a dictionary with safety metadata or None if the call fails.
        """
        if not self.is_available():
            return None

        try:
            # We use subprocess.run for simplicity and because Rust execution is sub-millisecond.
            # For massive throughput, we could switch to a long-running process with stdin/stdout.
            result = subprocess.run(
                [self.binary_path, "--sql", sql],
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode == 0:
                data = json.loads(result.stdout)
                # Meta-information about the engine used
                data["engine"] = "rust_accelerated"
                return data
            else:
                log.error(f"Rust engine returned error code {result.returncode}: {result.stderr}")

        except subprocess.TimeoutExpired:
            log.warning(f"Rust engine timed out (limit: {timeout}s) for query: {sql[:50]}...")
        except json.JSONDecodeError:
            log.error("Failed to decode JSON response from Rust engine.")
        except Exception as e:
            log.debug(f"Unexpected error in Rust engine communication: {e}")

        return None

# Global instance for shared use
rust_engine = RustQueryWrapper()
