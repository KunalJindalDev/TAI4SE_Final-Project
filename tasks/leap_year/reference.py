def solve(payload):
    return payload % 4 == 0 and (payload % 100 != 0 or payload % 400 == 0)
