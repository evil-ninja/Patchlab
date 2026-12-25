"""Read valid inventory records from a CSV file."""

import csv
from pathlib import Path


def read_inventory(path: Path) -> list[tuple[str, int]]:
    records = []
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.reader(source):
            if len(row) != 2 or not row[0].strip():
                continue
            try:
                quantity = int(row[1])
            except ValueError:
                continue
            if quantity > 0:
                records.append((row[0].strip(), quantity))
    return records
