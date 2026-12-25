"""Calculate the total for an order line."""


def order_total(unit_price: float, quantity: int) -> float:
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")
    return unit_price * quantity
