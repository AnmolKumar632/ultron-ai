"""Internet connectivity detection."""

from __future__ import annotations

import socket
import time
from dataclasses import asdict, dataclass
from typing import Callable, Iterable, Optional

import requests


@dataclass(frozen=True)
class ConnectivityStatus:
    status: str
    internet_available: bool
    dns_available: bool
    https_available: bool
    checked_endpoints: tuple[str, ...]
    error: Optional[str] = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def __getitem__(self, key: str) -> object:
        return getattr(self, key)


class ConnectivityChecker:
    """Check DNS and HTTPS connectivity with short-lived caching."""

    def __init__(
        self,
        timeout: float = 3.0,
        endpoints: Optional[Iterable[str]] = None,
        cache_seconds: float = 2.0,
        dns_resolver: Optional[Callable[[str], object]] = None,
        http_get: Optional[Callable[..., object]] = None,
    ) -> None:
        self.timeout = timeout
        self.endpoints = tuple(endpoints or (
            "https://www.google.com",
            "https://www.cloudflare.com",
        ))
        self.cache_seconds = cache_seconds
        self.dns_resolver = dns_resolver or socket.gethostbyname
        self.http_get = http_get or requests.get
        self._cached_status: Optional[ConnectivityStatus] = None
        self._cached_at = 0.0

    def check_dns(
        self,
        host: Optional[object] = None,
        hosts: Optional[Iterable[str]] = None,
    ) -> bool:
        """Resolve at least one supplied host without relying on ICMP ping."""
        if host is not None:
            dns_hosts = (host,) if isinstance(host, str) else tuple(host)
        else:
            dns_hosts = tuple(hosts or ("www.google.com", "cloudflare.com"))
        for host in dns_hosts:
            try:
                resolved = self.dns_resolver(host)
                if resolved:
                    return True
            except (socket.gaierror, socket.timeout, OSError):
                continue
        return False

    def check_https(self, endpoints: Optional[Iterable[str]] = None) -> bool:
        """Test HTTPS endpoints and accept success from any one endpoint."""
        test_endpoints = tuple(endpoints or self.endpoints)
        for endpoint in test_endpoints:
            if not endpoint.startswith("https://"):
                continue
            try:
                response = self.http_get(
                    endpoint,
                    timeout=self.timeout,
                    allow_redirects=True,
                )
                status_code = getattr(response, "status_code", 0)
                if 200 <= status_code < 400:
                    return True
            except (
                requests.exceptions.Timeout,
                requests.exceptions.SSLError,
                requests.exceptions.ConnectionError,
                requests.exceptions.RequestException,
            ):
                continue
            except (OSError, ValueError):
                continue
        return False

    def get_connectivity_status(self, force_refresh: bool = False) -> ConnectivityStatus:
        """Return detailed DNS and HTTPS connectivity status."""
        now = time.monotonic()
        if (
            not force_refresh
            and self._cached_status is not None
            and now - self._cached_at < self.cache_seconds
        ):
            return self._cached_status

        dns_available = self.check_dns()
        https_available = self.check_https() if dns_available else False

        if dns_available and https_available:
            status = "INTERNET_AVAILABLE"
            internet_available = True
            error = None
        elif not dns_available:
            status = "DNS_UNAVAILABLE"
            internet_available = False
            error = "DNS resolution failed"
        elif not https_available:
            status = "HTTPS_UNAVAILABLE"
            internet_available = False
            error = "HTTPS requests failed"
        else:
            status = "INTERNET_UNAVAILABLE"
            internet_available = False
            error = "Internet unavailable"

        result = ConnectivityStatus(
            status=status,
            internet_available=internet_available,
            dns_available=dns_available,
            https_available=https_available,
            checked_endpoints=self.endpoints,
            error=error,
        )
        self._cached_status = result
        self._cached_at = now
        return result

    def is_internet_available(self) -> bool:
        """Return whether internet connectivity is currently available."""
        return self.get_connectivity_status().internet_available
