"""Trusted checks for handling malformed inventory rows."""

from pathlib import Path


def test_skips_invalid_rows(tmp_path: Path) -> None:
    from inventory import read_inventory

    source = tmp_path / "inventory.csv"
    source.write_text(
        "Apple,2\nmissing\nExtra,3,other\n,4\n  ,1\nBad,no\nZero,0\n"
        'Negative,-2\n"Pear, green",5\nBanana, 3 \n',
        encoding="utf-8",
    )
    assert read_inventory(source) == [("Apple", 2), ("Pear, green", 5), ("Banana", 3)]


def test_empty_file(tmp_path: Path) -> None:
    from inventory import read_inventory

    source = tmp_path / "empty.csv"
    source.write_text("", encoding="utf-8")
    assert read_inventory(source) == []
