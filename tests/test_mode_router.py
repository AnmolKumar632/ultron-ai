from core.mode_router import ModeRouter


class FakeLogger:
    def __init__(self):
        self.info_messages = []

    def info(self, message, *args):
        self.info_messages.append(message % args if args else message)


class FakeConnectivity:
    def __init__(self, available):
        self.available = available
        self.status = "INTERNET_AVAILABLE" if available else "DNS_UNAVAILABLE"

    def get_connectivity_status(self, force_refresh=False):
        class Status:
            pass

        result = Status()
        result.internet_available = self.available
        result.status = self.status
        result.error = None if self.available else "DNS resolution failed"
        return result


def test_online_mode_selection():
    router = ModeRouter(FakeConnectivity(True), logger=FakeLogger())
    result = router.select_mode()
    assert result["mode"] == "ONLINE"
    assert result["internet_available"] is True


def test_offline_mode_selection():
    router = ModeRouter(
        FakeConnectivity(False),
        logger=FakeLogger(),
        offline_after_failures=1,
    )
    router.current_mode = "OFFLINE"
    result = router.select_mode()
    assert result["mode"] == "OFFLINE"
    assert result["internet_available"] is False


def test_switch_online_to_offline():
    connectivity = FakeConnectivity(True)
    router = ModeRouter(
        connectivity,
        logger=FakeLogger(),
        offline_after_failures=2,
    )
    router.select_mode()
    connectivity.available = False
    router.select_mode()
    result = router.select_mode()
    assert result["mode"] == "OFFLINE"


def test_switch_offline_to_online():
    connectivity = FakeConnectivity(False)
    router = ModeRouter(
        connectivity,
        logger=FakeLogger(),
        offline_after_failures=1,
    )
    router.select_mode()
    connectivity.available = True
    result = router.select_mode()
    assert result["mode"] == "ONLINE"


def test_temporary_connectivity_failure_does_not_switch():
    connectivity = FakeConnectivity(True)
    router = ModeRouter(
        connectivity,
        logger=FakeLogger(),
        offline_after_failures=2,
    )
    router.select_mode()
    connectivity.available = False
    result = router.select_mode()
    assert result["mode"] == "ONLINE"


def test_transition_logging():
    connectivity = FakeConnectivity(True)
    logger = FakeLogger()
    router = ModeRouter(connectivity, logger=logger)
    router.select_mode()
    assert any("OFFLINE -> ONLINE" in message for message in logger.info_messages)
