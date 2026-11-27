import re


def solve(payload):
    text = "".join(payload.split())
    total = 0
    for number, unit in re.findall(r"([0-9]+)([hms])", text):
        total += int(number) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total
