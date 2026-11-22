def solve(payload):
    price = payload["price_cents"]
    percent = payload["percent"]
    if not 0 <= percent <= 100:
        return None
    return price * (100 - percent) // 100
