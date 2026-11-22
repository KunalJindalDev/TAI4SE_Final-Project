def solve(payload):
    price = payload["price_cents"]
    percent = payload["percent"]
    return round(price * (100 - percent) / 100)
