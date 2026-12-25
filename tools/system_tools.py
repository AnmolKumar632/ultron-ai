from __future__ import annotations

import platform

from core.system_monitor import SystemMonitor


def get_system_status() -> dict[str, object]:
    return SystemMonitor().get_system_status()


def get_cpu_usage() -> dict[str, float]:
    status = get_system_status()
    return {"cpu_percent": float(status["cpu_percent"])}


def get_ram_usage() -> dict[str, object]:
    status = get_system_status()
    ram = status["ram"]
    return dict(ram)


def get_disk_usage() -> dict[str, object]:
    status = get_system_status()
    return dict(status["disk"])


def get_battery_status() -> dict[str, object]:
    status = get_system_status()
    return dict(status["battery"])


def get_network_status() -> dict[str, str]:
    return {
        "operating_system": platform.system(),
        "status": "Use the connectivity provider for network availability",
    }
