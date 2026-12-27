"""Shared security helpers for the backend."""
from __future__ import annotations

import hmac
import ipaddress
import re
import socket
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse


def require_configured_api_key(provided: str | None, expected: str | None) -> None:
    """Fail closed when a service API key is missing or does not match."""
    expected_key = (expected or "").strip()
    if not expected_key:
        raise ValueError("API key is not configured")
    if not constant_time_equals((provided or "").strip(), expected_key):
        raise PermissionError("Invalid or missing API key")


def constant_time_equals(left: str, right: str) -> bool:
    """Compare secrets without leaking length via early return on content."""
    left_b = (left or "").encode("utf-8")
    right_b = (right or "").encode("utf-8")
    if len(left_b) != len(right_b):
        hmac.compare_digest(left_b, left_b)
        return False
    return hmac.compare_digest(left_b, right_b)


def is_within_directory(path: Path, root: Path) -> bool:
    """Return True if resolved path stays inside resolved root."""
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def workspace_session_id(path: Path, workspace_root: Path) -> str | None:
    """Return the first path segment under workspace_root, used as session id."""
    try:
        relative = path.resolve().relative_to(workspace_root.resolve())
    except (OSError, ValueError):
        return None
    if not relative.parts:
        return None
    session_id = relative.parts[0]
    if session_id in {".", ".."}:
        return None
    return session_id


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


def validate_public_http_url(url: str, *, resolve_dns: bool = True) -> str:
    """Allow only http(s) URLs that do not target private or local networks."""
    raw = (url or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are allowed")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("URL host is required")
    if host in _BLOCKED_HOSTS or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("URL host is not allowed")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and _is_blocked_ip(ip):
        raise ValueError("URL host is not allowed")

    if resolve_dns and ip is None:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise ValueError("URL host could not be resolved") from exc
        for info in infos:
            addr = info[4][0]
            try:
                resolved = ipaddress.ip_address(addr)
            except ValueError:
                continue
            if _is_blocked_ip(resolved):
                raise ValueError("URL host resolves to a blocked address")
    return raw


def validate_public_http_urls(urls: Iterable[str], *, resolve_dns: bool = True) -> list[str]:
    return [validate_public_http_url(url, resolve_dns=resolve_dns) for url in urls]


_BLOCKED_MODEL_HOSTS = {
    "localhost",
    "metadata",
    "metadata.google.internal",
    "mongo",
    "redis",
    "backend",
    "sandbox",
    "websearch",
    "searxng",
    "scheduler_api",
    "frontend",
    "celery_worker",
    "celery_beat",
}


_LARK_BIND_CODE_RE = re.compile(r"^[A-Fa-f0-9]{8}$")


def normalize_lark_bind_code(raw_user_input: str) -> str:
    """Accept an 8-char hex bind code, optionally wrapped as /bind_lark <code>."""
    user_input = (raw_user_input or "").strip().strip("`")
    if user_input.lower().startswith("/bind_lark "):
        user_input = user_input.split(None, 1)[1].strip()
    if not _LARK_BIND_CODE_RE.match(user_input):
        raise ValueError("请输入飞书机器人返回的 8 位绑定码")
    return user_input.lower()


def share_token_matches(expected: str | None, provided: str | None) -> bool:
    expected_token = (expected or "").strip()
    provided_token = (provided or "").strip()
    if not expected_token or not provided_token:
        return False
    return constant_time_equals(expected_token, provided_token)


def validate_model_base_url(url: str | None) -> str | None:
    """Allow public or LAN model endpoints, but block loopback, metadata, and compose service hosts."""
    if url is None:
        return None
    raw = url.strip()
    if not raw:
        return None
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Model base URL must use http or https")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("Model base URL host is required")
    if host in _BLOCKED_MODEL_HOSTS or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Model base URL host is not allowed")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and (
        ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    ):
        raise ValueError("Model base URL host is not allowed")
    return raw
