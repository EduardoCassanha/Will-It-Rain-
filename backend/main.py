import asyncio
import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.trustedhost import TrustedHostMiddleware

load_dotenv()

ENV = os.getenv("ENV", "development").lower()

from backend.geocoding import GeocodingUnavailable, autocomplete, get_coordinates
from backend.http_client import http_client
from backend.route import get_route
from backend.trusted_proxies import is_trusted_proxy
from backend.weather import MAX_FORECAST_DAYS, get_route_forecast, is_within_forecast_horizon

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)
logging.getLogger("httpx").setLevel(logging.WARNING)

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await http_client.aclose()
    logging.info("Global HTTP client closed.")

def get_real_ip(request: Request) -> str:
    # cf-connecting-ip is client-controlled unless the request really came
    # through Cloudflare, so only honour it when the direct peer is a trusted proxy
    peer = request.client.host if request.client else None
    if is_trusted_proxy(peer):
        forwarded_ip = request.headers.get("cf-connecting-ip", "").strip()
        if forwarded_ip:
            return forwarded_ip
    return get_remote_address(request)

limiter = Limiter(key_func=get_real_ip)
app = FastAPI(
    lifespan=lifespan,
    docs_url=None if ENV == "production" else "/docs",
    redoc_url=None if ENV == "production" else "/redoc",
    openapi_url=None if ENV == "production" else "/openapi.json"
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    if "x-render-origin-server" in response.headers:
        del response.headers["x-render-origin-server"]
    if "server" in response.headers:
        del response.headers["server"]

    return response

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    detail = getattr(exc, "detail", None)
    # Keep unknown routes neutral, but preserve messages raised by the app itself
    if detail and detail != "Not Found":
        return JSONResponse(status_code=404, content={"detail": detail})
    return JSONResponse(status_code=404, content={"error": "Not found."})

@app.exception_handler(500)
async def server_error_handler(request: Request, exc):
    return JSONResponse(status_code=500, content={"error": "Internal Server Error."})

raw_origins = os.getenv("ALLOWED_ORIGINS")

if raw_origins:
    origins = raw_origins.split(",")
else:
    origins = [
        "https://will-it-rain.cassanha.com",
        "https://api-will-it-rain.cassanha.com",
        "http://localhost:3000",
        "https://cassanha.com",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=[],
)

raw_hosts = os.getenv("ALLOWED_HOSTS")
allowed_hosts = raw_hosts.split(",") if raw_hosts else ["localhost", "127.0.0.1"]

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=allowed_hosts,
)

class Coordinates(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)

class TripRequest(BaseModel):
    origin: str
    destination: str
    departure_time: Optional[datetime] = None
    # Set when the user picked an autocomplete suggestion: skips geocoding the text again
    origin_coords: Optional[Coordinates] = None
    destination_coords: Optional[Coordinates] = None

    @field_validator('origin', 'destination')
    @classmethod
    def validate_length(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        if len(v) > 200:
            raise ValueError('Field too long')
        return v

    @field_validator('departure_time')
    @classmethod
    def normalize_to_utc(cls, v):
        if v is None:
            return v
        # Naive datetimes are assumed to be UTC, matching the forecast timezone
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc)

async def _resolve(text: str, coords: Optional[Coordinates]) -> Optional[dict]:
    if coords is not None:
        return {"name": text, "label": text, "lat": coords.lat, "lon": coords.lon}
    return await get_coordinates(text)

def _place(location: dict) -> dict:
    """What the API resolved an endpoint to, so users can spot a wrong guess."""
    return {
        "label": location.get("label") or location.get("name"),
        "lat": location["lat"],
        "lon": location["lon"],
    }

@app.get("/")
async def root():
    return {"message": "Will It Rain API is on!"}

@app.get("/autocomplete")
@limiter.limit("60/minute")
async def autocomplete_places(
    request: Request,
    q: str = Query(..., min_length=3, max_length=200),
    lat: Optional[float] = Query(None, ge=-90, le=90),
    lon: Optional[float] = Query(None, ge=-180, le=180),
    lang: Literal["en", "pt"] = "en",
):
    query = q.strip()
    if len(query) < 3:
        return {"suggestions": []}

    near = (lat, lon) if lat is not None and lon is not None else None
    suggestions = await autocomplete(query, near=near, lang=lang)
    if suggestions is None:
        raise HTTPException(status_code=503, detail="Autocomplete unavailable.")
    return {"suggestions": suggestions}

@app.post("/check-rain")
@limiter.limit("10/minute")
async def check_rain(request: Request, trip: TripRequest):
    now = datetime.now(timezone.utc)

    departure = trip.departure_time or now
    if departure < (now - timedelta(minutes=5)):
        raise HTTPException(status_code=400, detail="Departure date cannot be in the past.")
    if not is_within_forecast_horizon(departure, now=now):
        raise HTTPException(status_code=400, detail=f"Departure is too far ahead. Forecasts are only available for the next {MAX_FORECAST_DAYS} days.")

    try:
        origin_coords, destination_coords = await asyncio.gather(
            _resolve(trip.origin, trip.origin_coords),
            _resolve(trip.destination, trip.destination_coords),
        )
    except GeocodingUnavailable:
        raise HTTPException(status_code=503, detail="Location service is busy. Try again in a few seconds.")

    if not origin_coords:
        raise HTTPException(status_code=404, detail=f"Origin '{trip.origin}' not found.")
    if not destination_coords:
        raise HTTPException(status_code=404, detail=f"Destination '{trip.destination}' not found.")

    route = await get_route(origin_coords, destination_coords)
    route_points = route["points"] if route else []

    if not route_points:
        raise HTTPException(status_code=422, detail="No ground route found between these locations.")

    trip_minutes = max(p["estimated_minutes"] for p in route_points)
    if not is_within_forecast_horizon(departure, trip_minutes, now=now):
        raise HTTPException(status_code=400, detail=f"Arrival is too far ahead. Forecasts are only available for the next {MAX_FORECAST_DAYS} days.")

    forecast = await get_route_forecast(route_points, departure.isoformat(), now=now)
    weather = forecast["weather"]

    if not weather:
        raise HTTPException(status_code=422, detail="Weather data unavailable.")

    # Open-Meteo may return null for some hours; treat missing values as 0
    max_prob = max((w.get("precipitation_probability") or 0 for w in weather), default=0)
    will_rain = max_prob >= 40

    return {
        "origin": trip.origin,
        "destination": trip.destination,
        "route": {
            "origin": _place(origin_coords),
            "destination": _place(destination_coords),
            "distance_km": round(route_points[-1].get("distance_km", 0), 1),
            "duration_minutes": round(trip_minutes),
            "geometry": route.get("geometry", []),
        },
        "departure_time": departure,
        "will_rain": will_rain,
        "max_precipitation_probability": max_prob,
        "recommendation": "Take an umbrella!" if will_rain else "You're good to go!",
        "route_weather": weather,
        # A nearby departure with a clearly lower chance of rain, or null
        "best_departure": forecast.get("best_departure"),
    }