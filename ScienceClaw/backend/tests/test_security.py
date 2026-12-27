import hmac
from pathlib import Path

import pytest

from backend.security import (
    constant_time_equals,
    is_within_directory,
    normalize_lark_bind_code,
    share_token_matches,
    validate_model_base_url,
    validate_public_http_url,
    workspace_session_id,
)


def test_constant_time_equals_matches_and_rejects():
    assert constant_time_equals("abc", "abc")
    assert not constant_time_equals("abc", "abd")
    assert not constant_time_equals("abc", "ab")
    assert hmac.compare_digest(b"abc", b"abc")


def test_is_within_directory_blocks_traversal(tmp_path: Path):
    root = tmp_path / "workspace"
    root.mkdir()
    inside = root / "session" / "file.txt"
    inside.parent.mkdir()
    inside.write_text("ok", encoding="utf-8")
    outside = tmp_path / "secret.txt"
    outside.write_text("nope", encoding="utf-8")

    assert is_within_directory(inside, root)
    assert not is_within_directory(outside, root)
    assert not is_within_directory(root / ".." / "secret.txt", root)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/admin",
        "http://localhost:8000",
        "http://192.168.1.10/status",
        "http://10.0.0.8/",
        "http://169.254.169.254/latest/meta-data",
        "file:///etc/passwd",
        "ftp://example.com/file",
    ],
)
def test_validate_public_http_url_rejects_unsafe_targets(url: str):
    with pytest.raises(ValueError):
        validate_public_http_url(url, resolve_dns=False)


def test_validate_public_http_url_accepts_public_https():
    assert validate_public_http_url("https://example.com/path", resolve_dns=False) == "https://example.com/path"


def test_workspace_session_id_extracts_first_segment(tmp_path: Path):
    root = tmp_path / "home"
    nested = root / "sess-1" / "out" / "a.txt"
    nested.parent.mkdir(parents=True)
    nested.write_text("ok", encoding="utf-8")
    assert workspace_session_id(nested, root) == "sess-1"
    assert workspace_session_id(root, root) is None
    assert workspace_session_id(tmp_path / "other.txt", root) is None


def test_validate_model_base_url_blocks_internal_targets():
    assert validate_model_base_url("https://api.deepseek.com/v1") == "https://api.deepseek.com/v1"
    assert validate_model_base_url("http://192.168.1.20:11434/v1") == "http://192.168.1.20:11434/v1"
    for url in ("http://127.0.0.1:8000", "http://localhost:11434", "http://sandbox:8080", "http://169.254.169.254/"):
        with pytest.raises(ValueError):
            validate_model_base_url(url)


def test_normalize_lark_bind_code_accepts_hex_and_command():
    assert normalize_lark_bind_code("A1B2C3D4") == "a1b2c3d4"
    assert normalize_lark_bind_code("/bind_lark a1b2c3d4") == "a1b2c3d4"


def test_normalize_lark_bind_code_rejects_open_id():
    with pytest.raises(ValueError):
        normalize_lark_bind_code("ou_attacker")


def test_share_token_matches_requires_exact_secret():
    assert share_token_matches("share-secret", "share-secret")
    assert not share_token_matches("share-secret", "other-secret")
    assert not share_token_matches("", "share-secret")
    assert not share_token_matches("share-secret", "")


def test_workspace_session_id_rejects_parent_escape(tmp_path: Path):
    root = tmp_path / "home"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("nope", encoding="utf-8")
    assert workspace_session_id(outside, root) is None
