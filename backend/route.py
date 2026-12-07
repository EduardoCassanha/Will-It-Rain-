import logging
import math
import os
from bisect import bisect_left
from dotenv import load_dotenv
from backend.http_client import http_client

load_dotenv()
logger = logging.getLogger(__name__)

ORS_API_KEY = os.getenv("ORS_API_KEY")
ORS_URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-car"
EARTH_RADIUS_KM = 6371.0


def haversine_km(a: list, b: list) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def cumulative_distances(coordinates: list) -> list[float]:
    cumulative = [0.0]
    for prev, curr in zip(coordinates, coordinates[1:]):
        cumulative.append(cumulative[-1] + haversine_km(prev, curr))
    return cumulative


def sample_by_distance(cumulative: list[float], num_points: int) -> list[int]:
    """Indices of coordinates closest to num_points + 1 evenly spaced distances, ends included."""
    total = cumulative[-1]
    last = len(cumulative) - 1
    if total <= 0 or num_points < 1:
        return [0] if last == 0 else [0, last]

    indices = []
    for k in range(num_points + 1):
        target = total * k / num_points
        j = min(bisect_left(cumulative, target), last)
        if j > 0 and target - cumulative[j - 1] <= cumulative[j] - target:
            j -= 1
        if not indices or j != indices[-1]:
            indices.append(j)
    if indices[-1] != last:
        indices.append(last)
    return indices


async def get_route(origin: dict, destination: dict) -> list[dict]:
    if not ORS_API_KEY:
        logger.error("ROUTE: ORS_API_KEY missing in .env")
        return []

    headers = {
        "Authorization": ORS_API_KEY,
        "User-Agent": "WillItRain/1.0 (https://github.com/EduardoCassanha/Will-It-Rain-)"
    }

    params = {
        "start": f"{origin['lon']},{origin['lat']}",
        "end": f"{destination['lon']},{destination['lat']}"
    }

    try:
        logger.info(f"ROUTE: Fetching route from {origin['name']} to {destination['name']}")

        response = await http_client.get(ORS_URL, headers=headers, params=params)

        if response.status_code != 200:
            return []

        data = response.json()

        features = data.get("features")
        if not features:
            logger.warning(f"ROUTE: No route found between {origin['name']} and {destination['name']}")
            return []
        feature = features[0]

        geometry = feature.get("geometry", {})
        properties = feature.get("properties", {})

        coordinates = geometry.get("coordinates", [])
        summary = properties.get("summary", {})

        if not coordinates or not summary:
            logger.warning(f"ROUTE: Incomplete data (coords/summary) for route to {destination['name']}")
            return []

        duration_seconds = summary.get("duration", 0)
        distance_km = summary.get("distance", 0) / 1000

        ideal_points = int(distance_km / 20)
        num_points = max(5, min(ideal_points, 25))

        # ORS coordinates are not evenly spaced: sample and time points by distance travelled
        cumulative = cumulative_distances(coordinates)
        total_km = cumulative[-1]

        points = []
        for idx in sample_by_distance(cumulative, num_points):
            progress = cumulative[idx] / total_km if total_km > 0 else (1.0 if idx else 0.0)
            estimated_minutes = (duration_seconds * progress) / 60
            coord = coordinates[idx]

            points.append({
                "lat": coord[1],
                "lon": coord[0],
                "estimated_minutes": round(estimated_minutes, 2),
                # Road distance travelled so far, scaled from ORS's total route distance
                "distance_km": round(distance_km * progress, 2),
            })

        return points
    except Exception:
        logger.error(f"ROUTE: Error fetching route")
        return []