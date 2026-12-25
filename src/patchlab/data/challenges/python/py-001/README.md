# PY-001 — Fix the calculator

The calculator's division function does not handle a zero divisor as intended.
Inspect `calculator.py` and change it so division by zero raises `ValueError`.
Valid division should continue to return the quotient.
