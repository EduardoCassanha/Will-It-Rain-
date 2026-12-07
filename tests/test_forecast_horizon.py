import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from backend.weather import (
    MAX_FORECAST_DAYS,
    forecast_days_for,
    forecast_horizon_end,
    get_weather_for_points,
    is_within_forecast_horizon,
)

NOW = datetime(2027, 3, 4, 15, 30, tzinfo=timezone.utc)


def _hourly(start: datetime, hours: int):
    times = [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(hours)]
    return {"hourly": {"time": times, "precipitation_probability": [10] * hours, "precipitation": [0.0] * hours}}


def _run(departure: datetime, points, forecast):
    response = MagicMock()
    response.json.return_value = forecast
    with patch("backend.weather.http_client.get", new_callable=AsyncMock, return_value=response) as get:
        result = asyncio.run(get_weather_for_points(points, departure.isoformat()))
    return result, get.call_args.kwargs["params"]


def test_forecast_days_covers_departure_plus_trip():
    today = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    departure = today + timedelta(days=5)
    points = [{"lat": 0, "lon": 0, "estimated_minutes": 0}, {"lat": 1, "lon": 1, "estimated_minutes": 60 * 30}]
    _, params = _run(departure, points, [_hourly(departure, 1)] * 2)
    expected = (departure + timedelta(hours=30)).date() - datetime.now(timezone.utc).date()
    assert params["forecast_days"] == expected.days + 1
    assert params["forecast_days"] > 2


def test_forecast_days_is_clamped():
    assert forecast_days_for(NOW, now=NOW) == 1
    assert forecast_days_for(NOW + timedelta(days=40), now=NOW) == MAX_FORECAST_DAYS


def test_distant_forecast_hour_is_not_matched():
    departure = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(days=3)
    point = [{"lat": 0, "lon": 0, "estimated_minutes": 0}]
    # Forecast ends two days before departure: the last hour must not be used
    result, _ = _run(departure, point, _hourly(departure - timedelta(days=3), 24))
    assert result == []


def test_nearby_forecast_hour_is_matched():
    departure = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=5, minutes=20)
    point = [{"lat": 0, "lon": 0, "estimated_minutes": 0}]
    result, _ = _run(departure, point, _hourly(departure - timedelta(hours=5, minutes=20), 24))
    assert result[0]["time"] == (departure - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M")


def test_horizon_ends_sixteen_days_after_today_midnight():
    assert forecast_horizon_end(NOW) == datetime(2027, 3, 20, tzinfo=timezone.utc)
    assert is_within_forecast_horizon(NOW + timedelta(days=15), now=NOW)
    assert not is_within_forecast_horizon(NOW + timedelta(days=17), now=NOW)
    # Departure inside the horizon but arrival beyond it
    assert not is_within_forecast_horizon(NOW + timedelta(days=15, hours=8), 60 * 2, now=NOW)
