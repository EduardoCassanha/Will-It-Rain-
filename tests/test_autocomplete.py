import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend import geocoding
from backend.main import app

client = TestClient(app)


def _item(place, address, lat="-23.5", lon="-46.6", **extra):
    return {"display_name": f"{place}, {address}", "display_place": place, "display_address": address,
            "lat": lat, "lon": lon, "address": extra}


def _response(items, status=200):
    response = MagicMock(status_code=status)
    response.json.return_value = items
    return response


@pytest.fixture(autouse=True)
def clear_cache():
    geocoding._autocomplete_cache.clear()
    with patch("backend.geocoding.LIQ_TOKEN", "test-key"), patch("backend.geocoding.PREFERRED_COUNTRY", ""):
        yield


def test_suggestions_have_label_detail_and_coordinates():
    items = [_item("Guarulhos", "São Paulo, Brazil", municipality="Guarulhos", state="São Paulo")]
    with patch("backend.geocoding.http_client.get", new_callable=AsyncMock, return_value=_response(items)):
        result = asyncio.run(geocoding.autocomplete("Guarul"))
    assert result == [{"label": "Guarulhos, São Paulo", "detail": "São Paulo, Brazil", "lat": -23.5, "lon": -46.6}]


def test_nearby_results_come_first_and_duplicates_are_dropped():
    general = [_item("Centro", "Feira Grande, Alagoas", town="Feira Grande", state="Alagoas"),
               _item("Centro", "Guarulhos, São Paulo", municipality="Guarulhos", state="São Paulo")]
    nearby = [_item("Centro", "Guarulhos, São Paulo", municipality="Guarulhos", state="São Paulo")]
    mock_get = AsyncMock(side_effect=[_response(general), _response(nearby)])
    with patch("backend.geocoding.http_client.get", mock_get):
        result = asyncio.run(geocoding.autocomplete("Centro", near=(-23.5, -46.6)))

    assert [s["label"] for s in result] == ["Centro, Guarulhos, São Paulo", "Centro, Feira Grande, Alagoas"]
    bounded_params = mock_get.call_args_list[1].kwargs["params"]
    assert bounded_params["bounded"] == 1 and "viewbox" in bounded_params


def test_results_are_cached():
    items = [_item("Barueri", "São Paulo, Brazil", city="Barueri", state="São Paulo")]
    mock_get = AsyncMock(return_value=_response(items))
    with patch("backend.geocoding.http_client.get", mock_get):
        asyncio.run(geocoding.autocomplete("Barueri"))
        asyncio.run(geocoding.autocomplete("barueri "))
    assert mock_get.call_count == 1


def test_no_match_returns_empty_list_and_rate_limit_returns_none():
    with patch("backend.geocoding.http_client.get", new_callable=AsyncMock, return_value=_response({}, 404)):
        assert asyncio.run(geocoding.autocomplete("zzzzqqq")) == []
    with patch("backend.geocoding.http_client.get", new_callable=AsyncMock, return_value=_response({}, 429)):
        assert asyncio.run(geocoding.autocomplete("another")) is None


@patch("backend.main.autocomplete", new_callable=AsyncMock)
def test_autocomplete_endpoint(mock_autocomplete):
    mock_autocomplete.return_value = [{"label": "Guarulhos, São Paulo", "detail": "", "lat": -23.4, "lon": -46.5}]
    response = client.get("/autocomplete", params={"q": "Guarul", "lat": -23.5, "lon": -46.8, "lang": "pt"})
    assert response.status_code == 200
    assert response.json()["suggestions"][0]["label"] == "Guarulhos, São Paulo"
    mock_autocomplete.assert_awaited_once_with("Guarul", near=(-23.5, -46.8), lang="pt")


@patch("backend.main.autocomplete", new_callable=AsyncMock)
def test_autocomplete_endpoint_validation_and_unavailable(mock_autocomplete):
    assert client.get("/autocomplete", params={"q": "ab"}).status_code == 422
    assert client.get("/autocomplete", params={"q": "abc", "lat": 91, "lon": 0}).status_code == 422
    assert client.get("/autocomplete", params={"q": "abc", "lang": "fr"}).status_code == 422
    mock_autocomplete.return_value = None
    assert client.get("/autocomplete", params={"q": "abc"}).status_code == 503


def test_preferred_country_results_come_first_without_reference_point():
    general = [_item("Lisbon", "Portugal", city="Lisbon", country="Portugal")]
    in_brazil = [_item("Lisboa", "Remanso, Bahia, Brasil", town="Remanso", state="Bahia")]
    mock_get = AsyncMock(side_effect=[_response(general), _response(in_brazil)])
    with patch("backend.geocoding.PREFERRED_COUNTRY", "br"), patch("backend.geocoding.http_client.get", mock_get):
        result = asyncio.run(geocoding.autocomplete("Lisboa"))

    assert [s["label"] for s in result] == ["Lisboa, Remanso, Bahia", "Lisbon, Portugal"]
    assert mock_get.call_args_list[1].kwargs["params"]["countrycodes"] == "br"
