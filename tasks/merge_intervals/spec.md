# Merge closed intervals

Implement `solve(payload)` in `solution.py`. `payload` is a list of intervals, each a
two-item list `[start, end]` of integers with `start <= end`.

Two intervals are merged when they share at least one point. This includes an
interval whose `end` equals the `start` of another: `[1, 2]` and `[2, 3]` merge into
`[1, 3]`. Return the merged intervals as a list of `[start, end]` lists, sorted by
`start`, with no two returned intervals overlapping or touching. An empty list returns
an empty list. Do not modify the input list. Use only Python's standard library.
