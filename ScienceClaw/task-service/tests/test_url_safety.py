import pytest

from app.core.url_safety import validate_webhook_url


@pytest.mark.parametrize(
    "url",
    [
        "http://open.feishu.cn/hook",
        "https://127.0.0.1/hook",
        "https://localhost/hook",
        "https://192.168.1.8/hook",
        "https://10.0.0.2/hook",
    ],
)
def test_webhook_url_rejects_unsafe_targets(url: str):
    with pytest.raises(ValueError):
        validate_webhook_url(url, resolve_dns=False)


def test_webhook_url_accepts_public_https():
    url = "https://open.feishu.cn/open-apis/bot/v2/hook/abc"
    assert validate_webhook_url(url, resolve_dns=False) == url
