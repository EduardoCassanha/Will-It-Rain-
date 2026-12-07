from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from backend.main import app, get_real_ip, limiter
from backend.trusted_proxies import is_trusted_proxy, parse_cidrs

CLOUDFLARE_PEER = "172.70.1.1"  # inside 172.64.0.0/13
DIRECT_PEER = "203.0.113.7"     # TEST-NET-3, not Cloudflare


def make_request(peer, headers=None):
    raw_headers = [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": raw_headers,
        "client": (peer, 12345) if peer else None,
    })


@pytest.mark.parametrize("host,expected", [
    ("173.245.48.1", True),
    ("104.16.0.1", True),
    ("2606:4700::1", True),
    ("::ffff:172.70.1.1", True),
    ("203.0.113.7", False),
    ("127.0.0.1", False),
    ("2001:db8::1", False),
    ("not-an-ip", False),
    ("", False),
    (None, False),
])
def test_is_trusted_proxy_defaults(host, expected):
    assert is_trusted_proxy(host) is expected


def test_parse_cidrs_from_env_value():
    networks = parse_cidrs("10.0.0.0/8, 2001:db8::/32")
    assert is_trusted_proxy("10.1.2.3", networks)
    assert is_trusted_proxy("2001:db8::5", networks)
    assert not is_trusted_proxy("173.245.48.1", networks)


def test_cf_header_honoured_from_cloudflare_peer():
    request = make_request(CLOUDFLARE_PEER, {"cf-connecting-ip": "198.51.100.10"})
    assert get_real_ip(request) == "198.51.100.10"


def test_cf_header_ignored_from_direct_peer():
    request = make_request(DIRECT_PEER, {"cf-connecting-ip": "198.51.100.10"})
    assert get_real_ip(request) == DIRECT_PEER


def test_cloudflare_peer_without_header_uses_peer():
    assert get_real_ip(make_request(CLOUDFLARE_PEER)) == CLOUDFLARE_PEER


@pytest.fixture
def enabled_limiter():
    limiter.reset()
    limiter.enabled = True
    yield
    limiter.reset()
    limiter.enabled = False


@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_coordinates", new_callable=AsyncMock)
def test_spoofed_header_cannot_bypass_limit(mock_coords, mock_route, mock_weather, enabled_limiter):
    mock_coords.return_value = {"name": "A", "lat": 0.0, "lon": 0.0}
    mock_route.return_value = {"points": [{"lat": 0.0, "lon": 0.0, "estimated_minutes": 0}], "geometry": []}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    mock_weather.return_value = {
        "weather": [{"precipitation_probability": 0, "precipitation_mm": 0, "lat": 0.0, "lon": 0.0, "time": now}],
        "best_departure": None,
    }

    client = TestClient(app, client=(DIRECT_PEER, 50000))
    body = {"origin": "A", "destination": "B"}
    statuses = [
        client.post("/check-rain", json=body, headers={"cf-connecting-ip": f"198.51.100.{i}"}).status_code
        for i in range(11)
    ]
    assert statuses[:10] == [200] * 10
    assert statuses[10] == 429
