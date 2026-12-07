import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.route import cumulative_distances, get_route, haversine_km, sample_by_distance

ORIGIN = {"name": "A", "lat": 0.0, "lon": 0.0}
DESTINATION = {"name": "B", "lat": 0.0, "lon": 1.0}


def _ors(coordinates, duration_s, distance_m):
    return {"features": [{
        "geometry": {"coordinates": coordinates},
        "properties": {"summary": {"duration": duration_s, "distance": distance_m}},
    }]}


def _run(payload):
    response = MagicMock(status_code=200)
    response.json.return_value = payload
    with patch("backend.route.ORS_API_KEY", "test-key"), \
            patch("backend.route.http_client.get", new_callable=AsyncMock, return_value=response):
        return asyncio.run(get_route(ORIGIN, DESTINATION))


def test_haversine_one_degree_at_equator():
    assert haversine_km([0, 0], [1, 0]) == pytest.approx(111.19, abs=0.05)


def test_eta_follows_distance_not_coordinate_index():
    # Dense coordinates in the first 10% of the route (e.g. a city), sparse afterwards
    dense = [[i * 0.001, 0.0] for i in range(100)]          # 0.000 .. 0.099
    sparse = [[0.1 + i * 0.1, 0.0] for i in range(10)]      # 0.1 .. 1.0
    coordinates = dense + sparse
    points = _run(_ors(coordinates, duration_s=6000, distance_m=111_195))  # 100 min, 5 sample segments

    assert points[0]["estimated_minutes"] == 0
    assert points[-1]["estimated_minutes"] == pytest.approx(100)
    assert (points[-1]["lat"], points[-1]["lon"]) == (0.0, 1.0)
    # Each point's ETA is proportional to its longitude (distance along an equatorial line)
    for p in points:
        assert p["estimated_minutes"] == pytest.approx(p["lon"] * 100, abs=0.1)
    # Points are evenly spaced by distance, not bunched up in the dense part
    lons = [p["lon"] for p in points]
    assert len(points) == 6
    assert lons == pytest.approx([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], abs=0.001)


def test_sample_by_distance_includes_ends_without_duplicates():
    cumulative = cumulative_distances([[0, 0], [0.5, 0], [0.5, 0], [1, 0]])
    indices = sample_by_distance(cumulative, 4)
    assert indices[0] == 0 and indices[-1] == 3
    assert len(indices) == len(set(indices))


def test_zero_length_route():
    points = _run(_ors([[0.0, 0.0], [0.0, 0.0]], duration_s=0, distance_m=0))
    assert [p["estimated_minutes"] for p in points] == [0, 0]


def test_points_carry_road_distance_travelled():
    coordinates = [[i * 0.1, 0.0] for i in range(11)]  # straight line, 0..1 degree
    points = _run(_ors(coordinates, duration_s=3600, distance_m=150_000))  # road is longer than the line

    assert points[0]["distance_km"] == 0
    assert points[-1]["distance_km"] == pytest.approx(150)
    distances = [p["distance_km"] for p in points]
    assert distances == sorted(distances)
