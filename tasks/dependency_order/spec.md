# Dependency order

Implement `solve(payload)` in `solution.py`. `payload` is a JSON object with two
fields: `nodes`, a list of distinct strings, and `edges`, a list of two-item lists
`[a, b]` of strings. An edge `[a, b]` means `a` must come before `b`.

Return a list containing every node exactly once, in an order that respects every edge.
Among the nodes that are available at each step, always choose the one that comes
first in lexicographic (alphabetical) order.

Return `None` if any of these hold: the edges contain a cycle, an edge contains a node
that is not in `nodes`, or an edge starts and ends at the same node (a self-loop).
An empty `nodes` list returns an empty list, unless `edges` is not empty; in that case the unknown-node rule applies and the result is `None`. Use only Python's standard library.
