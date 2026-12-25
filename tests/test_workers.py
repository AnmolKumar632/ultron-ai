from gui.workers import SystemMonitorWorker


class FakeMonitor:
    def get_system_status(self):
        return {"cpu_percent": 12.0}


def test_system_monitor_worker_signal(qtbot):
    worker = SystemMonitorWorker(FakeMonitor())
    results = []
    worker.finished.connect(results.append)
    worker.run()
    assert results[0]["cpu_percent"] == 12.0
