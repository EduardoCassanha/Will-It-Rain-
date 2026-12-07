import asyncio
import os
import re
import time
import httpx
import logging
import unicodedata
from collections import OrderedDict
from difflib import SequenceMatcher
from typing import Optional
from dotenv import load_dotenv
from backend.http_client import http_client

load_dotenv()
logger = logging.getLogger(__name__)


def _redact(text: str) -> str:
    # Addresses are personal data: never log them, only their length
    return f"<redacted len={len(text)}>"

LIQ_TOKEN = os.getenv("LOCATIONIQ_TOKEN")
LIQ_BASE_URL = "https://us1.locationiq.com/v1/search"
LIQ_AUTOCOMPLETE_URL = "https://api.locationiq.com/v1/autocomplete"
USER_AGENT = "WillItRain/1.0 (https://github.com/EduardoCassanha/Will-It-Rain-)"

AUTOCOMPLETE_LIMIT = 6
NEARBY_RESULTS = 3
NEARBY_BOX_DEGREES = 1.0  # roughly 110 km around the reference point
# Country whose places are listed first when no reference point is known (empty to disable)
PREFERRED_COUNTRY = os.getenv("AUTOCOMPLETE_PREFERRED_COUNTRY", "br").strip().lower()
CACHE_TTL_SECONDS = 24 * 3600
CACHE_MAX_ENTRIES = 1000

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
    region = address.get("state") or address.get("country")
    for part in (place, locality, region):
        if part and part not in parts:
            parts.append(part)
    return ", ".join(parts) or location.get("display_name", "")


class GeocodingUnavailable(Exception):
    """LocationIQ is rate limiting or unreachable: the place may exist, try again later."""


class _Throttle:
    """Spaces requests to LocationIQ across the whole app (free plan: 2 requests/second).

    Callers reserve the next free slot and sleep until it, so concurrent requests queue
    instead of bursting into 429s. A caller that would wait longer than max_wait gives up
    without reserving, which lets optional work (autocomplete) yield to searches.
    """

    def __init__(self, interval: float):
        self.interval = interval
        self._next_slot = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self, max_wait: float) -> bool:
        async with self._lock:
            now = time.monotonic()
            slot = max(now, self._next_slot)
            if slot - now > max_wait:
                return False
            self._next_slot = slot + self.interval
        await asyncio.sleep(slot - now)
        return True


LIQ_REQUESTS_PER_SECOND = float(os.getenv("LOCATIONIQ_REQUESTS_PER_SECOND", "2"))
_liq_throttle = _Throttle(interval=1 / LIQ_REQUESTS_PER_SECOND + 0.05)
SEARCH_MAX_WAIT = 5.0
AUTOCOMPLETE_MAX_WAIT = 0.8
RATE_LIMIT_RETRY_DELAY = 1.0


async def get_coordinates(address: str) -> Optional[dict]:
    """Best match for an address, None when nothing matches.

    Raises GeocodingUnavailable when LocationIQ is rate limiting or unreachable, so a busy
    service is not reported to the user as "not found".
    """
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
        logger.info(f"GEOCODING: Searching coordinates for {_redact(address)}")

        response = None
        for attempt in range(2):
            if not await _liq_throttle.acquire(SEARCH_MAX_WAIT):
                raise GeocodingUnavailable("LocationIQ queue is full")
            response = await http_client.get(LIQ_BASE_URL, params=params, headers=headers)
            if response.status_code != 429:
                break
            logger.warning(f"GEOCODING: Rate limit reached for LocationIQ | Query: {_redact(address)}")
            if attempt == 0:
                await asyncio.sleep(RATE_LIMIT_RETRY_DELAY)
        else:
            raise GeocodingUnavailable("LocationIQ rate limit")

        # LocationIQ answers 404 "Unable to geocode" when nothing matches
        if response.status_code == 404:
            logger.warning("GEOCODING: No results found")
            return None

        response.raise_for_status()
        results = response.json()

        if not results:
            logger.warning(f"GEOCODING: No results found for {_redact(address)}")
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

        logger.info(f"GEOCODING: Found location for {_redact(address)}")
        return {
            "name": location["display_name"],
            "label": short_label(location),
            "lat": float(location["lat"]),
            "lon": float(location["lon"])
        }
    except httpx.HTTPError as exc:
        logger.error(f"GEOCODING: Request failed for address: {_redact(address)}")
        raise GeocodingUnavailable("LocationIQ request failed") from exc

