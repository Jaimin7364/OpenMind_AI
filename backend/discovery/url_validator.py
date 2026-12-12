
from urllib.parse import urlsplit
import ipaddress


BLOCKED_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
}


def is_valid_url(url: str) -> bool:
    """
    Check whether a URL is syntactically safe
    for public HTTP/HTTPS web discovery.
    """

    if not isinstance(url, str) or not url:
        return False

    try:
        parsed = urlsplit(url.strip())

        # Only HTTP and HTTPS are allowed
        if parsed.scheme.lower() not in ("http", "https"):
            return False

        # Hostname must exist
        hostname = parsed.hostname

        if not hostname:
            return False

        hostname = hostname.lower().rstrip(".")

        # Reject credentials inside URLs
        if parsed.username or parsed.password:
            return False

        # Reject localhost and local hostnames
        if hostname in BLOCKED_HOSTS:
            return False

        if hostname.endswith(".localhost"):
            return False

        if hostname.endswith(".local"):
            return False

        # Reject private, loopback and reserved IP addresses
        try:
            ip = ipaddress.ip_address(hostname)

            if not ip.is_global:
                return False

        except ValueError:
            # Hostname is a domain rather than an IP
            if "." not in hostname:
                return False

        # Allow standard web ports only
        port = parsed.port

        if port is not None and port not in (80, 443):
            return False

        return True

    except ValueError:
        return False
