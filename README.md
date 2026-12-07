# Will It Rain? 🌧️

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=flat&logo=fastapi&logoColor=white)
![Status](https://img.shields.io/badge/Status-Functional-brightgreen?style=flat)

> **Don't just check the weather at your destination. Check it along the way.**

A REST API with a web interface that tells you whether it will rain **during your journey**, not just at your destination. Given an origin, destination, and departure time, it maps your route, estimates when you'll reach each point, and checks the forecast at the right time for each location.

![API Response](assets/will_it_rain.png)

**Live:** [will-it-rain.cassanha.com](https://will-it-rain.cassanha.com)

---

## The Problem

Most weather apps check a single location at a single time. But if you're driving 2 hours across the city, rain at your destination in 30 minutes doesn't mean you'll get wet, and clear skies now doesn't mean you'll stay dry. **Will It Rain?** solves this by treating your route as a timeline, not a single point.

---

## How It Works
```
Origin + Destination + Departure Time
          ↓
  Geocoding (LocationIQ)
  Converts addresses → coordinates
          ↓
  Routing (OpenRouteService)
  Calculates full route + total duration
          ↓
  Route Segmentation
  Splits route into dynamic points based on distance
  Estimates arrival time at each point
          ↓
  Weather Forecast (Open-Meteo)
  Queries precipitation at each point
  at the correct estimated time
          ↓
  Result: max precipitation probability
  + recommendation
```

---

## Features

- **Route-aware forecasting** — checks weather at each point along the route, not just origin or destination
- **Time-accurate predictions** — estimates when you'll actually reach each point based on total trip duration
- **Dynamic route sampling** — number of points scales with distance (1 point per 20km, min 5, max 25)
- **Efficient API usage** — fetches all weather data in a single Open-Meteo request
- **Clear recommendation** — returns `"Take an umbrella!"` or `"You're good to go!"`
- **Place autocomplete** — suggestions while typing; destination suggestions favour places near the chosen origin
- **Resolved route summary** — shows which places the addresses resolved to, plus distance and duration, so a wrong guess is obvious
- **No blind guesses** — approximate geocoding matches that share few words with the query are rejected instead of used
- **Web interface** — the route drawn on a full-screen map, coloured by chance of rain, with a trip bar, quick departure choices and an EN/PT-BR toggle
- **Rate limiting** — 10 requests per minute per IP to protect external API quotas
- **Input validation** — rejects empty, whitespace-only, or oversized inputs
- **Automated tests** — pytest suite with mocked external API calls
- **Secure config** — API keys managed via `.env` with `.env.example` provided

---

## Architecture
```
Will_It_Rain/
├── backend/
│   ├── geocoding.py     # Address → coordinates via LocationIQ
│   ├── http_client.py   # Shared async HTTP client
│   ├── main.py          # FastAPI app, endpoint definition and orchestration
│   ├── route.py         # Route calculation and point segmentation via OpenRouteService
│   └── weather.py       # Precipitation forecast via Open-Meteo
├── frontend/
│   ├── index.html       # Web interface
│   ├── style.css        # Styles
│   └── script.js        # API integration and DOM rendering
├── tests/
│   ├── __init__.py
│   └── test_main.py     # Endpoint and input validation tests
├── assets/
├── .env.example
└── .gitignore
```

Each backend module has a single responsibility. `main.py` orchestrates the pipeline; the other three are independent, testable services.

---

## Setup

**Prerequisites:**
- Python 3.13+
- Free API key from [LocationIQ](https://locationiq.com/)
- Free API key from [OpenRouteService](https://openrouteservice.org/)

**Install:**
```bash
git clone https://github.com/EduardoCassanha/Will-It-Rain-.git
cd Will_It_Rain
pip install -r requirements.txt
```

**Configure:**
```bash
cp .env.example .env
# Add your API keys to .env
```

**.env:**
```env
LOCATIONIQ_TOKEN=your_locationiq_token
ORS_API_KEY=your_ors_api_key
ALLOWED_ORIGINS=http://localhost:5500
ALLOWED_HOSTS=localhost,127.0.0.1
# Optional: country listed first in autocomplete (default br, empty to disable)
AUTOCOMPLETE_PREFERRED_COUNTRY=br
```

**Run the API:**
```bash
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to explore and test the API via Swagger UI.

**Run the frontend:**
```bash
cd frontend
python -m http.server 5500
```

Open `http://localhost:5500` in your browser.

After editing `style.css` or `script.js`, run `python scripts/bump_asset_versions.py` so `index.html` links the new content hash (browsers cache assets for hours; a test fails if a link is stale).

**Run tests:**
```bash
python -m pytest
```

---

## Usage

**`POST /check-rain`**
```json
{
  "origin": "Barueri, São Paulo",
  "destination": "Guarulhos, São Paulo",
  "departure_time": "2026-03-04T08:00"
}
```

`departure_time` is optional — if omitted, the current time is used. `origin_coords` / `destination_coords` (`{"lat": ..., "lon": ...}`) are optional too: the frontend sends them when the user picks an autocomplete suggestion, so that exact place is used instead of geocoding the text again.

**Response:**
```json
{
  "origin": "Barueri, São Paulo",
  "destination": "Guarulhos, São Paulo",
  "departure_time": "2026-03-04T08:00",
  "route": {
    "origin": {"label": "Barueri, São Paulo", "lat": -23.51, "lon": -46.87},
    "destination": {"label": "Guarulhos, São Paulo", "lat": -23.46, "lon": -46.53},
    "distance_km": 43.2,
    "duration_minutes": 35,
    "geometry": [[-23.51, -46.87, 0.0], [-23.49, -46.80, 8.4], "..."]
  },
  "will_rain": false,
  "max_precipitation_probability": 12,
  "recommendation": "You're good to go!",
  "route_weather": [
    {"lat": -23.5, "lon": -46.7, "distance_km": 21.6, "arrival": "2026-03-04T11:18Z",
     "time": "2026-03-04T11:00", "precipitation_probability": 12, "precipitation_mm": 0.0}
  ],
  "best_departure": null
}
```

`route.geometry` is the simplified route shape (at most 500 `[lat, lon, km]` vertices, km = road distance from the origin) for drawing a map. Each `route_weather` point has its road distance, estimated pass time (`arrival`, UTC) and the matched forecast hour (`time`, UTC).

`best_departure` suggests a nearby departure when it is clearly drier: whole hours from 3 h before to 7 h after the requested one (at least 5 minutes from now) are checked against the same forecast, and the one with the lowest worst-case chance along the route wins if it is at least 20 points lower and the trip reaches 30% or more. Otherwise it is `null`. Example: `{"departure_time": "2026-03-04T13:00Z", "max_precipitation_probability": 10, "offset_minutes": 180}`.

**`GET /autocomplete?q=Guarul&lat=-23.51&lon=-46.87&lang=pt`**

Returns up to 6 suggestions (`label`, `detail`, `lat`, `lon`). `q` needs at least 3 characters; `lat`/`lon` (optional) bias results toward that point; `lang` is `en` or `pt`. Rate limited to 60 requests per minute per IP and cached in memory for 24h.

---

## APIs Used

| Service | Purpose |
|---|---|
| [LocationIQ](https://locationiq.com/) | Geocoding and autocomplete — address to coordinates |
| [OpenRouteService](https://openrouteservice.org/) | Routing — path and duration |
| [Open-Meteo](https://open-meteo.com/) | Weather forecast — precipitation per point |

---

## Design Notes

- **Single weather request** — all forecast queries are batched into one Open-Meteo call to minimize latency and respect rate limits
- **Dynamic route points** — scales with distance: 1 point per 20km, minimum 5, maximum 25
- **Time estimation** — arrival time at each point is linearly interpolated from total trip duration; no real-time traffic data
- **Past date protection** — API rejects departure times more than 5 minutes in the past
- **Rate limit handling** — geocoding layer detects 429 responses from LocationIQ and returns a clean error upstream

---

## License

No license applied. All rights reserved.