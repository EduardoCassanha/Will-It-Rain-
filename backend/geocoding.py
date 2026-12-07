import os
import re
import httpx
import logging
import unicodedata
from difflib import SequenceMatcher
from typing import Optional
from dotenv import load_dotenv
from backend.http_client import http_client

load_dotenv()
logger = logging.getLogger(__name__)

LIQ_TOKEN = os.getenv("LOCATIONIQ_TOKEN")
LIQ_BASE_URL = "https://us1.locationiq.com/v1/search"

# Generic words that say nothing about which place was meant
STOPWORDS = {
    "rua", "avenida", "av", "alameda", "travessa", "rodovia", "estrada", "praca",
    "the", "street", "avenue", "road", "and", "dos", "das", "del", "los", "las",
}
MIN_TOKEN_SIMILARITY = 0.8
MIN_APPROXIMATE_MATCH_SCORE = 0.5


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", _normalize(text))
    return [w for w in words if len(w) >= 3 and not w.isdigit() and w not in STOPWORDS]


def match_score(query: str, result_name: str) -> float:
    """Share of the query's meaningful words that (fuzzily) appear in the result."""
    query_tokens = _tokens(query)
    if not query_tokens:
        return 1.0
    result_tokens = set(_tokens(result_name))
    if not result_tokens:
        return 0.0

    def found(token: str) -> bool:
        return any(SequenceMatcher(None, token, r).ratio() >= MIN_TOKEN_SIMILARITY for r in result_tokens)

    return sum(found(t) for t in query_tokens) / len(query_tokens)


def short_label(location: dict) -> str:
    """A readable 'Place, City, State' label instead of LocationIQ's full display_name."""
    address = location.get("address") or {}
    first = location.get("display_name", "").split(",")[0].strip()

    if first and first == address.get("house_number") and address.get("road"):
        # Plain street address: "1000, Avenida Paulista" reads better as "Avenida Paulista, 1000"
        place = f"{address['road']}, {address['house_number']}"
    else:
        place = first or address.get("road")

    locality = next(
        (address[k] for k in ("city", "town", "village", "municipality", "county") if address.get(k)),
        None,
    )
    parts = []
    for part in (place, locality, address.get("state")):
        if part and part not in parts:
            parts.append(part)
    return ", ".join(parts) or location.get("display_name", "")


async def get_coordinates(address: str) -> Optional[dict]:
    if not LIQ_TOKEN:
        logger.error("GEOCODING: LOCATIONIQ_TOKEN missing in environment")
        return None

    params = {
        'key': LIQ_TOKEN,
        'q': address,
        'format': "json",
        'limit': 1,
        'addressdetails': 1,
        'matchquality': 1,
        'namedetails': 1,
    }
    headers = {
        "User-Agent": "WillItRain/1.0 (https://github.com/EduardoCassanha/Will-It-Rain-)"
    }

    try:
        logger.info(f"GEOCODING: Searching coordinates for {address}")

        response = await http_client.get(LIQ_BASE_URL, params=params, headers=headers)

        if response.status_code == 429:
            logger.warning(f"GEOCODING: Rate limit reached for LocationIQ | Query: {address}")
            return None

        # LocationIQ answers 404 "Unable to geocode" when nothing matches
        if response.status_code == 404:
            logger.warning("GEOCODING: No results found")
            return None

        response.raise_for_status()
        results = response.json()

        if not results:
            logger.warning(f"GEOCODING: No results found for {address}")
            return None

        location = results[0]

        # LocationIQ always returns *something*: an "approximate" match that shares
        # few words with the query (e.g. a random "Rua Inexistente") is not a match.
        matchcode = (location.get("matchquality") or {}).get("matchcode")
        # Compare against official, short and alternative names too ("Unicamp", "MASP")
        names = " ".join([location["display_name"], *(location.get("namedetails") or {}).values()])
        if matchcode == "approximate" and match_score(address, names) < MIN_APPROXIMATE_MATCH_SCORE:
            logger.warning("GEOCODING: Discarded weak approximate match")
            return None

        logger.info(f"GEOCODING: Found location for {address}")
        return {
            "name": location["display_name"],
            "label": short_label(location),
            "lat": float(location["lat"]),
            "lon": float(location["lon"])
        }
    except httpx.HTTPError:
        logger.error(f"GEOCODING: Request failed for adress: {address}")
        return None