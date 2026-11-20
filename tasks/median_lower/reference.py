def solve(payload):
    values = sorted(payload)
    return values[(len(values) - 1) // 2]
