"""Trusted checks for calculator division."""

import pytest


def test_valid_division() -> None:
    from calculator import divide

    assert divide(9, 2) == 4.5
    assert divide(-6, 3) == -2


def test_zero_divisor_raises_value_error() -> None:
    from calculator import divide

    with pytest.raises(ValueError):
        divide(5, 0)


def test_addition_still_works() -> None:
    from calculator import add

    assert add(2, 3) == 5
