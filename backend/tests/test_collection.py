from unittest.mock import Mock

import pytest

from app.catalog import SELECTORS
from app.collector import Blocked, Gate, extract, origin
from app.config import SHOP
from app.store import product


def test_parse():
    assert extract(product(0, 1), SELECTORS) == ("Sony WH-1000XM5", 32999, True)
    html = '<h1>Device</h1><meta class="price" content="USD $1,220.30"><span class="stock">OUT OF STOCK</span>'
    assert extract(html, SELECTORS) == ("Device", 122030, False)


@pytest.mark.parametrize("value", ["Free", "$1–5", "$1,50", "$12.999", "€10", "$0"])
def test_ambiguous(value):
    with pytest.raises(Blocked):
        extract(product(0, 1).replace("$329.99", value), SELECTORS)


@pytest.mark.parametrize(
    "path",
    [
        "https://example.com/p",
        SHOP + "@evil.example/x",
        SHOP + ".evil/x",
        SHOP + "/x#p",
        "file:///a",
    ],
)
def test_policy(path):
    with pytest.raises(ValueError):
        origin(path)


def test_denied_before_fetch():
    cache = Mock()
    cache.get.return_value = b"User-agent: *\nDisallow: /private\nCrawl-delay: 7\n"
    g = Gate(SHOP, cache)
    assert g.delay == 7
    with pytest.raises(Blocked, match="robots.txt"):
        g.get(SHOP + "/private/a")
    cache.lock.assert_not_called()


@pytest.mark.parametrize(
    "wall", ["CAPTCHA", "Verify you are human", '<input type="password">']
)
def test_challenge(wall):
    with pytest.raises(Blocked, match="challenge"):
        extract(product(0, 1) + wall, SELECTORS)
