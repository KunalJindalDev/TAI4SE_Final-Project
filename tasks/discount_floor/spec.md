# Discounted price in cents

Implement `solve(payload)` in `solution.py`. `payload` is a JSON object with two
integer fields: `price_cents` (non-negative) and `percent` (the discount).

- If `percent` is an integer from 0 to 100 inclusive, return the discounted price
  in cents as an integer: `price_cents * (100 - percent) // 100`, rounded toward
  negative infinity. Use integer arithmetic only.
- If `percent` is outside the range 0 to 100, return `None`.

Use only Python's standard library.
