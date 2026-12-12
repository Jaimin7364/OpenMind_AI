
import time
import threading
from urllib.parse import urlsplit

from backend.crawler.robots import get_crawl_delay


LAST_REQUEST = {}
LOCK = threading.Lock()

DEFAULT_DELAY = 1.0
MAX_DELAY = 30.0


def wait_before_request(url: str):
    """Ensure requests to each domain are spaced apart."""

    hostname = urlsplit(url).hostname

    if not hostname:
        return

    delay = get_crawl_delay(url)

    # Keep a safe upper limit
    delay = max(DEFAULT_DELAY, min(delay, MAX_DELAY))

    with LOCK:
        current_time = time.monotonic()
        previous_time = LAST_REQUEST.get(hostname, 0)

        wait_time = delay - (current_time - previous_time)

        if wait_time > 0:
            time.sleep(wait_time)

        LAST_REQUEST[hostname] = time.monotonic()
