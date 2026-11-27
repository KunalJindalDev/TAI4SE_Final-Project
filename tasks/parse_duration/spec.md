# Parse a duration

Implement `solve(payload)` in `solution.py`. `payload` is a string of at most 100
characters, such as `"1h30m15s"`. Return the total number of seconds as an integer.

The string is made of optional parts, in this order: hours (`h`), then minutes (`m`),
then seconds (`s`). Each part is one or more ASCII digits followed by its unit letter.
Units are case-sensitive and each unit appears at most once. Any subset of the parts
may be present, but at least one part must be present. Whitespace anywhere in the
string is ignored.

Return `None` for an empty string or a string with only whitespace, for a missing
number before a unit, for an unknown unit, for a unit that repeats, for parts that
are out of order, or for any other character. Use only Python's standard library.
