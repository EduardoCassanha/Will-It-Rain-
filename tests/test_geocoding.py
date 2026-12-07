import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from backend.geocoding import get_coordinates, short_label


def _result(display_name, matchcode="exact", address=None, namedetails=None):
    return {
        "display_name": display_name,
        "lat": "-23.5", "lon": "-46.6",
        "matchquality": {"matchcode": matchcode},
        "address": address or {},
        "namedetails": namedetails or {},
    }


def _run(query, result):
    response = MagicMock(status_code=200)
    response.json.return_value = [result]
    with patch("backend.geocoding.LIQ_TOKEN", "test-key"), \
            patch("backend.geocoding.http_client.get", new_callable=AsyncMock, return_value=response):
        return asyncio.run(get_coordinates(query))


def test_location_includes_short_label():
    result = _result("Barueri, São Paulo, Southeast Region, Brazil",
                     address={"city": "Barueri", "state": "São Paulo"})
    location = _run("Barueri", result)
    assert location["label"] == "Barueri, São Paulo"
    assert location["name"] == "Barueri, São Paulo, Southeast Region, Brazil"


def test_short_label_for_street_address():
    location = _result(
        "1000, Avenida Paulista, Bela Vista, São Paulo, Southeast Region, 01310-100, Brazil",
        address={"house_number": "1000", "road": "Avenida Paulista", "suburb": "Bela Vista",
                 "city": "São Paulo", "state": "São Paulo"},
    )
    assert short_label(location) == "Avenida Paulista, 1000, São Paulo"


def test_short_label_for_neighbourhood():
    location = _result("Centro, Feira Grande, Alagoas, Northeast Region, 57340-000, Brazil",
                       address={"suburb": "Centro", "town": "Feira Grande", "state": "Alagoas"})
    assert short_label(location) == "Centro, Feira Grande, Alagoas"


def test_short_label_keeps_point_of_interest_name():
    location = _result("Shopping Ibirapuera, 3103, Avenida Ibirapuera, Moema, São Paulo, Brazil",
                       address={"house_number": "3103", "road": "Avenida Ibirapuera", "city": "São Paulo",
                                "state": "São Paulo"})
    assert short_label(location) == "Shopping Ibirapuera, São Paulo"
