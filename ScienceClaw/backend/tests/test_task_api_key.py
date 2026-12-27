import pytest

from backend.security import require_configured_api_key


def test_task_api_key_required():
    with pytest.raises(ValueError):
        require_configured_api_key("anything", "")


def test_task_api_key_rejects_mismatch():
    with pytest.raises(PermissionError):
        require_configured_api_key("wrong", "secret-key")


def test_task_api_key_accepts_match():
    require_configured_api_key("secret-key", "secret-key")
