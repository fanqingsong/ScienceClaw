import pytest

from url_safety import validate_public_http_url, validate_public_http_urls


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "https://localhost/x",
        "http://10.1.2.3/internal",
        "http://192.168.0.9/",
        "http://169.254.169.254/",
        "gopher://example.com",
    ],
)
def test_rejects_private_or_non_http_urls(url: str):
    with pytest.raises(ValueError):
        validate_public_http_url(url, resolve_dns=False)


def test_accepts_public_url_without_dns():
    assert validate_public_http_urls(["https://example.com"], resolve_dns=False) == ["https://example.com"]
