def solve(payload):
    result = []
    for character in payload:
        if result and result[-1][0] == character:
            result[-1][1] += 1
        else:
            result.append([character, 1])
    return result
