"""A cache of product prices."""


class PriceCache:
    def __init__(self, prices: dict[str, float]) -> None:
        self._prices = prices.copy()
        self._cache: dict[str, float] = {}

    def get_price(self, product: str) -> float:
        if product not in self._cache:
            self._cache[product] = self._prices[product]
        return self._cache[product]

    def set_price(self, product: str, price: float) -> None:
        self._prices[product] = price
        self._cache.pop(product, None)
