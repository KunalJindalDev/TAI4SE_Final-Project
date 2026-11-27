import re


def solve(payload):
    text = "".join(payload.split())
    tokens = re.findall(r"[0-9]+|[-+*/^]", text)
    value = int(tokens[0])
    i = 1
    while i < len(tokens):
        op, number = tokens[i], int(tokens[i + 1])
        if op == "+":
            value += number
        elif op == "-":
            value -= number
        elif op == "*":
            value *= number
        elif op == "/":
            value = value // number
        elif op == "^":
            value = value ** number
        i += 2
    return value
