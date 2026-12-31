"""Trusted checks for price cache updates."""

import pytest


def test_updates_are_visible_after_cached_reads() -> None:
    from price_cache import PriceCache

    cache = PriceCache({"apple": 2.0, "pear": 3.0})
    assert cache.get_price("apple") == 2.0
    assert cache.get_price("apple") == 2.0
    assert cache.get_price("pear") == 3.0
    cache.set_price("apple", 4.0)
    assert cache.get_price("apple") == 4.0
    assert cache.get_price("apple") == 4.0
    assert cache.get_price("pear") == 3.0
    cache.set_price("apple", 5.0)
    assert cache.get_price("apple") == 5.0
    cache.set_price("pear", 0.0)
    assert cache.get_price("pear") == 0.0
    assert cache.get_price("apple") == 5.0


def test_unknown_product() -> None:
    from price_cache import PriceCache

    cache = PriceCache({})
    with pytest.raises(KeyError):
        cache.get_price("missing")
