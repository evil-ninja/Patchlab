# PY-003 — Repair a CSV reader

`read_inventory` reads rows containing a product name and a positive integer
quantity. It currently fails on malformed rows. Skip rows with missing or extra
columns, blank names, or invalid quantities. Preserve valid records.
