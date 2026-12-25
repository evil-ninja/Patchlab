"""Read inventory records from a CSV file."""

import csv
from pathlib import Path


def read_inventory(path: Path) -> list[tuple[str, int]]:
    records = []
    with path.open(encoding="utf-8", newline="") as source:
        for name, quantity in csv.reader(source):
            records.append((name.strip(), int(quantity)))
    return records
