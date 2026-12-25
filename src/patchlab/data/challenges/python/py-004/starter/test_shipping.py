"""Existing shipping behaviour tests."""

from shipping import shipping_cost


def test_small_order_pays_shipping() -> None:
    assert shipping_cost(20) == 5.0
