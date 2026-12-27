"""Webhook URL validation to reduce SSRF risk."""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

_BLOCKED_HOSTS = {
    "localhost",
    "metadata.google.internal",
    "metadata",
}


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_webhook_url(url: str, *, resolve_dns: bool = True) -> str:
    raw = (url or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme != "https":
        raise ValueError("Webhook URL must use https")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("Webhook URL host is required")
    if host in _BLOCKED_HOSTS or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Webhook URL host is not allowed")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and _is_blocked_ip(ip):
        raise ValueError("Webhook URL host is not allowed")

    if resolve_dns and ip is None:
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443)
        except socket.gaierror as exc:
            raise ValueError("Webhook URL host could not be resolved") from exc
        for info in infos:
            addr = info[4][0]
            try:
                resolved = ipaddress.ip_address(addr)
            except ValueError:
                continue
            if _is_blocked_ip(resolved):
                raise ValueError("Webhook URL host resolves to a blocked address")
    return raw
