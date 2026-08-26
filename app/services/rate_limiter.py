import time
from collections import defaultdict
from typing import Dict, List, Tuple
from app.config import settings

class SlidingWindowRateLimiter:
    def __init__(self, limit_per_minute: int = None):
        self.limit = limit_per_minute or settings.RATE_LIMIT_PER_MINUTE
        # Map: key -> List[timestamp]
        self._requests: Dict[str, List[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> Tuple[bool, int]:
        """
        Check if request for key is allowed under rate limit.
        Returns: (is_allowed: bool, remaining_requests: int)
        """
        now = time.time()
        window_start = now - 60.0

        # Filter out timestamps older than 60 seconds
        self._requests[key] = [ts for ts in self._requests[key] if ts > window_start]

        current_count = len(self._requests[key])
        if current_count >= self.limit:
            return False, 0

        self._requests[key].append(now)
        remaining = self.limit - (current_count + 1)
        return True, remaining

    def clear(self):
        """Reset rate limiter state (useful for tests)"""
        self._requests.clear()

# Global instance for public API endpoints
rate_limiter = SlidingWindowRateLimiter()
