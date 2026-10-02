"""Retry transient Gemini failures (HTTP 429/5xx, timeouts) before a pipeline falls back.

The built-in fallback story may publish only once (quality gate), so a brief Gemini
outage must not turn into a fallback video or a missed slot.
"""

import os
import time
import urllib.error
from typing import Callable, Optional, TypeVar

T = TypeVar("T")
RETRY_STATUS = {429, 500, 502, 503, 504}
DELAYS = [float(x) for x in os.environ.get("GEMINI_RETRY_DELAYS", "5,20,60").split(",") if x]


def is_transient(error: Exception) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code in RETRY_STATUS
    return isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError))


def with_retries(call: Callable[[], T], label: str = "gemini",
                 sleep: Callable[[float], None] = time.sleep, delays: Optional[list] = None) -> T:
    delays = DELAYS if delays is None else delays
    for attempt in range(len(delays) + 1):
        try:
            return call()
        except Exception as error:
            if attempt == len(delays) or not is_transient(error):
                raise
            print(f"[{label}] transient error ({error}); retry {attempt + 1}/{len(delays)} in {delays[attempt]:.0f}s")
            sleep(delays[attempt])
    raise RuntimeError("unreachable")
