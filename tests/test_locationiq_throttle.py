import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend import geocoding
from backend.main import app

client = TestClient(app)


def _response(status, payload=None):
    response = MagicMock(status_code=status)
    response.json.return_value = payload if payload is not None else []
    return response


FOUND = [{"display_name": "Campinas, São Paulo, Brazil", "lat": "-22.9", "lon": "-47.06",
          "matchquality": {"matchcode": "exact"}, "address": {"city": "Campinas", "state": "São Paulo"}}]


def test_throttle_spaces_concurrent_requests():
    throttle = geocoding._Throttle(interval=0.05)

    async def run():
        start = time.monotonic()
        stamps = []

        async def one():
            await throttle.acquire(max_wait=1)
            stamps.append(time.monotonic() - start)

        await asyncio.gather(*(one() for _ in range(3)))
        return sorted(stamps)

    stamps = asyncio.run(run())
    assert stamps[1] - stamps[0] >= 0.045 and stamps[2] - stamps[1] >= 0.045


def test_throttle_gives_up_instead_of_waiting_too_long():
    throttle = geocoding._Throttle(interval=10)

    async def run():
        assert await throttle.acquire(max_wait=1)       # takes the free slot
        return await throttle.acquire(max_wait=1)        # next slot is 10 s away

    assert asyncio.run(run()) is False


def test_search_retries_once_after_rate_limit():
    mock_get = AsyncMock(side_effect=[_response(429), _response(200, FOUND)])
    with patch("backend.geocoding.LIQ_TOKEN", "k"), patch("backend.geocoding.http_client.get", mock_get):
        location = asyncio.run(geocoding.get_coordinates("Campinas"))
    assert location["label"] == "Campinas, São Paulo"
    assert mock_get.call_count == 2


def test_persistent_rate_limit_is_unavailable_not_not_found():
    mock_get = AsyncMock(return_value=_response(429))
    with patch("backend.geocoding.LIQ_TOKEN", "k"), patch("backend.geocoding.http_client.get", mock_get):
        with pytest.raises(geocoding.GeocodingUnavailable):
            asyncio.run(geocoding.get_coordinates("Campinas"))


def test_autocomplete_skips_when_queue_is_busy():
    busy = geocoding._Throttle(interval=10)
    asyncio.run(busy.acquire(max_wait=1))
    mock_get = AsyncMock()
    with patch("backend.geocoding._liq_throttle", busy), patch("backend.geocoding.LIQ_TOKEN", "k"), \
            patch("backend.geocoding.PREFERRED_COUNTRY", ""), patch("backend.geocoding.http_client.get", mock_get):
        geocoding._autocomplete_cache.clear()
        assert asyncio.run(geocoding.autocomplete("Campinas")) is None
    mock_get.assert_not_called()


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
def test_check_rain_returns_503_when_geocoding_is_busy(mock_coords):
    mock_coords.side_effect = geocoding.GeocodingUnavailable("rate limit")
    response = client.post("/check-rain", json={"origin": "Campinas", "destination": "Santos"})
    assert response.status_code == 503
    assert "busy" in response.json()["detail"]
