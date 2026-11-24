import re

LIMIT = 10 ** 18


class _Invalid(Exception):
    pass


def _check(value):
    if abs(value) > LIMIT:
        raise _Invalid
    return value


def _tokenize(text):
    tokens = re.findall(r"[0-9]+|[-+*/^()]", text)
    if "".join(tokens) != text:
        raise _Invalid
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        token = self.peek()
        if token is None or (expected is not None and token != expected):
            raise _Invalid
        self.pos += 1
        return token

    def expr(self):
        value = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()
            right = self.term()
            value = _check(value + right) if op == "+" else _check(value - right)
        return value

    def term(self):
        value = self.unary()
        while self.peek() in ("*", "/"):
            op = self.take()
            right = self.unary()
            if op == "*":
                value = _check(value * right)
            else:
                if right == 0:
                    raise _Invalid
                quotient = abs(value) // abs(right)
                value = quotient if (value < 0) == (right < 0) else -quotient
        return value

    def unary(self):
        if self.peek() == "-":
            self.take()
            return -self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == "^":
            self.take()
            exponent = self.power()
            if exponent < 0 or (abs(base) > 1 and exponent > 60):
                raise _Invalid
            return _check(base ** exponent)
        return base

    def atom(self):
        token = self.peek()
        if token == "(":
            self.take("(")
            value = self.expr()
            self.take(")")
            return value
        if token is None or not token.isdigit():
            raise _Invalid
        self.take()
        return _check(int(token))


def solve(payload):
    text = "".join(payload.split())
    try:
        parser = _Parser(_tokenize(text))
        value = parser.expr()
        if parser.peek() is not None:
            return None
        return value
    except _Invalid:
        return None
