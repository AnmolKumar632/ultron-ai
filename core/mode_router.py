"""Online/offline operating mode routing."""

from __future__ import annotations

from typing import Optional

from core.connectivity import ConnectivityChecker
from core.logger import get_logger


class ModeRouter:
    """Select a stable operating mode based on connectivity checks."""

    def __init__(
        self,
        connectivity_checker: ConnectivityChecker,
        logger: Optional[object] = None,
        offline_after_failures: int = 2,
        online_after_successes: int = 1,
    ) -> None:
        self.connectivity_checker = connectivity_checker
        self.logger = logger or get_logger("ultron.mode_router")
        self.offline_after_failures = max(1, offline_after_failures)
        self.online_after_successes = max(1, online_after_successes)
        self.current_mode = "OFFLINE"
        self._failure_count = 0
        self._success_count = 0

    def select_mode(self) -> dict[str, object]:
        """Check connectivity and return the selected mode and details."""
        try:
            connectivity = self.connectivity_checker.get_connectivity_status(
                force_refresh=True
            )
            if isinstance(connectivity, dict):
                available = bool(connectivity.get("internet_available", False))
                status = str(connectivity.get("status", "INTERNET_UNAVAILABLE"))
                error = connectivity.get("error")
            else:
                available = bool(getattr(
                    connectivity,
                    "internet_available",
                    False,
                ))
                status = str(getattr(
                    connectivity,
                    "status",
                    "INTERNET_UNAVAILABLE",
                ))
                error = getattr(connectivity, "error", None)
        except AttributeError:
            available = bool(self.connectivity_checker.is_internet_available())
            status = (
                "INTERNET_AVAILABLE"
                if available
                else "INTERNET_UNAVAILABLE"
            )
            error = None

        if available:
            self._success_count += 1
            self._failure_count = 0
            if self._success_count >= self.online_after_successes:
                if self.current_mode != "ONLINE":
                    self.logger.info(
                        "Mode transition: OFFLINE -> ONLINE (internet connectivity verified)"
                    )
                    self.current_mode = "ONLINE"
                self._success_count = 0
        else:
            self._failure_count += 1
            self._success_count = 0
            if self._failure_count >= self.offline_after_failures:
                if self.current_mode != "OFFLINE":
                    self.logger.info(
                        "Mode transition: ONLINE -> OFFLINE (%s)",
                        error or "internet unavailable",
                    )
                    self.current_mode = "OFFLINE"
                self._failure_count = 0

        reason = (
            "Internet connectivity verified"
            if available
            else (error or "Internet connectivity unavailable")
        )
        return {
            "mode": self.current_mode,
            "internet_available": available,
            "reason": reason,
            "connectivity_status": status,
        }
