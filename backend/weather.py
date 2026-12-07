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

async def get_weather_for_points(points: list, departure_time: str) -> list[dict]:
    MAX_POINTS = 50
    if not points or len(points) > MAX_POINTS:
        if points and len(points) > MAX_POINTS:
            logger.warning(f"WEATHER: Rejected. {len(points)} points exceeds MAX_POINTS {MAX_POINTS}")
        return []

    try:
        base_time = datetime.fromisoformat(departure_time)
        if base_time.tzinfo is None:
            base_time = base_time.replace(tzinfo=timezone.utc)
        else:
            base_time = base_time.astimezone(timezone.utc)
        latitudes = [str(p["lat"]) for p in points]
        longitudes = [str(p["lon"]) for p in points]
        last_arrival = base_time + timedelta(minutes=max(p["estimated_minutes"] for p in points))

        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": ",".join(latitudes),
            "longitude": ",".join(longitudes),
            "hourly": "precipitation_probability,precipitation",
            "timezone": "UTC",
            "forecast_days": forecast_days_for(last_arrival)
        }

        headers = {"User-Agent": "WillItRain/1.0 (https://github.com/EduardoCassanha/Will-It-Rain-)"}

        response = await http_client.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, list):
            data = [data]

        results = []
        for i, point in enumerate(points):

            if i >= len(data):
                continue

            arrival = base_time + timedelta(minutes=point["estimated_minutes"])
            hourly = data[i].get("hourly", {})

            prob_list = hourly.get("precipitation_probability", [])
            precip_list = hourly.get("precipitation", [])
            times = hourly.get("time", [])

            if not all([times, prob_list, precip_list]):
                logger.warning(f"WEATHER: Incomplete data for point {i} ({point['lat']}, {point['lon']})")
                continue

            try:

                api_times = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in times]
                idx = min(range(len(api_times)), key=lambda j: abs(api_times[j] - arrival))
                if abs(api_times[idx] - arrival) > MAX_MATCH_GAP:
                    logger.warning(f"WEATHER: No forecast hour near arrival for point {i}")
                    continue

                results.append({
                    "lat": point["lat"],
                    "lon": point["lon"],
                    # Where and when the traveller is estimated to pass this point
                    "distance_km": point.get("distance_km"),
                    "arrival": arrival.strftime("%Y-%m-%dT%H:%MZ"),
                    "time": times[idx],
                    "precipitation_probability": prob_list[idx],
                    "precipitation_mm": precip_list[idx],
                })
            except (ValueError, IndexError):
                continue

        return results
    except Exception:
        logger.error(f"Weather Service Error")
        return []