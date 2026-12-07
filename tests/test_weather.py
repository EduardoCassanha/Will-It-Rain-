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


def test_results_carry_distance_and_estimated_arrival():
    response = MagicMock()
    response.json.return_value = _forecast([0, 80, 0])
    point = [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 25.4, "distance_km": 31.2}]
    with patch("backend.weather.http_client.get", new_callable=AsyncMock, return_value=response):
        result = asyncio.run(get_weather_for_points(point, "2027-03-04T10:40:00+00:00"))

    assert result[0]["distance_km"] == 31.2
    assert result[0]["arrival"] == "2027-03-04T11:05Z"
    assert result[0]["time"] == "2027-03-04T11:00"
