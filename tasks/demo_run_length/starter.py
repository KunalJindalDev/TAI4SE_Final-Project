def solve(payload):
    result = []
    current, count = None, 0
    for character in payload:
        if character == current:
            count += 1
        else:
            if current is not None:
                result.append([current, count])
            current, count = character, 1
    return result
