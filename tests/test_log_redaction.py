import asyncio
import contextlib
import logging
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from backend import geocoding, route, weather

ADDRESS = "Rua Secreta 123, Sao Paulo"
PLACE = "Rua Secreta, Bairro Privado, Sao Paulo, Brasil"


def response(status, payload):
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = payload
    if status >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError("err", request=MagicMock(), response=resp)
    return resp


def assert_not_logged(caplog, *secrets):
    text = caplog.text
    assert caplog.records, "expected log output"
    for secret in secrets:
        assert secret not in text


@pytest.fixture(autouse=True)
def tokens(monkeypatch):
    monkeypatch.setattr(geocoding, "LIQ_TOKEN", "test-token")
    monkeypatch.setattr(route, "ORS_API_KEY", "test-key")


@pytest.mark.parametrize("resp", [
    response(200, [{"display_name": PLACE, "lat": "1", "lon": "2"}]),
    response(200, []),
    response(429, None),
    response(500, None),
])
def test_geocoding_logs_do_not_contain_address(caplog, resp):
    caplog.set_level(logging.INFO)
    with patch.object(geocoding.http_client, "get", new=AsyncMock(return_value=resp)):
        # A busy or failing LocationIQ raises GeocodingUnavailable; the logs still matter
        with contextlib.suppress(geocoding.GeocodingUnavailable):
            asyncio.run(geocoding.get_coordinates(ADDRESS))
    assert_not_logged(caplog, ADDRESS, PLACE)
    assert f"len={len(ADDRESS)}" in caplog.text


@pytest.mark.parametrize("payload", [
    {"features": []},
    {"features": [{"geometry": {}, "properties": {}}]},
])
def test_route_logs_do_not_contain_place_names(caplog, payload):
    caplog.set_level(logging.INFO)
    origin = {"name": PLACE, "lat": 1.0, "lon": 2.0}
    destination = {"name": "Avenida Particular 9, Campinas", "lat": 3.0, "lon": 4.0}
    with patch.object(route.http_client, "get", new=AsyncMock(return_value=response(200, payload))):
        assert asyncio.run(route.get_route(origin, destination)) is None
    assert_not_logged(caplog, PLACE, destination["name"])


def test_weather_logs_do_not_contain_coordinates(caplog):
    caplog.set_level(logging.INFO)
    points = [
        {"lat": -22.9068, "lon": -43.1729, "estimated_minutes": 0},
        {"lat": -23.5505, "lon": -46.6333, "estimated_minutes": 60},
    ]
    times = ["2027-03-04T10:00", "2027-03-04T11:00"]
    complete = {"hourly": {"time": times, "precipitation_probability": [0, 0], "precipitation": [0.0, 0.0]}}
    # The second point comes back without hourly data, which is logged
    with patch.object(weather.http_client, "get", new=AsyncMock(return_value=response(200, [complete, {}]))):
        asyncio.run(weather.get_route_forecast(points, "2027-03-04T10:00:00+00:00", suggest=False))
    assert "Incomplete data for point 1" in caplog.text
    assert_not_logged(caplog, "-23.5505", "-46.6333", "-22.9068", "-43.1729")
