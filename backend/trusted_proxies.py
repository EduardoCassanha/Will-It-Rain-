"""Networks allowed to set the client IP via the cf-connecting-ip header.

Defaults to Cloudflare's published ranges (https://www.cloudflare.com/ips/,
retrieved 2026-12-06). Override with TRUSTED_PROXY_CIDRS, a comma-separated
list of CIDRs, if the ranges change or another proxy sits in front of the API.
"""
import ipaddress
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

CLOUDFLARE_CIDRS = (
    # IPv4
    "173.245.48.0/20",
    "103.21.244.0/22",
    "103.22.200.0/22",
    "103.31.4.0/22",
    "141.101.64.0/18",
    "108.162.192.0/18",
    "190.93.240.0/20",
    "188.114.96.0/20",
    "197.234.240.0/22",
    "198.41.128.0/17",
    "162.158.0.0/15",
    "104.16.0.0/13",
    "104.24.0.0/14",
    "172.64.0.0/13",
    "131.0.72.0/22",
    # IPv6
    "2400:cb00::/32",
    "2606:4700::/32",
    "2803:f800::/32",
    "2405:b500::/32",
    "2405:8100::/32",
    "2a06:98c0::/29",
    "2c0f:f248::/32",
)

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def parse_cidrs(raw: Optional[str]) -> tuple[Network, ...]:
    if not raw or not raw.strip():
        cidrs = CLOUDFLARE_CIDRS
    else:
        cidrs = tuple(c.strip() for c in raw.split(",") if c.strip())
    return tuple(ipaddress.ip_network(c, strict=False) for c in cidrs)


TRUSTED_PROXY_NETWORKS = parse_cidrs(os.getenv("TRUSTED_PROXY_CIDRS"))


def is_trusted_proxy(host: Optional[str], networks: tuple[Network, ...] = None) -> bool:
    if not host:
        return False
    if networks is None:
        networks = TRUSTED_PROXY_NETWORKS
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    # Unwrap IPv4-mapped IPv6 addresses (::ffff:1.2.3.4) seen on dual-stack sockets
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return any(ip in net for net in networks if ip.version == net.version)
