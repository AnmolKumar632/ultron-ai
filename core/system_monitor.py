"""System resource monitoring."""

from __future__ import annotations

import platform
import sys
from typing import Any

import psutil


class SystemMonitor:
    """Collect system metrics using psutil."""

    def __init__(self, psutil_module: Any = psutil) -> None:
        self.psutil = psutil_module

    @staticmethod
    def _bytes_to_gib(value: float) -> float:
        return round(float(value) / (1024 ** 3), 2)

    def get_system_status(self) -> dict[str, object]:
        """Return CPU, memory, disk, battery, OS, and Python information."""
        cpu_percent = self._safe_metric(
            lambda: self.psutil.cpu_percent(interval=None), 0.0
        )

        memory = self._safe_metric(
            lambda: self.psutil.virtual_memory(),
            None,
        )
        if memory is None:
            ram = {
                "percent": 0.0,
                "total_gib": 0.0,
                "available_gib": 0.0,
            }
        else:
            ram = {
                "percent": self._valid_percent(
                    self._field(memory, "percent", 0.0)
                ),
                "total_gib": self._bytes_to_gib(
                    self._field(memory, "total", 0)
                ),
                "available_gib": self._bytes_to_gib(
                    self._field(memory, "available", 0)
                ),
            }

        disk = self._safe_metric(
            lambda: self.psutil.disk_usage("/"),
            None,
        )
        if disk is None:
            disk_info = {
                "percent": 0.0,
                "total_gib": 0.0,
                "free_gib": 0.0,
            }
        else:
            disk_info = {
                "percent": self._valid_percent(
                    self._field(disk, "percent", 0.0)
                ),
                "total_gib": self._bytes_to_gib(
                    self._field(disk, "total", 0)
                ),
                "free_gib": self._bytes_to_gib(
                    self._field(disk, "free", 0)
                ),
            }

        battery_available = False
        battery_percent: object = None
        battery_charging: object = None
        try:
            battery = self.psutil.sensors_battery()
            if battery is not None:
                battery_available = True
                battery_percent = self._valid_percent(
                    self._field(battery, "percent", 0.0)
                )
                battery_charging = self._field(
                    battery,
                    "power_plugged",
                    None,
                )
        except (AttributeError, NotImplementedError, OSError):
            battery_available = False

        return {
            "cpu_percent": self._valid_percent(cpu_percent),
            "ram": ram,
            "disk": disk_info,
            "battery": {
                "available": battery_available,
                "percent": battery_percent,
                "charging": battery_charging,
            },
            "operating_system": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
            },
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
        }

    def _safe_metric(self, callback: Any, default: Any) -> Any:
        try:
            return callback()
        except (AttributeError, OSError, RuntimeError, ValueError, TypeError):
            return default

    @staticmethod
    def _valid_percent(value: object) -> float:
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return 0.0
        if not 0.0 <= numeric <= 100.0:
            return 0.0
        return round(numeric, 1)

    @staticmethod
    def _field(value: object, name: str, default: object) -> object:
        if isinstance(value, dict):
            return value.get(name, default)
        return getattr(value, name, default)
