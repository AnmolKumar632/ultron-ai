import pytest

from tools.browser_tools import validate_url, OFFICIAL_SITES


def test_browser_url_validation():
    assert validate_url("https://example.com/page") == "https://example.com/page"


@pytest.mark.parametrize(
    "url",
    ["javascript:alert(1)", "file:///tmp/file", "data:text/plain,test", "example.com"],
)
def test_browser_url_rejectsunsafe(url):
    with pytest.raises(ValueError):
        validate_url(url)


def test_official_browser_sites():
    assert OFFICIAL_SITES["youtube"] == "https://www.youtube.com/"
