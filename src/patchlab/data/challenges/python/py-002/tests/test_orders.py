"""Trusted checks for order quantity validation."""

import pytest


def test_valid_quantities() -> None:
    from orders import order_total

    assert order_total(2.5, 4) == 10
    assert order_total(3, 1) == 3


@pytest.mark.parametrize("quantity", [0, -1, 1.5, 2.0, "2", None, True, False])
def test_invalid_quantities(quantity: object) -> None:
    from orders import order_total

    with pytest.raises(ValueError):
        order_total(2.5, quantity)
