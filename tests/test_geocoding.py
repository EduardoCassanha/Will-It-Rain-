import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from backend.geocoding import get_coordinates, match_score, short_label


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


def test_match_score_ignores_accents_and_typos():
    assert match_score("Guarulos", "Guarulhos, São Paulo, Brazil") == 1.0
    assert match_score("Barueri, Sao Paulo", "Barueri, São Paulo, Southeast Region, Brazil") == 1.0


def test_match_score_low_for_unrelated_words():
    assert match_score("Xyzzyqwerty Lugar Inexistente", "Rua Inexistente, Itaperuna, Rio De Janeiro, Brazil") < 0.5


def test_weak_approximate_match_is_rejected():
    result = _result("Rua Inexistente, Itaperuna, Rio De Janeiro, Brazil", matchcode="approximate")
    assert _run("Xyzzyqwerty Lugar Inexistente", result) is None


def test_approximate_match_with_typo_is_kept():
    result = _result("Guarulhos, São Paulo, Southeast Region, Brazil", matchcode="approximate",
                     address={"municipality": "Guarulhos", "state": "São Paulo"})
    location = _run("Guarulos", result)
    assert location["label"] == "Guarulhos, São Paulo"


def test_exact_match_is_kept_even_with_low_word_overlap():
    result = _result("Lisbon, Portugal", address={"city": "Lisbon", "country": "Portugal"})
    assert _run("Lisboa", result) is not None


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


def test_approximate_match_on_short_name_is_kept():
    result = _result("Universidade Estadual de Campinas, Rua Saturnino de Brito, Campinas, São Paulo, Brazil",
                     matchcode="approximate",
                     namedetails={"name": "Universidade Estadual de Campinas", "short_name": "UNICAMP"},
                     address={"road": "Rua Saturnino de Brito", "city": "Campinas", "state": "São Paulo"})
    location = _run("Unicamp", result)
    assert location["label"] == "Universidade Estadual de Campinas, Campinas, São Paulo"


def test_short_label_keeps_point_of_interest_name():
    location = _result("Shopping Ibirapuera, 3103, Avenida Ibirapuera, Moema, São Paulo, Brazil",
                       address={"house_number": "3103", "road": "Avenida Ibirapuera", "city": "São Paulo",
                                "state": "São Paulo"})
    assert short_label(location) == "Shopping Ibirapuera, São Paulo"


def test_unable_to_geocode_404_returns_none():
    response = MagicMock(status_code=404)
    with patch("backend.geocoding.LIQ_TOKEN", "test-key"), \
            patch("backend.geocoding.http_client.get", new_callable=AsyncMock, return_value=response):
        assert asyncio.run(get_coordinates("asdfgh")) is None
    response.raise_for_status.assert_not_called()