class _TTLCache:
    """Tiny in-memory LRU cache with expiry; saves LocationIQ quota on repeated prefixes."""

    def __init__(self, max_entries: int, ttl: float):
        self.max_entries = max_entries
        self.ttl = ttl
        self._data: OrderedDict = OrderedDict()

    def get(self, key):
        item = self._data.get(key)
        if item is None:
            return None
        expires, value = item
        if expires < time.monotonic():
            del self._data[key]
            return None
        self._data.move_to_end(key)
        return value

    def set(self, key, value):
        self._data[key] = (time.monotonic() + self.ttl, value)
        self._data.move_to_end(key)
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)

    def clear(self):
        self._data.clear()


_autocomplete_cache = _TTLCache(CACHE_MAX_ENTRIES, CACHE_TTL_SECONDS)


def _suggestion(item: dict) -> dict:
    label = short_label(item)
    return {
        "label": label,
        "detail": item.get("display_address") or item.get("display_name", ""),
        "lat": float(item["lat"]),
        "lon": float(item["lon"]),
    }


async def _autocomplete_request(params: dict) -> Optional[list]:
    # Suggestions are optional: skip rather than delay searches waiting in the queue
    if not await _liq_throttle.acquire(AUTOCOMPLETE_MAX_WAIT):
        logger.info("AUTOCOMPLETE: Skipped, LocationIQ queue busy")
        return None
    response = await http_client.get(LIQ_AUTOCOMPLETE_URL, params=params, headers={"User-Agent": USER_AGENT})
    if response.status_code == 404:  # "Unable to geocode": no suggestions
        return []
    if response.status_code == 429:
        logger.warning("AUTOCOMPLETE: Rate limit reached for LocationIQ")
        return None
    response.raise_for_status()
    return response.json()


async def autocomplete(query: str, near: Optional[tuple[float, float]] = None, lang: str = "en") -> Optional[list[dict]]:
    """Place suggestions for a partial query. None means the service is unavailable.

    LocationIQ ignores a non-binding viewbox for autocomplete, so when a reference point is
    known (e.g. the origin, while typing the destination) a second, bounded request finds
    nearby places, which are listed first. Without one, places in PREFERRED_COUNTRY come
    first. "Centro" then means a centre near you, while far-away places ("Lisboa") are
    still offered.
    """
    if not LIQ_TOKEN:
        logger.error("AUTOCOMPLETE: LOCATIONIQ_TOKEN missing in environment")
        return None

    near_key = (round(near[0], 1), round(near[1], 1)) if near else None
    cache_key = (_normalize(query.strip()), near_key, lang)
    cached = _autocomplete_cache.get(cache_key)
    if cached is not None:
        return cached

    base = {"key": LIQ_TOKEN, "q": query, "limit": AUTOCOMPLETE_LIMIT, "dedupe": 1, "accept-language": lang}
    if near:
        lat, lon = near
        viewbox = f"{lon - NEARBY_BOX_DEGREES},{lat + NEARBY_BOX_DEGREES},{lon + NEARBY_BOX_DEGREES},{lat - NEARBY_BOX_DEGREES}"
        preferred_params = {**base, "viewbox": viewbox, "bounded": 1}
    elif PREFERRED_COUNTRY:
        preferred_params = {**base, "countrycodes": PREFERRED_COUNTRY}
    else:
        preferred_params = None

    requests = [_autocomplete_request(base)]
    if preferred_params:
        requests.append(_autocomplete_request(preferred_params))

    try:
        responses = await asyncio.gather(*requests)
    except (httpx.HTTPError, ValueError):
        logger.error("AUTOCOMPLETE: Request failed")
        return None

    general = responses[0]
    preferred = responses[1] if preferred_params else []
    if general is None and not preferred:
        return None

    suggestions, seen = [], set()
    for item in (preferred or [])[:NEARBY_RESULTS] + (general or []):
        try:
            suggestion = _suggestion(item)
        except (KeyError, ValueError):
            continue
        if suggestion["label"] in seen:
            continue
        seen.add(suggestion["label"])
        suggestions.append(suggestion)
        if len(suggestions) == AUTOCOMPLETE_LIMIT:
            break

    _autocomplete_cache.set(cache_key, suggestions)
    return suggestions
