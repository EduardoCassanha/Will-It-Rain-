import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.route import cumulative_distances, get_route, haversine_km, sample_by_distance, simplify_geometry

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
        route = asyncio.run(get_route(ORIGIN, DESTINATION))
        return route["points"]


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


def _route(payload):
    response = MagicMock(status_code=200)
    response.json.return_value = payload
    with patch("backend.route.ORS_API_KEY", "test-key"),             patch("backend.route.http_client.get", new_callable=AsyncMock, return_value=response):
        return asyncio.run(get_route(ORIGIN, DESTINATION))


def test_route_includes_geometry_with_road_distance():
    coordinates = [[i * 0.1, 0.0] for i in range(11)]
    route = _route(_ors(coordinates, duration_s=3600, distance_m=150_000))
    geometry = route["geometry"]

    assert geometry[0] == [0.0, 0.0, 0.0]
    assert geometry[-1] == [0.0, 1.0, 150.0]  # [lat, lon, km]


def test_straight_line_collapses_to_its_ends():
    coordinates = [[i * 0.01, 0.0] for i in range(101)]
    geometry = simplify_geometry(coordinates, cumulative_distances(coordinates), road_km=111)
    assert [g[:2] for g in geometry] == [[0.0, 0.0], [0.0, 1.0]]


def test_corners_are_kept():
    coordinates = [[0.0, 0.0], [0.5, 0.0], [1.0, 0.0], [1.0, 0.5], [1.0, 1.0]]
    geometry = simplify_geometry(coordinates, cumulative_distances(coordinates), road_km=222)
    assert [g[:2] for g in geometry] == [[0.0, 0.0], [0.0, 1.0], [1.0, 1.0]]


def test_long_route_is_capped_at_max_points():
    # A zigzag that cannot collapse (worst case for Douglas-Peucker)
    coordinates = [[i * 0.001, 0.01 * (i % 2)] for i in range(1500)]
    geometry = simplify_geometry(coordinates, cumulative_distances(coordinates), road_km=600, max_points=300)
    assert 2 <= len(geometry) <= 300
    assert geometry[0][2] == 0 and geometry[-1][2] == 600
    assert [g[2] for g in geometry] == sorted(g[2] for g in geometry)


def test_no_route_returns_none():
    assert _route({"features": []}) is None
