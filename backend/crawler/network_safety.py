
import socket
import ipaddress


def is_public_host(hostname: str) -> bool:
    """
    Check that a hostname resolves only to globally routable IP addresses.
    Reject private, loopback, link-local and reserved addresses.
    """
    if not hostname:
        return False

    try:
        addresses = socket.getaddrinfo(
            hostname,
            None,
            type=socket.SOCK_STREAM
        )

        if not addresses:
            return False

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except (socket.gaierror, ValueError, OSError):
        return False
