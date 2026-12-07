import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from backend.weather import candidate_departures, get_route_forecast, get_weather_for_points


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


# ---- Best departure ----

DAY = "2027-03-04"
NOW = datetime(2027, 3, 4, 9, 0, tzinfo=timezone.utc)


def _day_forecast(probs_by_hour):
    times = [f"{DAY}T{h:02d}:00" for h in range(24)]
    probs = [probs_by_hour.get(h, 10) for h in range(24)]
    mm = [2.0 if p >= 40 else 0.0 for p in probs]
    return {"hourly": {"time": times, "precipitation_probability": probs, "precipitation": mm}}


def _route_forecast(probs_by_hour, departure=f"{DAY}T10:00:00+00:00", now=NOW):
    response = MagicMock()
    response.json.return_value = [_day_forecast(probs_by_hour), _day_forecast(probs_by_hour)]
    points = [
        {"lat": -22.9, "lon": -47.06, "estimated_minutes": 0, "distance_km": 0},
        {"lat": -23.96, "lon": -46.33, "estimated_minutes": 60, "distance_km": 80},
    ]
    with patch("backend.weather.http_client.get", new_callable=AsyncMock, return_value=response):
        return asyncio.run(get_route_forecast(points, departure, now=now))


def test_suggests_the_closest_clearly_drier_departure():
    forecast = _route_forecast({9: 80, 10: 80, 11: 80, 12: 80})
    assert forecast["weather"][0]["precipitation_probability"] == 80
    # 13:00 is the first departure that keeps both points out of the rain
    assert forecast["best_departure"] == {
        "departure_time": f"{DAY}T13:00Z",
        "max_precipitation_probability": 10,
        "offset_minutes": 180,
    }


def test_no_suggestion_when_the_trip_is_already_dry():
    assert _route_forecast({})["best_departure"] is None


def test_no_suggestion_when_alternatives_are_barely_drier():
    rainy = {h: 70 for h in range(24)}
    rainy.update({10: 80, 11: 80})
    assert _route_forecast(rainy)["best_departure"] is None


def test_never_suggests_leaving_in_the_past():
    # Dry before now (09:00), rainy from now on: nothing to suggest
    rainy_from_now = {h: 80 for h in range(9, 24)}
    assert _route_forecast(rainy_from_now)["best_departure"] is None


def test_candidates_are_whole_hours_that_are_not_past_or_too_close():
    departure = datetime(2027, 3, 4, 10, 20, tzinfo=timezone.utc)
    now = datetime(2027, 3, 4, 10, 0, tzinfo=timezone.utc)
    hours = [c.hour for c in candidate_departures(departure, trip_minutes=60, now=now)]
    assert hours == [11, 12, 13, 14, 15, 16, 17]
