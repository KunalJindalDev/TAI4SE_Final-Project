# Integer expression evaluator

Implement `solve(payload)` in `solution.py`. `payload` is a string of at most 100
characters containing an integer arithmetic expression. Return its integer value.

Supported: non-negative decimal integers, `+`, `-`, `*`, `/`, `^`, parentheses, and
unary minus. Whitespace anywhere is ignored.

Precedence from tightest to loosest:
1. parentheses
2. `^` (exponentiation), which is right-associative: `2^3^2` is `2^(3^2)`
3. unary minus. It applies to the power that follows it, so `-2^2` is `-(2^2)`
4. `*` and `/`, left-associative
5. `+` and `-`, left-associative

`/` is integer division. The quotient is rounded toward zero, never toward negative
infinity. For example, `7/2` is `3`.

Every number in the expression, and every intermediate result, must have an absolute
value of at most 10^18. Unary minus may repeat. An exponent expression must evaluate to a non-negative integer. Return `None` for a value
outside that limit, division by zero, a negative exponent, a malformed expression
(including a dangling operator or unbalanced parentheses), or any character outside
the list above. Use only Python's standard library.
