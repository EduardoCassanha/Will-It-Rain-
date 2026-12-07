from fastapi.testclient import TestClient
from backend.main import app
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta, timezone

client = TestClient(app)

@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_success(mock_weather, mock_route, mock_coords):
    mock_coords.return_value = {"name": "São Paulo", "lat": -23.55, "lon": -46.63}
    mock_route.return_value = {"points": [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 0}], "geometry": []}
    future_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    mock_weather.return_value = {"weather": [{"precipitation_probability": 20, "precipitation_mm": 0, "lat": -23.55, "lon": -46.63, "time": future_time}], "best_departure": None}

    response = client.post("/check-rain", json={"origin": "São Paulo", "destination": "Campinas"})
    assert response.status_code == 200
    assert "will_rain" in response.json()

def test_root():
    response = client.get("/")
    assert response.status_code == 200

def test_check_rain_missing_fields():
    response = client.post("/check-rain", json={})
    assert response.status_code == 422

def test_check_rain_empty_origin():
    response = client.post("/check-rain", json={"origin": "", "destination": "Campinas"})
    assert response.status_code == 422

def test_check_rain_input_too_long():
    response = client.post("/check-rain", json={"origin": "a" * 201, "destination": "Campinas"})
    assert response.status_code == 422

@patch("backend.main.get_coordinates", new_callable=AsyncMock)
def test_check_rain_location_not_found_keeps_detail(mock_coords):
    mock_coords.return_value = None
    response = client.post("/check-rain", json={"origin": "Nowhere", "destination": "Campinas"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Origin 'Nowhere' not found."}

def test_unknown_route_stays_neutral():
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"error": "Not found."}


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_departure_time_normalized_to_utc(mock_weather, mock_route, mock_coords):
    mock_coords.return_value = {"name": "São Paulo", "lat": -23.55, "lon": -46.63}
    mock_route.return_value = {"points": [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 0}], "geometry": []}
    mock_weather.return_value = {"weather": [{"precipitation_probability": 20}], "best_departure": None}
    day = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d")

    naive = client.post("/check-rain", json={"origin": "A", "destination": "B", "departure_time": f"{day}T08:00"})
    assert naive.status_code == 200
    assert mock_weather.call_args.args[1] == f"{day}T08:00:00+00:00"

    offset = client.post("/check-rain", json={"origin": "A", "destination": "B", "departure_time": f"{day}T08:00-03:00"})
    assert offset.status_code == 200
    assert mock_weather.call_args.args[1] == f"{day}T11:00:00+00:00"


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_handles_null_precipitation(mock_weather, mock_route, mock_coords):
    mock_coords.return_value = {"name": "São Paulo", "lat": -23.55, "lon": -46.63}
    mock_route.return_value = {"points": [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 0}], "geometry": []}
    mock_weather.return_value = {"weather": [{"precipitation_probability": None}, {"precipitation_probability": 55}], "best_departure": None}

    response = client.post("/check-rain", json={"origin": "A", "destination": "B"})
    assert response.status_code == 200
    assert response.json()["max_precipitation_probability"] == 55
    assert response.json()["will_rain"] is True


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_returns_resolved_route_summary(mock_weather, mock_route, mock_coords):
    mock_coords.side_effect = [
        {"name": "Barueri, São Paulo, Brazil", "label": "Barueri, São Paulo", "lat": -23.51, "lon": -46.87},
        {"name": "Guarulhos, São Paulo, Brazil", "label": "Guarulhos, São Paulo", "lat": -23.46, "lon": -46.53},
    ]
    mock_route.return_value = {"points": [
        {"lat": -23.51, "lon": -46.87, "estimated_minutes": 0, "distance_km": 0},
        {"lat": -23.46, "lon": -46.53, "estimated_minutes": 47.6, "distance_km": 52.34},
    ], "geometry": []}
    mock_weather.return_value = {"weather": [{"precipitation_probability": 10}], "best_departure": None}

    response = client.post("/check-rain", json={"origin": "Barueri", "destination": "Guarulhos"})
    assert response.status_code == 200
    assert response.json()["route"] == {
        "origin": {"label": "Barueri, São Paulo", "lat": -23.51, "lon": -46.87},
        "destination": {"label": "Guarulhos, São Paulo", "lat": -23.46, "lon": -46.53},
        "distance_km": 52.3,
        "duration_minutes": 48,
        "geometry": [],
    }


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_uses_preselected_coordinates(mock_weather, mock_route, mock_coords):
    mock_coords.return_value = {"name": "Guarulhos, São Paulo, Brazil", "label": "Guarulhos, São Paulo", "lat": -23.46, "lon": -46.53}
    mock_route.return_value = {"points": [{"lat": -23.51, "lon": -46.87, "estimated_minutes": 0, "distance_km": 0}], "geometry": []}
    mock_weather.return_value = {"weather": [{"precipitation_probability": 10}], "best_departure": None}

    response = client.post("/check-rain", json={
        "origin": "Barueri, São Paulo", "origin_coords": {"lat": -23.51, "lon": -46.87},
        "destination": "Guarulhos",
    })
    assert response.status_code == 200
    mock_coords.assert_awaited_once_with("Guarulhos")  # origin was not geocoded again
    assert response.json()["route"]["origin"] == {"label": "Barueri, São Paulo", "lat": -23.51, "lon": -46.87}


def test_check_rain_rejects_invalid_coordinates():
    response = client.post("/check-rain", json={
        "origin": "A", "origin_coords": {"lat": 120, "lon": 0}, "destination": "B",
    })
    assert response.status_code == 422


@patch("backend.main.get_coordinates", new_callable=AsyncMock)
@patch("backend.main.get_route", new_callable=AsyncMock)
@patch("backend.main.get_route_forecast", new_callable=AsyncMock)
def test_check_rain_returns_best_departure(mock_weather, mock_route, mock_coords):
    mock_coords.return_value = {"name": "São Paulo", "lat": -23.55, "lon": -46.63}
    mock_route.return_value = {"points": [{"lat": -23.55, "lon": -46.63, "estimated_minutes": 0}], "geometry": []}
    best = {"departure_time": "2027-03-04T13:00Z", "max_precipitation_probability": 10, "offset_minutes": 180}
    mock_weather.return_value = {"weather": [{"precipitation_probability": 80}], "best_departure": best}

    response = client.post("/check-rain", json={"origin": "A", "destination": "B"})
    assert response.status_code == 200
    assert response.json()["best_departure"] == best
