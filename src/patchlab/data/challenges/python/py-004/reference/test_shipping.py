"""Regression tests for shipping charges."""

from shipping import shipping_cost


def test_small_order_pays_shipping() -> None:
    assert shipping_cost(20) == 5.0


def test_order_at_free_shipping_boundary() -> None:
    assert shipping_cost(50) == 0.0
