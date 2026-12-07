import logging
import math
import os
from bisect import bisect_left
from typing import Optional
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


MAX_GEOMETRY_POINTS = 500


def _perpendicular_distance(point: list, start: list, end: list) -> float:
    """Distance from point to segment start-end in degrees (equirectangular, fine at route scale)."""
    scale = math.cos(math.radians((start[1] + end[1]) / 2))
    px, py = (point[0] - start[0]) * scale, point[1] - start[1]
    ex, ey = (end[0] - start[0]) * scale, end[1] - start[1]
    length_sq = ex * ex + ey * ey
    if length_sq == 0:
        return math.hypot(px, py)
    t = max(0.0, min(1.0, (px * ex + py * ey) / length_sq))
    return math.hypot(px - t * ex, py - t * ey)


def _douglas_peucker_importance(coordinates: list, indices: list[int]) -> dict[int, float]:
    """One Douglas-Peucker pass with zero tolerance: how far each vertex sits from the
    simplified line at the moment it is added. Higher means more important to the shape."""
    importance = {}
    stack = [(0, len(indices) - 1)]
    while stack:
        first, end = stack.pop()
        max_dist, split = -1.0, None
        for k in range(first + 1, end):
            d = _perpendicular_distance(coordinates[indices[k]], coordinates[indices[first]], coordinates[indices[end]])
            if d > max_dist:
                max_dist, split = d, k
        if split is not None:
            importance[indices[split]] = max_dist
            stack.extend([(first, split), (split, end)])
    return importance


MAX_DP_INPUT = 4000  # long routes are thinned by distance first to bound the work
MIN_DETAIL_DEGREES = 0.00005  # about 5 m: anything closer to the line is noise


def simplify_geometry(coordinates: list, cumulative: list[float], road_km: float,
                      max_points: int = MAX_GEOMETRY_POINTS) -> list[list[float]]:
    """Route shape for drawing: [lat, lon, road km travelled], at most max_points vertices.

    Long routes have tens of thousands of coordinates. They are thinned evenly by distance,
    then the vertices that matter most to the shape (Douglas-Peucker importance) are kept.
    """
    last = len(coordinates) - 1
    pool = list(range(last + 1)) if last < MAX_DP_INPUT else sample_by_distance(cumulative, MAX_DP_INPUT)
    importance = _douglas_peucker_importance(coordinates, pool) if len(pool) > 2 else {}

    detail = sorted(
        (i for i, d in importance.items() if d > MIN_DETAIL_DEGREES),
        key=lambda i: importance[i], reverse=True,
    )[:max(0, max_points - 2)]
    indices = sorted({pool[0], pool[-1], *detail})

    total = cumulative[-1]

    def km_at(i: int) -> float:
        return road_km * cumulative[i] / total if total > 0 else 0.0

    return [[round(coordinates[i][1], 5), round(coordinates[i][0], 5), round(km_at(i), 2)] for i in indices]


async def get_route(origin: dict, destination: dict) -> Optional[dict]:
    """Sampled forecast points plus the simplified route shape, or None when no route exists."""
    if not ORS_API_KEY:
        logger.error("ROUTE: ORS_API_KEY missing in .env")
        return None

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
            return None

        data = response.json()

        features = data.get("features")
        if not features:
            logger.warning(f"ROUTE: No route found between {origin['name']} and {destination['name']}")
            return None
        feature = features[0]

        geometry = feature.get("geometry", {})
        properties = feature.get("properties", {})

        coordinates = geometry.get("coordinates", [])
        summary = properties.get("summary", {})

        if not coordinates or not summary:
            logger.warning(f"ROUTE: Incomplete data (coords/summary) for route to {destination['name']}")
            return None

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

        return {
            "points": points,
            "geometry": simplify_geometry(coordinates, cumulative, distance_km),
        }
    except Exception:
        logger.error(f"ROUTE: Error fetching route")
        return None