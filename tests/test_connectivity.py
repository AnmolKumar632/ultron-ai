import socket

import pytest
import requests

from core.connectivity import ConnectivityChecker


class Response:
    def __init__(self, status_code):
        self.status_code = status_code


def test_successful_dns_resolution():
    checker = ConnectivityChecker(dns_resolver=lambda host: "127.0.0.1")
    assert checker.check_dns() is True


def test_failed_dns_resolution():
    def fail(host):
        raise socket.gaierror("failed")

    checker = ConnectivityChecker(dns_resolver=fail)
    assert checker.check_dns() is False


def test_successful_https_request():
    checker = ConnectivityChecker(http_get=lambda *args, **kwargs: Response(200))
    assert checker.check_https() is True


def test_connection_timeout():
    def timeout(*args, **kwargs):
        raise requests.exceptions.Timeout("timed out")

    checker = ConnectivityChecker(http_get=timeout)
    assert checker.check_https() is False


def test_no_internet():
    checker = ConnectivityChecker(
        dns_resolver=lambda host: (_ for _ in ()).throw(socket.gaierror()),
        http_get=lambda *args, **kwargs: Response(500),
    )
    status = checker.get_connectivity_status(force_refresh=True)
    assert status.status == "DNS_UNAVAILABLE"
    assert status.internet_available is False


def test_invalid_endpoint_handling():
    checker = ConnectivityChecker(
        endpoints=("http://invalid.example",),
        http_get=lambda *args, **kwargs: Response(200),
    )
    assert checker.check_https() is False
