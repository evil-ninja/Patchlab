"""Shipping charges for an order."""


def shipping_cost(order_total: float) -> float:
    return 0.0 if order_total > 50 else 5.0
