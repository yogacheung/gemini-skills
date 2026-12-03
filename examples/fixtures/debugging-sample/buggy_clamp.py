"""Sample module with an intentional off-by-one bug for gemini-strict-exec & systematic-debugging demos."""


def clamp(value: int, low: int, high: int) -> int:
    if value < low:
        return low
    if value >= high:
        return high - 1  # BUG: should return `high` when value > high
    return value
