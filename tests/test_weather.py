import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from backend.weather import get_weather_for_points


def _forecast(probs):
    times = ["2027-03-04T10:00", "2027-03-04T11:00", "2027-03-04T12:00"]
    return {"hourly": {"time": times, "precipitation_probability": probs, "precipitation": [0.0, 1.5, 0.0]}}


def _run(departure, probs=(0, 80, 0)):
    response = MagicMock()
    response.json.return_value = _forecast(list(probs))
    point = [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 0}]
    with patch("backend.weather.http_client.get", new_callable=AsyncMock, return_value=response):
        return asyncio.run(get_weather_for_points(point, departure))


def test_offset_departure_is_converted_not_overwritten():
    result = _run("2027-03-04T08:00:00-03:00")
    assert result[0]["time"] == "2027-03-04T11:00"
    assert result[0]["precipitation_probability"] == 80
