from types import SimpleNamespace

from core.system_monitor import SystemMonitor


class FakePsutil:
    def cpu_percent(self, interval=None):
        return 25.0

    def virtual_memory(self):
        return SimpleNamespace(
            percent=50.0,
            total=16 * 1024 ** 3,
            available=8 * 1024 ** 3,
        )

    def disk_usage(self, path):
        return SimpleNamespace(
            percent=40.0,
            total=500 * 1024 ** 3,
            free=300 * 1024 ** 3,
        )

    def sensors_battery(self):
        return SimpleNamespace(percent=80.0, power_plugged=True)


def test_cpu_information():
    status = SystemMonitor(FakePsutil()).get_system_status()
    assert status["cpu_percent"] == 25.0


def test_ram_information():
    status = SystemMonitor(FakePsutil()).get_system_status()
    assert status["ram"]["percent"] == 50.0
    assert status["ram"]["total_gib"] == 16.0


def test_disk_information():
    status = SystemMonitor(FakePsutil()).get_system_status()
    assert status["disk"]["percent"] == 40.0
    assert status["disk"]["free_gib"] > 0


def test_battery_unavailable():
    class NoBattery(FakePsutil):
        def sensors_battery(self):
            return None

    status = SystemMonitor(NoBattery()).get_system_status()
    assert status["battery"]["available"] is False


def test_invalid_system_metrics():
    class InvalidPsutil(FakePsutil):
        def cpu_percent(self, interval=None):
            return "invalid"

        def virtual_memory(self):
            return None

    status = SystemMonitor(InvalidPsutil()).get_system_status()
    assert status["cpu_percent"] == 0.0
    assert status["ram"]["percent"] == 0.0
