import time
import math
import re
from collections import deque
from threading import Lock

WINDOW_SECONDS = 60

LIMITS = {
    "upload": 10,
    "ask": 30,
    "train": 5,
    "clean": 15,
    "analytics": 60,
    "predict": 60,
    "inspect": 30,
    "column_meanings_read": 30,
    "column_meanings_write": 15
}

ROUTES = [
    (r"/api/dataset/upload", "upload"),
    (r"/api/dataset/[^/]+/ask", "ask"),
    (r"/api/dataset/[^/]+/clean", "clean"),
    (r"/api/dataset/[^/]+/ml/train", "train"),
    (r"/api/dataset/[^/]+/ml/predict", "predict"),
    (r"/api/dataset/[^/]+/ml/inspect", "inspect"),
    (
        r"/api/dataset/[^/]+/filtered-(?:analytics|scatter|trend)",
        "analytics"
    )
]


def identify_operation(method, path):
    method = method.upper()
    path = path.rstrip("/")

    if re.fullmatch(
        r"/api/dataset/[^/]+/column-meanings",
        path
    ):
        if method == "GET":
            return "column_meanings_read"

        if method == "POST":
            return "column_meanings_write"

        return None

    if method != "POST":
        return None

    for pattern, operation in ROUTES:
        if re.fullmatch(pattern, path):
            return operation

    return None


class RateLimiter:

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = Lock()
        self.history = {
            name: deque() for name in LIMITS
        }

    def check(self, operation):

        if operation not in LIMITS:
            return True, 0

        with self.lock:

            now = self.clock()
            history = self.history[operation]

            while history and history[0] <= now - WINDOW_SECONDS:
                history.popleft()

            if len(history) >= LIMITS[operation]:

                retry_after = max(
                    1,
                    math.ceil(
                        WINDOW_SECONDS - (now - history[0])
                    )
                )

                return False, retry_after

            history.append(now)

            return True, 0
