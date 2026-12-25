from PySide6.QtWidgets import QGridLayout, QWidget

from gui.components.status_card import StatusCard


class SystemMonitorPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QGridLayout(self)
        self.cpu = StatusCard("CPU")
        self.ram = StatusCard("RAM")
        self.disk = StatusCard("Disk")
        self.battery = StatusCard("Battery")
        self.os = StatusCard("Operating system")
        for index, card in enumerate(
            (self.cpu, self.ram, self.disk, self.battery, self.os)
        ):
            layout.addWidget(card, index // 3, index % 3)

    def update_status(self, status: dict) -> None:
        self.cpu.set_value(f"{status.get('cpu_percent', 0):.1f}%")
        ram = status.get("ram", {})
        self.ram.set_value(
            f"{ram.get('percent', 0):.1f}% • "
            f"{ram.get('available_gib', 0):.2f} GiB available"
        )
        disk = status.get("disk", {})
        self.disk.set_value(
            f"{disk.get('percent', 0):.1f}% • "
            f"{disk.get('free_gib', 0):.2f} GiB free"
        )
        battery = status.get("battery", {})
        if battery.get("available"):
            state = "charging" if battery.get("charging") else "not charging"
            self.battery.set_value(f"{battery.get('percent')}% • {state}")
        else:
            self.battery.set_value("Unavailable")
        operating = status.get("operating_system", {})
        self.os.set_value(
            f"{operating.get('system', 'Unknown')} "
            f"{operating.get('release', '')}"
        )
