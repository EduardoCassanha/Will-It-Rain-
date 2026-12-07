import logging
from datetime import datetime, timedelta, timezone
from backend.http_client import http_client

logger = logging.getLogger(__name__)

# Open-Meteo serves at most 16 forecast days, counted from today 00:00 UTC
MAX_FORECAST_DAYS = 16
# A forecast hour further than this from the arrival time is not a match
MAX_MATCH_GAP = timedelta(hours=1)


def forecast_horizon_end(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return today + timedelta(days=MAX_FORECAST_DAYS)


def is_within_forecast_horizon(start: datetime, minutes: float = 0, now: datetime | None = None) -> bool:
    return start + timedelta(minutes=minutes) < forecast_horizon_end(now)


def forecast_days_for(last_arrival: datetime, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    days = (last_arrival.astimezone(timezone.utc).date() - now.astimezone(timezone.utc).date()).days + 1
    return max(1, min(days, MAX_FORECAST_DAYS))

# Departures tried around the requested one, on the clock hour, when looking
# for a drier time to leave. They reuse the same forecast request.
CANDIDATE_HOURS = range(-3, 8)
# Too close to the requested departure to be worth suggesting
MIN_SHIFT = timedelta(minutes=30)
# Only suggest another departure when the trip is rainy enough to care...
MIN_PROBABILITY_TO_AVOID = 30
# ...and the alternative cuts the worst chance along the way by this much
MIN_IMPROVEMENT = 20
MAX_POINTS = 50


def _utc(moment: datetime | str) -> datetime:
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment)
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def candidate_departures(departure: datetime, trip_minutes: float, now: datetime | None = None) -> list[datetime]:
    """Whole hours around the departure, a few minutes ahead of now, that end inside the forecast."""
    now = now or datetime.now(timezone.utc)
    start = departure.replace(minute=0, second=0, microsecond=0)
    candidates = []
    for hours in CANDIDATE_HOURS:
        moment = start + timedelta(hours=hours)
        if abs(moment - departure) < MIN_SHIFT:
            continue
        # Leave some slack: the user still has to read the tip and pick it
        if moment < now + timedelta(minutes=5):
            continue
        if not is_within_forecast_horizon(moment, trip_minutes, now=now):
            continue
        candidates.append(moment)
    return candidates


def _parse_forecast(entry: dict) -> dict | None:
    hourly = entry.get("hourly", {}) if isinstance(entry, dict) else {}
    times = hourly.get("time", [])
    probs = hourly.get("precipitation_probability", [])
    precip = hourly.get("precipitation", [])
    if not all([times, probs, precip]):
        return None
    try:
        parsed = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in times]
    except ValueError:
        return None
    return {"times": times, "parsed": parsed, "probs": probs, "precip": precip}


def _evaluate(points: list, forecasts: list, base_time: datetime) -> list[dict]:
    """Forecast at each point for the hour the traveller passes it, leaving at base_time."""
    results = []
    for i, point in enumerate(points):
        forecast = forecasts[i] if i < len(forecasts) else None
        if forecast is None:
            continue
        arrival = base_time + timedelta(minutes=point["estimated_minutes"])
        parsed = forecast["parsed"]
        idx = min(range(len(parsed)), key=lambda j: abs(parsed[j] - arrival))
        if abs(parsed[idx] - arrival) > MAX_MATCH_GAP:
            continue
        try:
            results.append({
                "lat": point["lat"],
                "lon": point["lon"],
                # Where and when the traveller is estimated to pass this point
                "distance_km": point.get("distance_km"),
                "arrival": arrival.strftime("%Y-%m-%dT%H:%MZ"),
                "time": forecast["times"][idx],
                "precipitation_probability": forecast["probs"][idx],
                "precipitation_mm": forecast["precip"][idx],
            })
        except IndexError:
            continue
    return results


def _worst(weather: list[dict]) -> tuple[int, float]:
    # Open-Meteo may return null for some hours; treat missing values as 0
    prob = max((w.get("precipitation_probability") or 0 for w in weather), default=0)
    mm = sum(w.get("precipitation_mm") or 0 for w in weather)
    return prob, mm


def best_departure(points: list, forecasts: list, departure: datetime, weather: list[dict],
                   candidates: list[datetime]) -> dict | None:
    """The candidate departure with the lowest worst-case chance of rain, if clearly drier."""
    current_prob, _ = _worst(weather)
    if current_prob < MIN_PROBABILITY_TO_AVOID:
        return None

    best = None
    for moment in candidates:
        option = _evaluate(points, forecasts, moment)
        if len(option) < len(weather):
            continue  # part of the trip has no forecast: not comparable
        prob, mm = _worst(option)
        score = (prob, mm, abs(moment - departure))
        if best is None or score < best[0]:
            best = (score, moment)

    if best is None or best[0][0] > current_prob - MIN_IMPROVEMENT:
        return None
    moment = best[1]
    return {
        "departure_time": moment.strftime("%Y-%m-%dT%H:%MZ"),
        "max_precipitation_probability": best[0][0],
        "offset_minutes": round((moment - departure).total_seconds() / 60),
    }


async def _fetch_forecasts(points: list, last_arrival: datetime) -> list:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": ",".join(str(p["lat"]) for p in points),
        "longitude": ",".join(str(p["lon"]) for p in points),
        "hourly": "precipitation_probability,precipitation",
        "timezone": "UTC",
        "forecast_days": forecast_days_for(last_arrival),
    }
    headers = {"User-Agent": "WillItRain/1.0 (https://github.com/EduardoCassanha/Will-It-Rain-)"}

    response = await http_client.get(url, params=params, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data if isinstance(data, list) else [data]


async def get_route_forecast(points: list, departure_time: datetime | str, suggest: bool = True,
                             now: datetime | None = None) -> dict:
    """Weather along the route for the departure, plus a drier departure nearby if there is one."""
    empty = {"weather": [], "best_departure": None}
    if not points or len(points) > MAX_POINTS:
        if points:
            logger.warning(f"WEATHER: Rejected. {len(points)} points exceeds MAX_POINTS {MAX_POINTS}")
        return empty

    try:
        departure = _utc(departure_time)
        trip_minutes = max(p["estimated_minutes"] for p in points)
        candidates = candidate_departures(departure, trip_minutes, now=now) if suggest else []
        last_arrival = max([departure, *candidates]) + timedelta(minutes=trip_minutes)

        data = await _fetch_forecasts(points, last_arrival)
        forecasts = [_parse_forecast(entry) for entry in data]
        for i, forecast in enumerate(forecasts):
            if forecast is None and i < len(points):
                # Coordinates are personal data (where someone is going): log the index only
                logger.warning(f"WEATHER: Incomplete data for point {i} of {len(points)}")

        weather = _evaluate(points, forecasts, departure)
        best = best_departure(points, forecasts, departure, weather, candidates) if weather else None
        return {"weather": weather, "best_departure": best}
    except Exception:
        logger.error("Weather Service Error")
        return empty


async def get_weather_for_points(points: list, departure_time: str) -> list[dict]:
    forecast = await get_route_forecast(points, departure_time, suggest=False)
    return forecast["weather"]
