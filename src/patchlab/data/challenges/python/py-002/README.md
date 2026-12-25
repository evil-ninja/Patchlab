# PY-002 — Validate order quantities

`order_total` currently accepts invalid quantities. Update it to raise
`ValueError` unless the quantity is a positive integer. Booleans are invalid
quantities. Preserve the total calculation for valid orders.
