VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def solve(payload):
    total = 0
    for index, symbol in enumerate(payload):
        value = VALUES[symbol]
        if index + 1 < len(payload) and VALUES[payload[index + 1]] > value:
            total -= value
        else:
            total += value
    return total
