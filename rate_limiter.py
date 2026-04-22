import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, cooldown_seconds: int = 45):
        self.cooldown = cooldown_seconds
        self._last_used: dict[int, float] = defaultdict(float)

    def can_use(self, user_id: int) -> bool:
        return (time.time() - self._last_used[user_id]) >= self.cooldown

    def record_use(self, user_id: int):
        self._last_used[user_id] = time.time()

    def seconds_remaining(self, user_id: int) -> int:
        elapsed = time.time() - self._last_used[user_id]
        return max(0, int(self.cooldown - elapsed))